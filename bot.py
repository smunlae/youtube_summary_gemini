import os
import re
import asyncio
from telegram.constants import ParseMode
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

from summarizer import get_subtitles_via_transcript_api, summarize_with_gemini

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("Отсутствует переменная окружения TELEGRAM_BOT_TOKEN")

YOUTUBE_RE = re.compile(r"(https?://)?(www\.)?(youtube\.com|youtu\.be)/\S+", re.IGNORECASE)


def split_telegram(text: str, chunk_size: int = 4000):
    text = (text or "").strip()
    if not text:
        return []
    chunks = []
    while len(text) > chunk_size:
        cut = text.rfind("\n", 0, chunk_size)
        if cut == -1:
            cut = chunk_size
        chunks.append(text[:cut].strip())
        text = text[cut:].strip()
    chunks.append(text)
    return chunks


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Пришли ссылку на YouTube-видео — я сделаю краткую сводку по субтитрам.")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (update.message.text or "").strip()

    if not YOUTUBE_RE.search(msg):
        await update.message.reply_text("Похоже, это не ссылка на YouTube. Пришли URL видео.")
        return

    await update.message.reply_text("Достаю субтитры и делаю сводку…")

    subtitles = await asyncio.to_thread(get_subtitles_via_transcript_api, msg, "ru")
    if not subtitles:
        await update.message.reply_text("Не получилось получить субтитры :(\nПопробуй другое видео")
        return

    try:
        summary = await asyncio.to_thread(summarize_with_gemini, subtitles)
    except Exception as e:
        await update.message.reply_text("Ошибка при создании сводки. Повтори попытку через 1 минуту")
        print("Gemini error:", e)
        return

    if not summary:
        await update.message.reply_text("Сводка получилась пустой (неожиданно). Попробуй другое видео.")
        return

    for part in split_telegram(summary):
        await update.message.reply_text(
            part,
            parse_mode=ParseMode.HTML,
            disable_web_page_preview=True,
        )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    print("ERROR:", context.error)


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_error_handler(error_handler)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()