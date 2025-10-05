
import json, logging
from telegram.ext import Application, CommandHandler, CallbackQueryHandler
from bot.handlers import start, callback

def run():
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
    cfg = json.load(open("config.json","r",encoding="utf-8"))
    app = Application.builder().token(cfg["telegram"]["bot_token"]).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(callback))
    logging.info("Bot started.")
    app.run_polling(allowed_updates=["message","callback_query"], drop_pending_updates=True)

if __name__ == "__main__":
    run()
