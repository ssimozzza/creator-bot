import os
import sys
import asyncio

if sys.platform.startswith("win"):
    # Python 3.14+ может не иметь loop по умолчанию -> создаём явно
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass
from openai import OpenAI
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not TELEGRAM_BOT_TOKEN:
    raise RuntimeError("Missing TELEGRAM_BOT_TOKEN env var")
if not OPENAI_API_KEY:
    raise RuntimeError("Missing OPENAI_API_KEY env var")

client = OpenAI(api_key=OPENAI_API_KEY)

MENU = ReplyKeyboardMarkup(
    [
        ["Профиль: NOXIRUM", "Профиль: POLINA"],
        ["План 7 дней", "Reels/Shorts"],
        ["Пост", "Промт-пак"],
        ["Репак текста", "Помощь"],
    ],
    resize_keyboard=True,
)

BRAND_DNA = {
    "NOXIRUM": {
        "style": (
            "Мрак / техно / протокол / металл. Холодный контроль, подавленный гнев. "
            "Короткие фразы. Минимализм. Иногда техно-термины. Без романтики и поп-интонаций."
        )
    },
    "POLINA": {
        "style": (
            "Личный бренд: дизайнер/верстальщик. Цель: фриланс + трудоустройство в сильные компании. "
            "Тон: спокойный профессионал, структурно, без инфоцыганства. Упор: процесс, кейсы, разборы, полезняк."
        )
    },
}

def build_prompt(profile: str, task: str, user_input: str) -> str:
    platform = "Instagram / Telegram / TikTok / YouTube Shorts"
    if task == "План 7 дней":
        return (
            f"Ты контент-стратег. Профиль: {profile}. Стиль: {BRAND_DNA[profile]['style']}\n"
            f"Сделай контент-план на 7 дней для {platform}.\n"
            f"Формат вывода:\n"
            f"День 1..7: (1 пост + 1 short)\n"
            f"Для shorts: хук 0-2с, структура, подсказки монтажа.\n"
            f"В конце: 5 тем для запасника.\n"
            f"Контекст от пользователя: {user_input}"
        )
    if task == "Reels/Shorts":
        return (
            f"Ты режиссёр short-form. Профиль: {profile}. Стиль: {BRAND_DNA[profile]['style']}\n"
            f"Сделай 3 сценария: 7с, 15с, 30с.\n"
            f"Формат: Хук (0-2с) → Кадры по секундам → Титры → SFX/монтаж → CTA.\n"
            f"Контекст: {user_input}"
        )
    if task == "Пост":
        return (
            f"Ты копирайтер. Профиль: {profile}. Стиль: {BRAND_DNA[profile]['style']}\n"
            f"Сделай 3 версии поста: коротко (до 600 знаков), средне (до 1200), дерзко/остро.\n"
            f"Добавь: 5 вариантов заголовка + 1 CTA.\n"
            f"Контекст: {user_input}"
        )
    if task == "Промт-пак":
        return (
            f"Ты генератор промтов. Профиль: {profile}. Стиль: {BRAND_DNA[profile]['style']}\n"
            f"Дай 3 блока:\n"
            f"1) SUNO: стиль, инструменты, настроение, структура, короткий текст/хуки (если уместно)\n"
            f"2) Видео (Sora/аналог): 5–7с луп, монтаж/эффекты/камера\n"
            f"3) Обложка: минимализм + точные детали + запреты\n"
            f"Контекст: {user_input}"
        )
    if task == "Репак текста":
        return (
            f"Ты редактор. Профиль: {profile}. Стиль: {BRAND_DNA[profile]['style']}\n"
            f"Перепакуй текст пользователя в 4 формата:\n"
            f"1) ультракоротко (1–2 строки)\n"
            f"2) пост (до 1200 знаков)\n"
            f"3) short-script (0–2с хук + 3 пункта)\n"
            f"4) 5 заголовков\n"
            f"Текст пользователя:\n{user_input}"
        )
    return user_input

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["profile"] = "NOXIRUM"
    context.user_data["awaiting"] = None
    await update.message.reply_text(
        "Готово. Выбран профиль NOXIRUM. Выбирай действие кнопками 👇",
        reply_markup=MENU,
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Как пользоваться:\n"
        "1) Выбери профиль (NOXIRUM / POLINA)\n"
        "2) Нажми задачу (План 7 дней / Reels / Пост / Промт-пак / Репак)\n"
        "3) Отправь 1–3 предложения контекста (о чём пост/трек/ролик)\n",
        reply_markup=MENU,
    )

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    profile = context.user_data.get("profile", "NOXIRUM")

    if text == "Профиль: NOXIRUM":
        context.user_data["profile"] = "NOXIRUM"
        context.user_data["awaiting"] = None
        await update.message.reply_text("Профиль переключен на NOXIRUM.", reply_markup=MENU)
        return

    if text == "Профиль: POLINA":
        context.user_data["profile"] = "POLINA"
        context.user_data["awaiting"] = None
        await update.message.reply_text("Профиль переключен на POLINA.", reply_markup=MENU)
        return

    if text in {"План 7 дней", "Reels/Shorts", "Пост", "Промт-пак", "Репак текста"}:
        context.user_data["awaiting"] = text
        await update.message.reply_text(
            f"Ок. Пришли контекст для задачи «{text}» (1–3 предложения).",
            reply_markup=MENU,
        )
        return

    if text == "Помощь":
        await help_cmd(update, context)
        return

    task = context.user_data.get("awaiting")
    if not task:
        await update.message.reply_text("Выбери задачу кнопкой 👇", reply_markup=MENU)
        return

    prompt = build_prompt(profile, task, text)

    # Responses API (рекомендуется для новых проектов) :contentReference[oaicite:1]{index=1}
    resp = client.responses.create(
        model="gpt-5-mini",
        instructions="Отвечай на русском. Давай результат блоками для копирования. Без воды.",
        input=prompt,
    )

    context.user_data["awaiting"] = None
    await update.message.reply_text(resp.output_text, reply_markup=MENU)

def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))

    if sys.platform.startswith("win"):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    app.run_polling()

if __name__ == "__main__":
    main()