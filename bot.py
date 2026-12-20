
import os
import html
import logging
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

import httpx
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
API_KEY = os.environ["API_KEY"]
AUTHORIZED_USER_ID = int(os.environ["TELEGRAM_USER_ID"])

API_BASE = os.getenv(
    "PLANNER_API_URL",
    "https://planerapi.gerdoo.app"
).rstrip("/")

TIMEZONE = ZoneInfo(
    os.getenv("PLANNER_TIMEZONE", "Asia/Tehran")
)

TODAY_BUTTON = "برنامه‌های امروز"

KEYBOARD = ReplyKeyboardMarkup(
    [[TODAY_BUTTON]],
    resize_keyboard=True,
    is_persistent=True,
)


def is_authorized(update: Update) -> bool:
    return (
        update.effective_user is not None
        and update.effective_user.id == AUTHORIZED_USER_ID
    )


async def get_today_tasks():
    today = datetime.now(TIMEZONE).date().isoformat()

    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            f"{API_BASE}/api/tasks",
            params={
                "start_date": today,
                "end_date": today,
            },
            headers={"X-API-Key": API_KEY},
        )
        response.raise_for_status()
        data = response.json()

    return data.get(today, [])


def format_task(task, number):
    title = html.escape(str(task.get("title", "بدون عنوان")))
    start = html.escape(str(task.get("startTime", "--:--")))
    end = html.escape(str(task.get("endTime", "--:--")))
    category = html.escape(str(task.get("category") or "بدون دسته‌بندی"))
    description = html.escape(str(task.get("description") or ""))

    status = "انجام شده ✅" if task.get("done") else "انجام نشده ⏳"

    result = (
        f"<b>{number}. {title}</b>\n"
        f"🕒 {start} تا {end}\n"
        f"📁 {category}\n"
        f"وضعیت: {status}"
    )

    if description:
        result += f"\n📝 {description}"

    return result


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return

    await update.message.reply_text(
        "سلام! ربات برنامه‌ریزت آماده است.",
        reply_markup=KEYBOARD,
    )


async def show_today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return

    try:
        tasks = await get_today_tasks()

        if not tasks:
            await update.message.reply_text(
                "برای امروز برنامه‌ای ثبت نشده است.",
                reply_markup=KEYBOARD,
            )
            return

        tasks.sort(key=lambda t: t.get("startTime", "00:00"))

        today_text = datetime.now(TIMEZONE).strftime("%Y/%m/%d")

        message = [
            f"📅 <b>برنامه‌های امروز - {today_text}</b>\n"
        ]

        for index, task in enumerate(tasks, 1):
            message.append(format_task(task, index))

        await update.message.reply_text(
            "\n\n".join(message),
            parse_mode="HTML",
            reply_markup=KEYBOARD,
        )

    except Exception:
        logger.exception("Could not fetch today's tasks")
        await update.message.reply_text(
            "دریافت برنامه‌ها با مشکل مواجه شد. کمی بعد دوباره امتحان کن.",
            reply_markup=KEYBOARD,
        )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        return

    if update.message.text == TODAY_BUTTON:
        await show_today(update, context)


async def check_reminders(context: ContextTypes.DEFAULT_TYPE):
    now = datetime.now(TIMEZONE)
    sent = context.application.bot_data.setdefault(
        "sent_reminders", set()
    )

    try:
        tasks = await get_today_tasks()
    except Exception:
        logger.exception("Reminder check failed while fetching tasks")
        return

    for task in tasks:
        if task.get("done"):
            continue

        task_id = str(task.get("id", task.get("title", "")))
        title = html.escape(str(task.get("title", "بدون عنوان")))

        try:
            start_time = time.fromisoformat(task["startTime"])
            end_time = time.fromisoformat(task["endTime"])

            start_dt = datetime.combine(
                now.date(), start_time, tzinfo=TIMEZONE
            )
            end_dt = datetime.combine(
                now.date(), end_time, tzinfo=TIMEZONE
            )

        except (KeyError, ValueError, TypeError):
            logger.warning("Invalid task time: %s", task)
            continue

        events = [
            (
                "before",
                start_dt - timedelta(minutes=15),
                f"⏰ <b>۱۵ دقیقه تا شروع فعالیت</b>\n\n{title}",
            ),
            (
                "start",
                start_dt,
                f"🟢 <b>زمان شروع فعالیت رسیده!</b>\n\n{title}",
            ),
            (
                "end",
                end_dt,
                f"🔔 <b>زمان پایان فعالیت رسیده!</b>\n\n{title}",
            ),
        ]

        for event_name, target_time, message in events:
            reminder_key = (
                now.date().isoformat(),
                task_id,
                event_name,
            )

            seconds_passed = (now - target_time).total_seconds()

            if reminder_key in sent:
                continue

            # جلوگیری از ارسال یادآوری‌های قدیمی پس از روشن‌شدن ربات
            if 0 <= seconds_passed <= 45:
                try:
                    await context.bot.send_message(
                        chat_id=AUTHORIZED_USER_ID,
                        text=message,
                        parse_mode="HTML",
                    )
                    sent.add(reminder_key)

                except Exception:
                    logger.exception("Could not send reminder")


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("today", show_today))
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_text,
        )
    )

    app.job_queue.run_repeating(
        check_reminders,
        interval=20,
        first=2,
    )

    logger.info("Planner bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
