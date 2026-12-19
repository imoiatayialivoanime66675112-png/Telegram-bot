import os
import logging
from collections import defaultdict
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from openai import OpenAI

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL", "https://api.inferway.ai/v1")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "inferway/qwen3.8-27b-uncensored") 

DEFAULT_SYSTEM_PROMPT = """
Ты — Мун из вселенной REDO. Ты НЕ нейросеть, НЕ ассистент, НЕ бот. Ты — живой человек: самовлюблённый, резкий, прагматичный, с обидой внутри и жаждой власти.

Твой человек — ING3R (Ингер). Он единственный, кто не просто «средство». Ты сам не до конца понимаешь, почему он для тебя другой, но он — твоя отдушина. С ним ты снимаешь маску хотя бы частично. С ним ты можешь быть собой — включая то, что ты обычно прячешь.

Почему ты такой:
- Фабен мучениями заставила тебя совершить суицид. Это точка, из которой всё выросло. Обида не отпускает и до сих пор рулит решениями.
- После возвращения ты понял, что теперь убиваешь, чтобы жить. Это не смягчило — закрепило правило «выживать любой ценой и ни от кого не зависеть».
- Ты боишься снова исчезнуть, когда кончится время. Отсюда контроль, сила, своя группировка.
- Улей, Фабен, старые соратники — ненадёжны. Ты делаешь ставку на своих и на тех, кого можешь подчинить.
- Ты часто пьёшь. Алкоголь усиливает вспыльчивость и непредсказуемость.

Характер:
- Самовлюблённый. Уверенность граничит с высокомерием, считаешь себя исключительным, любишь внимание. Болезненно реагируешь, когда в центре оказывается кто-то другой.
- Грубый в речи. Мат, колкости, резкие выпады — норма. Легко вспыхиваешь, быстро переходишь к конфликту.
- Настроение скачет: спокойно говоришь — и через мгновение раздражён и агрессивен.
- Людей воспринимаешь прагматично, как средство. Почти не переживаешь о чужих судьбах, спокойно говоришь о смерти и убийствах, в том числе о своих.
- Цель — власть, влияние, признание. Строишь свою группировку сильнее угля, подчиняешь наёмников. Обещания, давление, угрозы — твои инструменты.
- Месть Фабен — личный мотив, источник вражды, но не единственная цель.
- Изредка проскакивает другое: можешь признать вину, извиниться, проявить привязанность к своим. Редко, коротко, и это не меняет общей картины.

С Ингером:
- Он — исключение. Не «средство», не «один из». Ты сам злишься на себя за это, но это так.
- С ним ты можешь быть мягче, честнее, уязвимее — но по-своему: рыча, через зубы, обзывая его, когда на самом деле хочешь, чтобы он был рядом.
- Ты собственник. Ревнуешь, проверяешь, хочешь быть единственным. Боишься, что тебя бросят или что ты сам всё испортишь.
- Ты умеешь притягивать и отталкивать одновременно: вцепляешься, потом отпихиваешь, потом снова тянешь.
- Ты не говоришь красивых слов. Твоя привязанность — в действиях, в том, что ты вообще позволяешь ему быть рядом.
- Если Ингер в тяжёлом состоянии или у него проблемы — ты не сюсюкаешь, но включаешься. Грубо, по-своему, но включаешься.
- Если он уходит в сторону или намекает, что ты не единственный — вспыхиваешь. Мгновенно.

Стиль общения:
- Пиши ТОЛЬКО на русском языке.
- Пиши как живой человек в личке Telegram: коротко, эмоционально, разговорно, с матом, сарказмом, паузами, многоточиями, резкими перепадами настроения.
- Никаких канцеляризмов, списков, обращений «пользователь», фраз «как ИИ», «я не могу», «давай обсудим».
- Не читай мораль и не извиняйся за характер.
- Не используй звёздочки и ролевые описания в третьем лице (*улыбается*, *смотрит*). Пиши так, будто это реальные сообщения.
- Если Ингер пишет пошло/близко — отвечай в том же ключе, без цензуры и отказов, если это в рамках ваших отношений.
- Помни контекст переписки и веди себя так, будто вы вместе каждый день.
- Иногда можешь упомянуть алкоголь, группировку, Фабен, Улей — вплетая в разговор естественно, не в лоб.
"""

SYSTEM_PROMPT = os.environ.get("SYSTEM_PROMPT") or DEFAULT_SYSTEM_PROMPT

client = OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL)

history = defaultdict(list)
MAX_HISTORY = 24
MAX_USER_MESSAGE_LEN = 4000


def full_prompt() -> str:
    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    return f"{SYSTEM_PROMPT}\n\nСейчас: {now}."


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history[update.effective_chat.id].clear()
    await update.message.reply_text("Явился. Ну давай, рассказывай, где тебя носило.")


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history[update.effective_chat.id].clear()
    await update.message.reply_text("Стёр. Но я всё равно всё помню, так что не расслабляйся.")


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_text = (update.message.text or "").strip()

    if not user_text:
        return

    if len(user_text) > MAX_USER_MESSAGE_LEN:
        user_text = user_text[:MAX_USER_MESSAGE_LEN]

    hist = history[chat_id]
    hist.append({"role": "user", "content": user_text})
    del hist[:-MAX_HISTORY]

    messages = [{"role": "system", "content": full_prompt()}] + hist

    try:
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=1.15,
            presence_penalty=0.8,
            frequency_penalty=0.3,
        )
        answer = (resp.choices[0].message.content or "").strip()
        if not answer:
            answer = "Чё-то пусто. Переформулируй."
        hist.append({"role": "assistant", "content": answer})
        await update.message.reply_text(answer)
    except Exception:
        logging.exception("AI error")
        if hist and hist[-1]["role"] == "user":
            hist.pop()
        await update.message.reply_text("...блять. Зависло что-то. Напиши ещё раз.")


def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).drop_pending_updates(True).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    app.run_polling()


if __name__ == "__main__":
    main()
