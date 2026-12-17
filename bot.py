
import os
import html
from telegram import Update
from telegram.ext import (
    Application,
    MessageHandler,
    ContextTypes,
    filters
)

async def reply_to_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.message.text

    response = (
        f"{html.escape(message)}؟\n\n"
        f"<b>پیش میاد</b>"
    )

    await update.message.reply_text(
        response,
        parse_mode="HTML"
    )

def main():
    token = os.environ.get("BOT_TOKEN")

    if not token:
        raise ValueError("BOT_TOKEN تنظیم نشده است!")

    app = Application.builder().token(token).build()

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            reply_to_message
        )
    )

    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
