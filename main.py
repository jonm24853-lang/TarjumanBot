
import os
import logging
import urllib.parse
import urllib.request
import urllib.error
import json
import asyncio
import time
import socket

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

# إخفاء سجلات HTTP التي قد تكشف رمز Telegram
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

logger = logging.getLogger("TarjumanBot")


MENU = [
    ["🌐 ترجمة عربي ← إنجليزي", "🌐 ترجمة إنجليزي ← عربي"],
    ["✍️ إعادة صياغة", "📝 تلخيص النصوص"],
    ["📢 كتابة إعلان", "ℹ️ المساعدة"]
]


class GeminiAPIError(Exception):
    def __init__(self, status):
        self.status = status
        super().__init__(f"Gemini HTTP {status}")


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
        + ":generateContent"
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
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY
        },
        method="POST"
    )

    # ثلاث محاولات عند الضغط أو انتهاء المهلة
    for attempt in range(3):

        try:
            with urllib.request.urlopen(
                request,
                timeout=45
            ) as response:

                data = json.loads(
                    response.read().decode("utf-8")
                )

            candidates = data.get("candidates", [])

            if not candidates:
                raise ValueError("Empty Gemini response")

            parts = candidates[0].get(
                "content", {}
            ).get("parts", [])

            result = "\n".join(
                part.get("text", "")
                for part in parts
                if part.get("text")
            ).strip()

            if not result:
                raise ValueError("Empty translation")

            return result

        except urllib.error.HTTPError as error:

            status = error.code

            # إعادة المحاولة عند الضغط أو أخطاء الخادم
            if status in (429, 500, 502, 503, 504):

                if attempt < 2:
                    wait_time = 2 ** (attempt + 1)

                    logger.warning(
                        "Gemini temporary HTTP error %s. Retry %s",
                        status,
                        attempt + 1
                    )

                    time.sleep(wait_time)
                    continue

            logger.error("Gemini HTTP error: %s", status)
            raise GeminiAPIError(status)

        except (
            urllib.error.URLError,
            TimeoutError,
            socket.timeout
        ):

            if attempt < 2:
                wait_time = 2 ** (attempt + 1)

                logger.warning(
                    "Gemini connection timeout. Retry %s",
                    attempt + 1
                )

                time.sleep(wait_time)
                continue

            logger.error("Gemini connection failed after retries")
            raise

    raise RuntimeError("Translation failed")


async def send_long_message(update, text):

    # تقسيم الرد حتى لا يتجاوز حد Telegram
    max_length = 4000

    for i in range(0, len(text), max_length):
        await update.message.reply_text(
            text[i:i + max_length]
        )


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


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    text = (update.message.text or "").strip()

    if not text:
        return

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
            "خدمة الترجمة الذكية غير مفعلة حالياً."
        )
        return

    status_message = await update.message.reply_text(
        "⏳ جارٍ تحليل النص واستخراج المعاني والترجمة..."
    )

    try:

        result = await asyncio.to_thread(
            translate_with_ai,
            text,
            mode
        )

        await status_message.delete()

        await send_long_message(
            update,
            "🌐 الترجمة الذكية:\n\n" + result
        )

    except GeminiAPIError as error:

        logger.error(
            "Gemini request failed with status %s",
            error.status
        )

        await status_message.edit_text(
            "تعذر إكمال الترجمة حالياً.\n\n"
            "قد تكون خدمة Gemini مزدحمة أو أن هناك مشكلة "
            "في صلاحية المفتاح أو حدود الاستخدام.\n"
            "حاول مرة أخرى بعد قليل."
        )

    except Exception:

        logger.exception("Translation operation failed")

        await status_message.edit_text(
            "حدث خطأ أثناء الترجمة بعد عدة محاولات.\n"
            "حاول مرة أخرى بعد قليل."
        )


async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE
):

    logger.error(
        "Telegram application error",
        exc_info=context.error
    )


def main():

    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is missing")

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

    app.add_error_handler(error_handler)

    logger.info("TarjumanBot is starting...")

    app.run_polling()


if __name__ == "__main__":
    main()
