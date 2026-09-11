import os

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    MessageHandler,
    ContextTypes,
    filters,
)

from app.telegram.agent import handle_message


load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


async def handle_telegram_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    message = update.message.text

    try:
        response = handle_message(message)
        await update.message.reply_text(response)
    except Exception as error:
        await update.message.reply_text(
            f"Error: {error}"
        )


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_telegram_message,
        )
    )

    print("Academic Agent Telegram bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
