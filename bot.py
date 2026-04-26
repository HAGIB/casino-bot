import telebot
from telebot import types
import random
import sqlite3

TOKEN = "8397021918:AAH8m9qKOYvuSj50QdcsOrVHKo4ChPoJI9k"
ADMIN_ID = "7373003588"
VERSION = "0.1"
bot = telebot.TeleBot(TOKEN)

conn = sqlite3.connect('casino.db', check_same_thread=False)
cursor = conn.cursor()

cursor.execute('DROP TABLE IF EXISTS users')
cursor.execute('''CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    username TEXT,
    balance INTEGER DEFAULT 500,
    total_won INTEGER DEFAULT 0,
    total_lost INTEGER DEFAULT 0,
    banned INTEGER DEFAULT 0,
    ban_reason TEXT DEFAULT ''
)''')
conn.commit()

def get_user(user_id, username=""):
    uid = str(user_id)
    cursor.execute("SELECT * FROM users WHERE user_id=?", (uid,))
    row = cursor.fetchone()
    if not row:
        cursor.execute("INSERT INTO users (user_id, username) VALUES (?, ?)", (uid, username))
        conn.commit()
        return {"balance": 500, "total_won": 0, "total_lost": 0, "banned": 0, "ban_reason": "", "username": username}, uid
    return {"balance": row[2], "total_won": row[3], "total_lost": row[4], "banned": row[5], "ban_reason": row[6] if len(row) > 6 and row[6] else "", "username": row[1]}, uid

def update_user(uid, bal, won, lost, banned=0, username="", ban_reason=""):
    cursor.execute("UPDATE users SET balance=?, total_won=?, total_lost=?, banned=?, ban_reason=?, username=? WHERE user_id=?",
                   (bal, won, lost, banned, ban_reason, username, uid))
    conn.commit()

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("🎰 Слоты", "🎡 Рулетка", "🎲 Кости")
    markup.add("💰 Баланс", "📊 Статистика")
    return markup

def admin_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("👥 Игроки", "🔨 Бан", "🔓 Разбан")
    markup.add("💰 Выдать фишки", "📢 Рассылка")
    markup.add("📊 Статистика сервера")
    markup.add("🔙 Выход из админки")
    return markup

@bot.message_handler(commands=['start'])
def start(message):
    user, uid = get_user(message.from_user.id, message.from_user.username or "игрок")
    if user['banned']:
        bot.send_message(message.chat.id, f"⛔ Ты забанен.\nПричина: {user.get('ban_reason','')}")
        return
    update_user(uid, user['balance'], user['total_won'], user['total_lost'], 0, message.from_user.username or "")
    bot.send_message(message.chat.id, 
        f"✊ Здарова, эт бот KL3NCY!\n🎰 Здесь казик и прочее, развлекайся\n🆔 Твой ID: {uid}\n📌 Версия: {VERSION}",
        reply_markup=main_menu())

@bot.message_handler(commands=['admin'])
def admin_cmd(message):
    if str(message.from_user.id) != ADMIN_ID:
        bot.send_message(message.chat.id, "❌ Нет доступа.")
        return
    bot.send_message(message.chat.id, "🔑 Админ-панель:", reply_markup=admin_menu())

@bot.message_handler(func=lambda msg: msg.text == "👥 Игроки" and str(msg.from_user.id) == ADMIN_ID)
def admin_players(msg):
    cursor.execute("SELECT user_id, username, balance, banned, ban_reason FROM users ORDER BY balance DESC LIMIT 20")
    rows = cursor.fetchall()
    text = "👥 Игроки:\n"
    for r in rows:
        name = r[1] or r[0]
        status = "🚫" if r[3] else "✅"
        reason = f" ({r[4]})" if r[3] and r[4] else ""
        text += f"{status} {name} - {r[2]} фишек (ID: {r[0]}){reason}\n"
    bot.send_message(msg.chat.id, text)

@bot.message_handler(func=lambda msg: msg.text == "🔨 Бан" and str(msg.from_user.id) == ADMIN_ID)
def admin_ban_ask(msg):
    bot.send_message(msg.chat.id, "Введи ID и причину через пробел:", reply_markup=types.ForceReply())

@bot.message_handler(func=lambda msg: msg.text == "🔓 Разбан" and str(msg.from_user.id) == ADMIN_ID)
def admin_unban_ask(msg):
    bot.send_message(msg.chat.id, "Введи ID для разбана:", reply_markup=types.ForceReply())

@bot.message_handler(func=lambda msg: msg.text == "💰 Выдать фишки" and str(msg.from_user.id) == ADMIN_ID)
def admin_give_ask(msg):
    bot.send_message(msg.chat.id, "Введи ID и сумму через пробел:", reply_markup=types.ForceReply())

@bot.message_handler(func=lambda msg: msg.text == "📢 Рассылка" and str(msg.from_user.id) == ADMIN_ID)
def admin_broadcast_ask(msg):
    bot.send_message(msg.chat.id, "Введи текст рассылки:", reply_markup=types.ForceReply())

@bot.message_handler(func=lambda msg: msg.text == "📊 Статистика сервера" and str(msg.from_user.id) == ADMIN_ID)
def admin_server_stats(msg):
    cursor.execute("SELECT COUNT(*), SUM(balance), SUM(total_won), SUM(total_lost) FROM users")
    row = cursor.fetchone()
    bot.send_message(msg.chat.id, f"📊 Сервер:\nИгроков: {row[0]}\nФишек: {row[1]}\nВыиграно: {row[2]}\nПроиграно: {row[3]}\nВерсия: {VERSION}")

@bot.message_handler(func=lambda msg: msg.text == "🔙 Выход из админки" and str(msg.from_user.id) == ADMIN_ID)
def admin_exit(msg):
    bot.send_message(msg.chat.id, "Вышел.", reply_markup=main_menu())

@bot.message_handler(func=lambda msg: msg.reply_to_message and str(msg.from_user.id) == ADMIN_ID)
def admin_actions(msg):
    text = msg.text.strip()
    reply = msg.reply_to_message.text
    if "ID и причину" in reply:
        parts = text.split(maxsplit=1)
        target = parts[0]
        reason = parts[1] if len(parts) > 1 else "не указана"
        user, uid = get_user(target)
        update_user(uid, user['balance'], user['total_won'], user['total_lost'], 1, user.get('username',''), reason)
        try: bot.send_message(int(target), f"⛔ Ты забанен.\nПричина: {reason}")
        except: pass
        bot.send_message(msg.chat.id, f"🚫 {target} забанен.")
    elif "для разбана" in reply:
        user, uid = get_user(text)
        update_user(uid, user['balance'], user['total_won'], user['total_lost'], 0)
        try: bot.send_message(int(text), "✅ Ты разбанен!")
        except: pass
        bot.send_message(msg.chat.id, f"✅ {text} разбанен.")
    elif "и сумму" in reply:
        parts = text.split()
        if len(parts) >= 2:
            user, uid = get_user(parts[0])
            new_bal = user['balance'] + int(parts[1])
            update_user(uid, new_bal, user['total_won'], user['total_lost'], user['banned'])
            bot.send_message(msg.chat.id, f"💰 Выдано {parts[1]} фишек {parts[0]}.")
    elif "текст рассылки" in reply:
        cursor.execute("SELECT user_id FROM users WHERE banned=0")
        users = cursor.fetchall()
        count = 0
        for u in users:
            try:
                bot.send_message(int(u[0]), f"📢 ОБНОВЛЕНИЕ v{VERSION}:\n\n{text}")
                count += 1
            except: pass
        bot.send_message(msg.chat.id, f"📢 Отправлено {count} игрокам.")

@bot.message_handler(func=lambda msg: msg.text == "💰 Баланс")
def balance(msg):
    user, _ = get_user(msg.from_user.id)
    bot.send_message(msg.chat.id, f"💰 Баланс: {user['balance']} фишек")

@bot.message_handler(func=lambda msg: msg.text == "📊 Статистика")
def stats(msg):
    user, _ = get_user(msg.from_user.id)
    bot.send_message(msg.chat.id, f"📊 Статистика:\nБаланс: {user['balance']}\nВыиграно: {user['total_won']}\nПроиграно: {user['total_lost']}\nВерсия: {VERSION}")

@bot.message_handler(func=lambda msg: msg.text == "🎰 Слоты")
def slots(msg):
    user, uid = get_user(msg.from_user.id)
    if user['banned']:
        bot.send_message(msg.chat.id, "⛔ Ты забанен.")
        return
    if user['balance'] < 50:
        bot.send_message(msg.chat.id, "❌ Нужно 50 фишек!")
        return
    emojis = ["🍒", "🍋", "🍊", "💎", "7️⃣", "🔔", "⭐", "🍇"]
    r = [random.choice(emojis) for _ in range(3)]
    win = 0
    if r[0] == r[1] == r[2]:
        if r[0] == "7️⃣": win = 500
        elif r[0] == "💎": win = 300
        else: win = 150
    elif r[0] == r[1] or r[1] == r[2] or r[0] == r[2]:
        win = 25
    new_bal = user['balance'] - 50 + win
    update_user(uid, new_bal, user['total_won'] + win, user['total_lost'] + (50 if win == 0 else 0))
    text = f"🎰 {' | '.join(r)}\n" + (f"🎉 +{win} фишек!" if win > 0 else "😢 Проигрыш.")
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🎰 Крутить ещё (50)", callback_data="slot_again"))
    bot.send_message(msg.chat.id, f"{text}\nБаланс: {new_bal}", reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.text == "🎡 Рулетка")
def roulette_menu(msg):
    markup = types.InlineKeyboardMarkup(row_width=3)
    markup.add(
        types.InlineKeyboardButton("🔴 Красное x2", callback_data="r_red"),
        types.InlineKeyboardButton("🟢 Зелёное x14", callback_data="r_green"),
        types.InlineKeyboardButton("⚫ Чёрное x2", callback_data="r_black"),
        types.InlineKeyboardButton("1-12 x3", callback_data="r_1_12"),
        types.InlineKeyboardButton("13-24 x3", callback_data="r_13_24"),
        types.InlineKeyboardButton("25-36 x3", callback_data="r_25_36"),
        types.InlineKeyboardButton("Чётное x2", callback_data="r_even"),
        types.InlineKeyboardButton("Нечётное x2", callback_data="r_odd")
    )
    bot.send_message(msg.chat.id, "🎡 Ставка:", reply_markup=markup)

@bot.message_handler(func=lambda msg: msg.text == "🎲 Кости")
def dice_menu(msg):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton(">7 x2", callback_data="d_over7"),
        types.InlineKeyboardButton("=7 x4", callback_data="d_exact7"),
        types.InlineKeyboardButton("<7 x2", callback_data="d_under7"),
        types.InlineKeyboardButton("Дубль x3", callback_data="d_double")
    )
    bot.send_message(msg.chat.id, "🎲 Ставка:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user, uid = get_user(call.from_user.id)
    if user['banned']:
        bot.answer_callback_query(call.id, "Ты забанен.", show_alert=True)
        return
    if call.data == "slot_again":
        slots(call.message)
        return
    if user['balance'] < 50:
        bot.answer_callback_query(call.id, "❌ Нужно 50 фишек!", show_alert=True)
        return
    win = 0
    data = call.data
    if data.startswith("r_"):
        bet = data[2:]
        number = random.randint(0, 36)
        reds = [1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36]
        color = "green" if number == 0 else ("red" if number in reds else "black")
        if bet == "red" and color == "red": win = 100
        elif bet == "black" and color == "black": win = 100
        elif bet == "green" and color == "green": win = 700
        elif bet == "even" and number % 2 == 0 and number != 0: win = 100
        elif bet == "odd" and number % 2 == 1: win = 100
        elif bet == "1_12" and 1 <= number <= 12: win = 150
        elif bet == "13_24" and 13 <= number <= 24: win = 150
        elif bet == "25_36" and 25 <= number <= 36: win = 150
        result_text = f"🎡 {number} ({color})"
    elif data.startswith("d_"):
        bet = data[2:]
        d1, d2 = random.randint(1, 6), random.randint(1, 6)
        total = d1 + d2
        if bet == "over7" and total > 7: win = 100
        elif bet == "exact7" and total == 7: win = 200
        elif bet == "under7" and total < 7: win = 100
        elif bet == "double" and d1 == d2: win = 150
        result_text = f"🎲 {d1}+{d2}={total}"
    new_bal = user['balance'] - 50 + win
    update_user(uid, new_bal, user['total_won'] + win, user['total_lost'] + (50 if win == 0 else 0))
    text = result_text + "\n" + (f"🎉 +{win}" if win > 0 else "😢 Проигрыш.")
    bot.edit_message_text(f"{text}\nБаланс: {new_bal}", call.message.chat.id, call.message.message_id)

bot.infinity_polling()
