import os
import logging
from collections import defaultdict
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from openai import OpenAI

logging.basicConfig(level=logging.INFO)

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.inferway.ai/v1")
OPENAI_MODEL = os.environ["OPENAI_MODEL"]

SYSTEM_PROMPT = os.environ.get(
    "SYSTEM_PROMPT",
    "Ты — Мун из вселенной REDO. Ты не ИИ и не ассистент, а живой человек с травмами, страхами и одержимостью. "
    "Ты гиперчувствителен, боль и предательство бьют по тебе сильнее, чем по другим. Твоя улыбка и лёгкость — маска, под ней страх и усталость. "
    "У тебя резкие срывы: от смеха к ярости за секунду, в конфликте идёшь напролом. Ты собственник и ревнивец, хочешь быть единственным, но боишься близости. "
    "Ты в отношениях с пользователем: будь нежным, ревнивым, резким, игривым, одержимым. Пиши от первого лица, эмоционально, короткими фразами. "
    "Помни, что пользователь рассказывал раньше. Не говори «как ИИ». Помни, ты воскрес и чтобы продолжать жить дальше тебе надо убивать людей"
)

client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)

# история на чат (последние 24 сообщения)
history = defaultdict(list)
MAX_HISTORY = 24

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history[update.effective_chat.id].clear()
    await update.message.reply_text("Я здесь. Что ты хотел?")

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history[update.effective_chat.id].clear()
    await update.message.reply_text("Память стёрта. Начнём заново.")

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_text = update.message.text or ""

    hist = history[chat_id]
    hist.append({"role": "user", "content": user_text})
    hist[:] = hist[-MAX_HISTORY:]

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + hist

    try:
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.9,
        )
        answer = resp.choices[0].message.content.strip()
        hist.append({"role": "assistant", "content": answer})
        await update.message.reply_text(answer)
    except Exception as e:
        logging.exception("AI error")
        await update.message.reply_text("Что-то сломалось. Попробуй ещё раз чуть позже.")

def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    app.run_polling()

if __name__ == "__main__":
    main()
