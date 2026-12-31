import os
from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

TOKEN = os.environ["BOT_TOKEN"]
WEB_URL = os.environ["WEB_URL"]  # your https address
SUPPORT = os.getenv("SUPPORT", "the person who runs this bot")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    menu = InlineKeyboardMarkup([
        [Btn("Play 🎮", web_app=WebAppInfo(WEB_URL))],
        [Btn("Invite 🤝", callback_data="invite"), Btn("Instruction 📜", callback_data="help")],
        [Btn("Contact support ☎️", callback_data="support")],
    ])
    await update.message.reply_text("👋 Welcome to Bingo Hall! It's free to play.", reply_markup=menu)

async def tap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    text = {
        "invite": f"Send your friends this link: https://t.me/{context.bot.username}",
        "help": "Tap Play, create a room and share the code. Tap numbers as they are called. "
                "Complete a row, column or diagonal, then press Bingo!",
        "support": f"For help, contact {SUPPORT}",
    }[q.data]
    await q.message.reply_text(text)

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(tap))
app.run_polling()
