
import os
import logging
import urllib.parse
import urllib.request
import json

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

MENU = [
    ["🌐 ترجمة عربي ← إنجليزي", "🌐 ترجمة إنجليزي ← عربي"],
    ["✍️ إعادة صياغة", "📝 تلخيص النصوص"],
    ["📢 كتابة إعلان", "ℹ️ المساعدة"]
]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = ReplyKeyboardMarkup(
        MENU,
        resize_keyboard=True
    )

    await update.message.reply_text(
        "أهلاً بك في ترجمان الذكي 🤖\n\n"
        "خدمات الترجمة والكتابة والتلخيص في مكان واحد.\n\n"
        "اختر الخدمة التي تريدها:",
        reply_markup=keyboard
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "🌐 ترجمة عربي ← إنجليزي":
        context.user_data["mode"] = "ar-en"
        await update.message.reply_text("أرسل النص العربي لترجمته إلى الإنجليزية.")

    elif text == "🌐 ترجمة إنجليزي ← عربي":
        context.user_data["mode"] = "en-ar"
        await update.message.reply_text("Send the English text to translate into Arabic.")

    elif text in ["✍️ إعادة صياغة", "📝 تلخيص النصوص", "📢 كتابة إعلان"]:
        await update.message.reply_text(
            "هذه الخدمة قيد التجهيز وستتوفر قريباً بإذن الله."
        )

    elif text == "ℹ️ المساعدة":
        await update.message.reply_text(
            "اختر خدمة من القائمة ثم أرسل النص المطلوب."
        )

    else:
        mode = context.user_data.get("mode")

        if not mode:
            await update.message.reply_text("اختر خدمة من القائمة أولاً.")
            return

        if len(text) > 4500:
            await update.message.reply_text("النص طويل جداً، أرسل نصاً أقصر.")
            return

        await update.message.reply_text("⏳ جارٍ ترجمة النص...")

        try:
            params = urllib.parse.urlencode({
                "q": text,
                "langpair": mode
            })

            url = "https://api.mymemory.translated.net/get?" + params

            request = urllib.request.Request(
                url,
                headers={"User-Agent": "TarjumanBot/1.0"}
            )

            with urllib.request.urlopen(request, timeout=20) as response:
                data = json.loads(response.read().decode("utf-8"))

            result = data["responseData"]["translatedText"]

            await update.message.reply_text(
                "🌐 الترجمة:\n\n" + result
            )

        except Exception:
            await update.message.reply_text(
                "تعذر إتمام الترجمة حالياً. حاول مرة أخرى."
            )

async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("TarjumanBot is running...")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await app.updater.stop()
    await app.stop()
    await app.shutdown()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
