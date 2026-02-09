import os
from collections import defaultdict, deque

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

from openai import OpenAI

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not TELEGRAM_BOT_TOKEN:
raise RuntimeError("Missing TELEGRAM_BOT_TOKEN")
if not OPENAI_API_KEY:
raise RuntimeError("Missing OPENAI_API_KEY")

client = OpenAI(api_key=OPENAI_API_KEY)

SYSTEM_PROMPT = "Ты полезный русскоязычный ассистент. Отвечай понятно и по делу."

history = defaultdict(lambda: deque(maxlen=12))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
await update.message.reply_text(
"Привет! Я ИИ-бот.\n"
"Напиши вопрос — отвечу.\n\n"
"Команды:\n"
"/reset — очистить контекст"
)


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
history[update.effective_user.id].clear()
await update.message.reply_text("Контекст очищен.")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
user_id = update.effective_user.id
text = (update.message.text or "").strip()
if not text:
return

await context.bot.send_chat_action(
chat_id=update.effective_chat.id,
action=ChatAction.TYPING,
)

messages = [{"role": "system", "content": SYSTEM_PROMPT}]
messages.extend(list(history[user_id]))
messages.append({"role": "user", "content": text})

try:
resp = client.chat.completions.create(
model="gpt-4o-mini",
messages=messages,
temperature=0.7,
)
answer = resp.choices[0].message.content

history[user_id].append({"role": "user", "content": text})
history[user_id].append({"role": "assistant", "content": answer})

await update.message.reply_text(answer)

except Exception as e:
await update.message.reply_text(f"Ошибка OpenAI: {type(e).name}: {e}")


def main():
app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("reset", reset))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

app.run_polling()


if name == "main":
main()
