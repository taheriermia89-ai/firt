
import os
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

AUTHORIZED_USER_ID = 7717406750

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

    await update.message.reply_text(
        "در حال اتصال به سیستم برنامه‌ها..."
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
