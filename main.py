
import os
import logging
import urllib.parse
import urllib.request
import urllib.error
import json
import asyncio

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-3.8-flash"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

MENU = [
    ["🌐 ترجمة عربي ← إنجليزي", "🌐 ترجمة إنجليزي ← عربي"],
    ["✍️ إعادة صياغة", "📝 تلخيص النصوص"],
    ["📢 كتابة إعلان", "ℹ️ المساعدة"]
]


def translate_with_ai(text, mode):
    if mode == "ar|en":
        source = "العربية"
        target = "الإنجليزية"
    else:
        source = "الإنجليزية"
        target = "العربية"

    prompt = f"""
أنت مترجم محترف وخبير في اللغتين العربية والإنجليزية.

مهمتك ترجمة النص التالي من {source} إلى {target}.

قواعد الترجمة:

أولاً: إذا كان النص كلمة واحدة:
1. اعرض من 5 إلى 10 معانٍ مختلفة إن كانت موجودة فعلاً.
2. رتب المعاني حسب شيوع الاستخدام.
3. وضح المعنى العام لكل ترجمة.
4. اذكر نوع الكلمة إذا أمكن (اسم، فعل، صفة).
5. أعط أمثلة توضح اختلاف المعاني في السياقات.
6. لا تكرر المعنى نفسه بصيغ مختلفة.
7. لا تخترع معاني غير صحيحة.

ثانياً: إذا كان النص جملة أو فقرة:
1. قدم الترجمة الأكثر دقة وطبيعية.
2. افهم سياق الجملة قبل اختيار الكلمات.
3. وضح الكلمات التي تحتمل أكثر من معنى.
4. قدم بدائل ترجمة عند الحاجة.
5. حافظ على المعنى الأصلي دون حذف أو إضافة.

ثالثاً:
- اهتم بالمصطلحات الطبية والعلمية والأكاديمية.
- لا تعتمد على الترجمة الحرفية إذا كان السياق يتطلب معنى اصطلاحياً.
- استخدم تنسيقاً واضحاً وسهل القراءة.
- لا تدّعِ أن هناك عشرة معانٍ إذا كانت الكلمة لا تحتملها.

النص المطلوب ترجمته:
{text}
"""

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        + MODEL
        + ":generateContent?"
        + urllib.parse.urlencode({"key": GEMINI_API_KEY})
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 2500
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.loads(response.read().decode("utf-8"))

    candidates = data.get("candidates", [])

    if not candidates:
        raise ValueError("لم تصل نتيجة من خدمة الترجمة.")

    parts = candidates[0].get("content", {}).get("parts", [])

    result = "\n".join(
        part.get("text", "")
        for part in parts
        if part.get("text")
    ).strip()

    if not result:
        raise ValueError("نتيجة الترجمة فارغة.")

    return result


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = ReplyKeyboardMarkup(
        MENU,
        resize_keyboard=True
    )

    context.user_data.pop("mode", None)

    await update.message.reply_text(
        "مرحباً بك في ترجمان الذكي 🤖\n\n"
        "ترجمة ذكية بمعانٍ متعددة وفهم للسياق.\n\n"
        "اختر الخدمة التي تريدها:",
        reply_markup=keyboard
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if text == "🌐 ترجمة عربي ← إنجليزي":
        context.user_data["mode"] = "ar|en"
        await update.message.reply_text(
            "أرسل الكلمة أو النص العربي لترجمته إلى الإنجليزية.\n\n"
            "سأعرض المعاني المختلفة والأمثلة."
        )
        return

    if text == "🌐 ترجمة إنجليزي ← عربي":
        context.user_data["mode"] = "en|ar"
        await update.message.reply_text(
            "أرسل الكلمة أو النص الإنجليزي لترجمته إلى العربية.\n\n"
            "سأعرض من 5 إلى 10 معانٍ عند توفرها."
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
            "2- أرسل الكلمة أو النص.\n"
            "3- ستحصل على الترجمة والمعاني والأمثلة.\n\n"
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

    if not GEMINI_API_KEY:
        await update.message.reply_text(
            "خدمة الترجمة الذكية غير مفعلة.\n"
            "يرجى إعداد GEMINI_API_KEY."
        )
        return

    await update.message.reply_text(
        "⏳ جارٍ تحليل النص واستخراج المعاني والترجمة..."
    )

    try:
        result = await asyncio.to_thread(
            translate_with_ai,
            text,
            mode
        )

        await update.message.reply_text(
            "🌐 الترجمة الذكية:\n\n" + result
        )

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        logging.error("Gemini HTTP error: %s", details)

        await update.message.reply_text(
            "تعذر الاتصال بخدمة الترجمة.\n"
            "تحقق من مفتاح API أو حدود الاستخدام."
        )

    except Exception:
        logging.exception("Translation error")

        await update.message.reply_text(
            "حدث خطأ أثناء الترجمة.\n"
            "حاول مرة أخرى بعد قليل."
        )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))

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
