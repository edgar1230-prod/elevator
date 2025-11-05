from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
import datetime
import os
import aiosqlite

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher(bot)

DB_FILE = "lift_status.db"

async def init_db():
    """Инициализация базы данных"""
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS status (
                id INTEGER PRIMARY KEY,
                lift TEXT NOT NULL,
                time TEXT,
                user TEXT
            )
        """)
        
        # Проверяем, есть ли запись
        async with db.execute("SELECT COUNT(*) FROM status") as cursor:
            count = await cursor.fetchone()
            if count[0] == 0:
                await db.execute(
                    "INSERT INTO status (id, lift, time, user) VALUES (1, 'работает', NULL, NULL)"
                )
        await db.commit()

async def get_status():
    """Получить текущий статус из БД"""
    async with aiosqlite.connect(DB_FILE) as db:
        async with db.execute("SELECT lift, time, user FROM status WHERE id = 1") as cursor:
            row = await cursor.fetchone()
            return {"lift": row[0], "time": row[1], "user": row[2]}

async def update_status(lift, time, user):
    """Обновить статус в БД"""
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute(
            "UPDATE status SET lift = ?, time = ?, user = ? WHERE id = 1",
            (lift, time, user)
        )
        await db.commit()

@dp.message_handler(commands=['start', 'status'])
async def show_status(message: types.Message):
    status = await get_status()
    text = f"🚪 Лифт сейчас: {status['lift']}"
    if status['time']:
        text += f"\nОбновлено: {status['time']} от {status['user']}"
    buttons = [
        [types.InlineKeyboardButton("🚫 Не работает", callback_data="off"),
         types.InlineKeyboardButton("✅ Работает", callback_data="on")]
    ]
    await message.answer(text, reply_markup=types.InlineKeyboardMarkup(inline_keyboard=buttons))

@dp.callback_query_handler(lambda c: c.data in ['on', 'off'])
async def change_status(callback: types.CallbackQuery):
    user = callback.from_user.first_name
    time_now = datetime.datetime.now().strftime("%d.%m %H:%M")
    
    if callback.data == 'on':
        await update_status("работает", time_now, user)
    else:
        await update_status("не работает", time_now, user)
    
    text = f"🚪 Лифт сейчас: {'работает' if callback.data == 'on' else 'не работает'}\nОбновлено: {time_now} от {user}"
    await callback.message.edit_text(text, reply_markup=callback.message.reply_markup)
    await callback.answer("Состояние обновлено ✅")

async def on_startup(dp):
    """Инициализация при запуске"""
    await init_db()
    print("✅ База данных инициализирована")
    print("🤖 Бот запущен и готов к работе")

if __name__ == "__main__":
    executor.start_polling(dp, on_startup=on_startup)
