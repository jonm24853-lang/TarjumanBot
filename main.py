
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

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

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

    context.user_data.pop("mode", None)

    await update.message.reply_text(
        "مرحباً بك في ترجمان الذكي 🤖\n\n"
        "خدمات الترجمة والكتابة والتلخيص.\n\n"
        "اختر الخدمة التي تريدها:",
        reply_markup=keyboard
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "🌐 ترجمة عربي ← إنجليزي":
        context.user_data["mode"] = "ar|en"
        await update.message.reply_text(
            "أرسل النص العربي لترجمته إلى الإنجليزية."
        )
        return

    if text == "🌐 ترجمة إنجليزي ← عربي":
        context.user_data["mode"] = "en|ar"
        await update.message.reply_text(
            "أرسل النص الإنجليزي لترجمته إلى العربية."
        )
        return

    if text == "✍️ إعادة صياغة":
        context.user_data.pop("mode", None)
        await update.message.reply_text(
            "خدمة إعادة الصياغة قيد التجهيز."
        )
        return

    if text == "📝 تلخيص النصوص":
        context.user_data.pop("mode", None)
        await update.message.reply_text(
            "خدمة تلخيص النصوص قيد التجهيز."
        )
        return

    if text == "📢 كتابة إعلان":
        context.user_data.pop("mode", None)
        await update.message.reply_text(
            "خدمة كتابة الإعلانات قيد التجهيز."
        )
        return

    if text == "ℹ️ المساعدة":
        await update.message.reply_text(
            "طريقة الاستخدام:\n\n"
            "1- اختر اتجاه الترجمة.\n"
            "2- أرسل النص.\n"
            "3- انتظر نتيجة الترجمة.\n\n"
            "يمكنك اختيار خدمة أخرى من القائمة."
        )
        return

    mode = context.user_data.get("mode")

    if not mode:
        await update.message.reply_text(
            "يرجى اختيار خدمة من القائمة أولاً."
        )
        return

    if len(text) > 4500:
        await update.message.reply_text(
            "النص طويل جداً. أرسل نصاً أقصر."
        )
        return

    await update.message.reply_text(
        "⏳ جارٍ ترجمة النص..."
    )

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
            data = json.loads(
                response.read().decode("utf-8")
            )

        if data.get("responseStatus") != 200:
            raise ValueError(
                "Translation service returned an error"
            )

        result = data.get("responseData", {}).get("translatedText")

        if not result:
            raise ValueError("Empty translation result")

        await update.message.reply_text(
            "🌐 الترجمة:\n\n" + result
        )

    except Exception as error:
        logging.error(
            "Translation error: %s",
            error
        )

        await update.message.reply_text(
            "تعذر إتمام الترجمة حالياً.\n"
            "حاول مرة أخرى بعد قليل."
        )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message
        )
    )

    logging.info("TarjumanBot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
