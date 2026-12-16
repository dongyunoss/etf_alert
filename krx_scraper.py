"""KRX 공개 API를 통해 ETF 신규 상장 목록을 가져옵니다."""

import logging
from datetime import date, timedelta
from time import sleep

import requests

from config import NEW_LISTING_DAYS

logger = logging.getLogger(__name__)

_KRX_URL = "http://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "http://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd?menuId=MDC0201020201",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "ko-KR,ko;q=0.9",
    "X-Requested-With": "XMLHttpRequest",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Origin": "http://data.krx.co.kr",
}


def _fetch_etf_list(retries: int = 3) -> list[dict]:
    """KRX에서 전체 ETF 목록을 가져옵니다. 실패 시 최대 retries회 재시도합니다."""
    params = {
        "bld": "dbms/MDC/STAT/standard/MDCSTAT04301",
        "locale": "ko_KR",
        "tboxisuCd_finder_secuprodisu1_0": "",
        "isuCd": "",
        "isuCd2": "",
        "codeNmisuCd_finder_secuprodisu1_0": "",
        "param1isuCd_finder_secuprodisu1_0": "ETF",
        "trdDd": date.today().strftime("%Y%m%d"),
        "share": "1",
        "money": "1",
        "csvxls_isNo": "false",
    }
    for attempt in range(1, retries + 1):
        try:
            resp = requests.post(
                _KRX_URL, data=params, headers=_HEADERS, timeout=20
            )
            resp.raise_for_status()
            data = resp.json()
            etfs = data.get("OutBlock_1", [])
            logger.info("KRX API 응답: 전체 ETF %d개", len(etfs))
            return etfs
        except Exception as exc:
            logger.warning("KRX API 호출 실패 (시도 %d/%d): %s", attempt, retries, exc)
            if attempt < retries:
                sleep(2 ** attempt)
    logger.error("KRX API 호출 최종 실패")
    return []


def _parse_date(raw: str) -> date | None:
    cleaned = raw.replace("-", "").replace("/", "").strip()
    if len(cleaned) != 8:
        return None
    try:
        return date(int(cleaned[:4]), int(cleaned[4:6]), int(cleaned[6:]))
    except ValueError:
        return None


def get_new_listings() -> list[dict]:
    """오늘 기준 NEW_LISTING_DAYS 이내 신규 상장된 ETF 목록을 반환합니다."""
    cutoff = date.today() - timedelta(days=NEW_LISTING_DAYS - 1)
    etfs = _fetch_etf_list()
    new_etfs = []
    for etf in etfs:
        listing_date = _parse_date(etf.get("LIST_DD", ""))
        if listing_date is None or listing_date < cutoff:
            continue
        new_etfs.append(
            {
                "isin": etf.get("ISU_CD", ""),
                "short_code": etf.get("ISU_SRT_CD", ""),
                "name": etf.get("ISU_ABBRV", etf.get("ISU_NM", "")),
                "listing_date": listing_date.isoformat(),
                "market": etf.get("MKT_TP_NM", ""),
                "manager": etf.get("PARVAL", ""),          # 운용사
                "index_name": etf.get("IDX_IND_NM", ""),   # 기초지수
                "fee": etf.get("TOT_FEE", ""),             # 총보수(%)
            }
        )
    logger.info("신규 상장 ETF %d건 발견 (기준일: %s 이후)", len(new_etfs), cutoff)
    return new_etfs
