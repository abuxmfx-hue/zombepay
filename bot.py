import os
import logging
import sqlite3
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or 0)
COMMISSION_PERCENT = float(os.getenv("COMMISSION_PERCENT", "1"))
DB_PATH = os.getenv("DB_PATH", "payuz.db")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN .env yoki Render Environment ichida kiritilmagan")

logging.basicConfig(level=logging.INFO)
bot = Bot(TOKEN)
dp = Dispatcher()

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            username TEXT,
            amount REAL NOT NULL,
            fee REAL NOT NULL,
            total REAL NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL
        )""")

def money(x):
    return f"{x:,.0f}".replace(",", " ")

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🧾 To‘lov so‘rovi yaratish", callback_data="new_order")],
        [InlineKeyboardButton(text="📋 Buyurtmalarim", callback_data="my_orders")],
        [InlineKeyboardButton(text="ℹ️ Yordam", callback_data="help")]
    ])

@dp.message(CommandStart())
async def start(message: Message):
    init_db()
    await message.answer(
        "Assalomu alaykum! PayUz xizmat botiga xush kelibsiz.\n\n"
        "Bu bot qonuniy tovar va xizmatlar uchun to‘lov so‘rovlarini boshqaradi. "
        "Hozircha to‘lovlar administrator tomonidan qo‘lda tasdiqlanadi.",
        reply_markup=main_menu()
    )

@dp.callback_query(F.data == "new_order")
async def new_order(call: CallbackQuery):
    await call.message.answer(
        "To‘lov so‘rovi yaratish uchun quyidagi ko‘rinishda yuboring:\n"
        "<code>/order summa izoh</code>\n"
        "Masalan: <code>/order 150000 Kitob xaridi</code>\n\n"
        "Summa so‘mda, izoh esa qonuniy tovar yoki xizmat nomi bo‘lsin.",
        parse_mode="HTML"
    )
    await call.answer()

@dp.message(Command("order"))
async def create_order(message: Message):
    parts = (message.text or "").split(maxsplit=2)
    if len(parts) < 3:
        await message.answer("Format: /order summa izoh\nMasalan: /order 150000 Kitob xaridi")
        return
    try:
        amount = float(parts[1].replace(",", "."))
        if amount <= 0 or amount > 100_000_000:
            raise ValueError
    except ValueError:
        await message.answer("Summani to‘g‘ri kiriting (1 dan 100 000 000 so‘mgacha).")
        return
    description = parts[2][:200]
    fee = round(amount * COMMISSION_PERCENT / 100, 2)
    total = round(amount + fee, 2)
    with db() as con:
        cur = con.execute(
            "INSERT INTO orders(user_id,username,amount,fee,total,description,created_at) VALUES(?,?,?,?,?,?,?)",
            (message.from_user.id, message.from_user.username or "", amount, fee, total,
             description, datetime.utcnow().isoformat())
        )
        order_id = cur.lastrowid
    await message.answer(
        f"✅ So‘rov #{order_id} yaratildi.\n"
        f"Xizmat/tovar: {description}\n"
        f"Summa: {money(amount)} so‘m\n"
        f"Komissiya ({COMMISSION_PERCENT:g}%): {money(fee)} so‘m\n"
        f"Jami: {money(total)} so‘m\n"
        "Holati: tekshirilmoqda."
    )
    if ADMIN_ID:
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="Tasdiqlash", callback_data=f"approve:{order_id}"),
            InlineKeyboardButton(text="Rad etish", callback_data=f"reject:{order_id}")
        ]])
        try:
            await bot.send_message(
                ADMIN_ID,
                f"🆕 Yangi so‘rov #{order_id}\n"
                f"Foydalanuvchi: {message.from_user.full_name} (@{message.from_user.username or 'username yo‘q'})\n"
                f"ID: {message.from_user.id}\n"
                f"{description}\nJami: {money(total)} so‘m",
                reply_markup=kb
            )
        except Exception:
            logging.exception("Admin xabarini yuborib bo‘lmadi")

@dp.callback_query(F.data.startswith("approve:"))
async def approve(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    order_id = int(call.data.split(":")[1])
    with db() as con:
        row = con.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        if row:
            con.execute("UPDATE orders SET status='approved' WHERE id=?", (order_id,))
    if row:
        await bot.send_message(row["user_id"], f"✅ #{order_id} so‘rovingiz administrator tomonidan tasdiqlandi.")
        await call.message.edit_reply_markup(reply_markup=None)
        await call.answer("Tasdiqlandi")
    else:
        await call.answer("So‘rov topilmadi", show_alert=True)

@dp.callback_query(F.data.startswith("reject:"))
async def reject(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        await call.answer("Ruxsat yo‘q", show_alert=True)
        return
    order_id = int(call.data.split(":")[1])
    with db() as con:
        row = con.execute("SELECT * FROM orders WHERE id=?", (order_id,)).fetchone()
        if row:
            con.execute("UPDATE orders SET status='rejected' WHERE id=?", (order_id,))
    if row:
        await bot.send_message(row["user_id"], f"❌ #{order_id} so‘rovingiz rad etildi. Tafsilot uchun administratorga murojaat qiling.")
        await call.message.edit_reply_markup(reply_markup=None)
        await call.answer("Rad etildi")
    else:
        await call.answer("So‘rov topilmadi", show_alert=True)

@dp.callback_query(F.data == "my_orders")
async def my_orders(call: CallbackQuery):
    with db() as con:
        rows = con.execute(
            "SELECT id,amount,total,description,status FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10",
            (call.from_user.id,)
        ).fetchall()
    if not rows:
        result = "Hozircha buyurtmalaringiz yo‘q."
    else:
        labels = {"pending": "Tekshirilmoqda", "approved": "Tasdiqlangan", "rejected": "Rad etilgan"}
        result = "\n\n".join(
            f"#{r['id']} — {r['description']}\nJami: {money(r['total'])} so‘m\nHolati: {labels.get(r['status'], r['status'])}"
            for r in rows
        )
    await call.message.answer(result)
    await call.answer()

@dp.callback_query(F.data == "help")
async def help_cb(call: CallbackQuery):
    await call.message.answer(
        "Yordam: /order summa izoh — to‘lov so‘rovi yaratadi.\n"
        "Masalan: /order 50000 Konsultatsiya.\n"
        "Komissiya: 1%. Savollar bo‘lsa administratorga yozing."
    )
    await call.answer()

@dp.message(Command("admin"))
async def admin(message: Message):
    if message.from_user.id != ADMIN_ID or not ADMIN_ID:
        return
    with db() as con:
        total = con.execute("SELECT COUNT(*) n FROM orders").fetchone()["n"]
        pending = con.execute("SELECT COUNT(*) n FROM orders WHERE status='pending'").fetchone()["n"]
    await message.answer(f"Admin panel\nJami so‘rovlar: {total}\nKutilayotgan: {pending}")

async def main():
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
