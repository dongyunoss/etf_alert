import logging

import requests

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

logger = logging.getLogger(__name__)

_API_BASE = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


def send_message(text: str, chat_id: str = TELEGRAM_CHAT_ID):
    url = f"{_API_BASE}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        logger.info("텔레그램 메시지 전송 완료 (chat_id=%s)", chat_id)
    except Exception as exc:
        logger.error("텔레그램 전송 실패 (chat_id=%s): %s", chat_id, exc)


def answer_callback(callback_query_id: str):
    requests.post(
        f"{_API_BASE}/answerCallbackQuery",
        json={"callback_query_id": callback_query_id},
        timeout=5,
    )


def get_updates(offset: int = 0, timeout: int = 30) -> list[dict]:
    try:
        resp = requests.get(
            f"{_API_BASE}/getUpdates",
            params={"offset": offset, "timeout": timeout},
            timeout=timeout + 5,
        )
        resp.raise_for_status()
        return resp.json().get("result", [])
    except Exception as exc:
        logger.error("getUpdates 실패: %s", exc)
        return []


def format_etf_message(etfs: list[dict]) -> str:
    today = etfs[0]["listing_date"] if etfs else ""
    lines = [
        f"🔔 <b>ETF 신규 상장 알림</b>",
        f"📅 {today} · 총 {len(etfs)}종목\n",
    ]
    for i, etf in enumerate(etfs, 1):
        fee_str = f"{etf['fee']}%" if etf.get("fee") else "-"
        index_str = etf.get("index_name") or "-"
        lines.append(
            f"<b>{i}. {etf['name']}</b>\n"
            f"   종목코드: <code>{etf['short_code']}</code>  |  시장: {etf.get('market', '-')}\n"
            f"   기초지수: {index_str}\n"
            f"   총보수: {fee_str}"
        )
        if i < len(etfs):
            lines.append("─" * 24)

    lines.append(
        f"\n🔗 <a href='https://data.krx.co.kr/contents/MDC/MDI/mdiLoader/index.cmd?menuId=MDC0201020201'>KRX ETF 상세 정보 보기</a>"
    )
    return "\n".join(lines)


def format_welcome_message() -> str:
    return (
        "👋 <b>ETF 신규 상장 알림 봇에 오신 것을 환영합니다!</b>\n\n"
        "한국거래소(KRX)에 신규 상장되는 ETF 정보를\n"
        "매일 오전 9시에 자동으로 알려드립니다.\n\n"
        "📌 <b>명령어 안내</b>\n"
        "• /start — 알림 구독 시작\n"
        "• /stop — 알림 구독 해제\n"
        "• /status — 구독 상태 확인\n\n"
        "✅ 알림 구독이 완료되었습니다."
    )
