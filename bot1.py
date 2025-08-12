import sqlite3
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import asyncio

TOKEN = "8051114407:AAF8ehy5nr89NQmPIBa6JHI46jBnGgGjyCg"  # вставь токен от BotFather
PRICE_PER_ORDER = 190

# --- база данных ---
conn = sqlite3.connect("orders.db")
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT
)
""")
conn.commit()

# --- клавиатуры ---
def main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📦 Отвёз заказ", callback_data="add_order")],
        [InlineKeyboardButton(text="❌ Убрать заказ", callback_data="remove_order")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton(text="🔄 Сбросить статистику", callback_data="confirm_reset")]
    ])

def confirm_reset_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, сбросить", callback_data="reset_stats")],
        [InlineKeyboardButton(text="❌ Нет, отмена", callback_data="cancel_reset")]
    ])

# --- функции для базы ---
def add_order():
    cursor.execute("INSERT INTO orders (date) VALUES (?)", (datetime.now().isoformat(),))
    conn.commit()

def remove_order():
    cursor.execute("DELETE FROM orders WHERE id = (SELECT id FROM orders ORDER BY id DESC LIMIT 1)")
    conn.commit()

def reset_stats():
    cursor.execute("DELETE FROM orders")
    conn.commit()

def get_stats():
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())
    month_start = today_start.replace(day=1)

    cursor.execute("SELECT COUNT(*) FROM orders WHERE date >= ?", (today_start.isoformat(),))
    today_orders = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM orders WHERE date >= ?", (week_start.isoformat(),))
    week_orders = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM orders WHERE date >= ?", (month_start.isoformat(),))
    month_orders = cursor.fetchone()[0]

    return {
        "today": today_orders,
        "week": week_orders,
        "month": month_orders
    }

# --- логика бота ---
bot = Bot(token=TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer("Привет! Жми кнопки для учёта заказов 📦", reply_markup=main_keyboard())

@dp.callback_query(F.data == "add_order")
async def cb_add_order(call: types.CallbackQuery):
    add_order()
    await call.answer("Добавлено +190 ₽", show_alert=False)
    await call.message.edit_reply_markup(reply_markup=main_keyboard())

@dp.callback_query(F.data == "remove_order")
async def cb_remove_order(call: types.CallbackQuery):
    remove_order()
    await call.answer("Удалено -190 ₽", show_alert=False)
    await call.message.edit_reply_markup(reply_markup=main_keyboard())

@dp.callback_query(F.data == "stats")
async def cb_stats(call: types.CallbackQuery):
    stats = get_stats()
    await call.message.edit_text(
        f"💰 Сегодня: {stats['today'] * PRICE_PER_ORDER} ₽ ({stats['today']} заказов)\n"
        f"📊 Неделя: {stats['week'] * PRICE_PER_ORDER} ₽ ({stats['week']} заказов)\n"
        f"📆 Месяц: {stats['month'] * PRICE_PER_ORDER} ₽ ({stats['month']} заказов)",
        reply_markup=main_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data == "confirm_reset")
async def cb_confirm_reset(call: types.CallbackQuery):
    await call.message.edit_text(
        "❓ Ты уверен, что хочешь сбросить статистику? Это действие нельзя отменить.",
        reply_markup=confirm_reset_keyboard()
    )
    await call.answer()

@dp.callback_query(F.data == "reset_stats")
async def cb_reset_stats(call: types.CallbackQuery):
    reset_stats()
    await call.answer("Статистика сброшена")
    await call.message.edit_text("Статистика обнулена ✅", reply_markup=main_keyboard())

@dp.callback_query(F.data == "cancel_reset")
async def cb_cancel_reset(call: types.CallbackQuery):
    await call.answer("Сброс отменён")
    await call.message.edit_text("Действие отменено ❌", reply_markup=main_keyboard())

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
