
import os
import json
import httpx
from datetime import datetime
from zoneinfo import ZoneInfo

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

AUTHORIZED_USER_ID = 7717406750
API_URL = "https://planerapi.gerdoo.app"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != AUTHORIZED_USER_ID:
        return

    keyboard = [["برنامه‌های امروز"]]

    await update.message.reply_text(
        "به ربات برنامه‌ریز خوش آمدی!",
        reply_markup=ReplyKeyboardMarkup(
            keyboard,
            resize_keyboard=True
        )
    )


async def today_plans(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != AUTHORIZED_USER_ID:
        return

    await update.message.reply_text("در حال دریافت برنامه‌های امروز...")

    today = datetime.now(ZoneInfo("Asia/Tehran")).date().isoformat()

    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                f"{API_URL}/api/tasks",
                params={
                    "start_date": today,
                    "end_date": today
                }
            )

        if response.status_code == 401 or response.status_code == 403:
            await update.message.reply_text(
                "API اجازه دسترسی نمی‌دهد؛ احراز هویت API لازم است."
            )
            return

        response.raise_for_status()
        data = response.json()

        # استخراج فهرست برنامه‌ها از پاسخ API
        if isinstance(data, list):
            tasks = data
        elif isinstance(data, dict):
            tasks = data.get("tasks", data.get("items", []))
        else:
            tasks = []

        if not tasks:
            await update.message.reply_text(
                "برنامه‌ای برای امروز پیدا نشد.\n"
                "پاسخ API:\n" + json.dumps(data, ensure_ascii=False)[:3000]
            )
            return

        message = f"برنامه‌های امروز ({today}):\n\n"

        for task in tasks:
            message += (
                f"📌 {task.get('title', 'بدون عنوان')}\n"
                f"🕒 {task.get('startTime', '?')} تا "
                f"{task.get('endTime', '?')}\n\n"
            )

        await update.message.reply_text(message)

    except Exception as e:
        print("API ERROR:", repr(e))
        await update.message.reply_text(
            "ارتباط با سایت برقرار نشد. لاگ‌های گردو را بررسی کن."
        )


def main():
    token = os.environ.get("BOT_TOKEN")

    if not token:
        raise ValueError("BOT_TOKEN تنظیم نشده است!")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.Regex("^برنامه‌های امروز$"),
            today_plans
        )
    )

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
