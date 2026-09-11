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
    message = update.message.text or ""
    user_id = str(update.effective_user.id)

    try:
        response = handle_message(message, user_id)

        if not response or not response.strip():
            response = "I couldn't process that message."

        await update.message.reply_text(response)

    except Exception as error:
        print(f"Telegram error: {error}")
        await update.message.reply_text(
            "Something went wrong while processing your message."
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
