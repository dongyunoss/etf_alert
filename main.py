"""ETF 신규 상장 알림 봇 진입점."""

import logging
import sys

from apscheduler.schedulers.background import BackgroundScheduler

import db
from config import POLLING_TIMEOUT, SCHEDULE_HOUR, SCHEDULE_MINUTE
from krx_scraper import get_new_listings
from telegram_bot import (
    answer_callback,
    format_etf_message,
    format_welcome_message,
    get_updates,
    send_message,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def notify_all_users(etfs: list[dict]):
    """등록된 모든 사용자에게 알림 전송."""
    users = db.get_all_users()
    if not users:
        logger.info("등록된 사용자 없음 — 알림 건너뜀")
        return
    msg = format_etf_message(etfs)
    for chat_id in users:
        send_message(msg, chat_id=chat_id)
    logger.info("%d명에게 알림 전송 완료", len(users))


def job():
    logger.info("ETF 신규 상장 확인 시작")
    new_etfs = get_new_listings()
    unseen = [e for e in new_etfs if not db.is_notified(e["isin"])]
    if not unseen:
        logger.info("새로운 신규 상장 ETF 없음")
        return
    notify_all_users(unseen)
    for etf in unseen:
        db.mark_notified(etf["isin"], etf["short_code"], etf["name"], etf["listing_date"])
    logger.info("%d개 ETF 알림 전송 완료", len(unseen))


def job_no_db():
    """GitHub Actions용: DB 없이 오늘 신규 상장 ETF를 바로 전송."""
    logger.info("ETF 신규 상장 확인 시작 (GitHub Actions)")
    new_etfs = get_new_listings()
    if not new_etfs:
        logger.info("오늘 신규 상장 ETF 없음")
        return
    send_message(format_etf_message(new_etfs))
    logger.info("%d개 ETF 알림 전송 완료", len(new_etfs))


def handle_update(update: dict):
    """텔레그램 메시지/콜백 처리."""
    # 일반 메시지 처리
    if msg := update.get("message"):
        chat_id = str(msg["chat"]["id"])
        username = msg.get("from", {}).get("username", "")
        text = msg.get("text", "").strip()

        if text == "/start":
            db.register_user(chat_id, username)
            send_message(format_welcome_message(), chat_id=chat_id)
            logger.info("신규 사용자 등록: %s (%s)", chat_id, username)

        elif text == "/stop":
            db.deactivate_user(chat_id)
            send_message(
                "🔕 <b>알림 구독이 해제되었습니다.</b>\n다시 받으려면 /start 를 입력하세요.",
                chat_id=chat_id,
            )
            logger.info("사용자 구독 해제: %s", chat_id)

        elif text == "/status":
            users = db.get_all_users()
            is_sub = chat_id in users
            status = "✅ 구독 중" if is_sub else "❌ 미구독"
            send_message(
                f"📊 <b>구독 상태</b>: {status}\n"
                f"전체 구독자 수: {db.user_count()}명",
                chat_id=chat_id,
            )

    # 콜백 쿼리 처리 (버튼 클릭)
    elif cq := update.get("callback_query"):
        answer_callback(cq["id"])
        # 추후 버튼 기능 확장 시 여기에 추가


def run_polling():
    """Long Polling으로 사용자 명령어를 수신합니다."""
    offset = 0
    logger.info("텔레그램 폴링 시작 (timeout=%ds)", POLLING_TIMEOUT)
    while True:
        updates = get_updates(offset=offset, timeout=POLLING_TIMEOUT)
        for update in updates:
            try:
                handle_update(update)
            except Exception as exc:
                logger.error("업데이트 처리 오류: %s", exc)
            offset = update["update_id"] + 1


def main():
    # GitHub Actions: DB 없이 즉시 실행 후 종료
    if "--run-now" in sys.argv:
        job_no_db()
        return

    db.init_db()

    scheduler = BackgroundScheduler(timezone="Asia/Seoul")
    scheduler.add_job(
        job,
        trigger="cron",
        hour=SCHEDULE_HOUR,
        minute=SCHEDULE_MINUTE,
        id="etf_alert",
    )
    scheduler.start()
    logger.info("스케줄러 시작: 매일 %02d:%02d (KST) 실행", SCHEDULE_HOUR, SCHEDULE_MINUTE)

    try:
        run_polling()  # 메인 루프: 사용자 명령어 수신
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("봇 종료")


if __name__ == "__main__":
    main()
