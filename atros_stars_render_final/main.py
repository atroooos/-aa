import os
import json
import time
from flask import Flask, request
import telebot

# === CONFIG (embedded as requested) ===
TOKEN = "8347774994:AAGTRvpoPIxtFC1A4F8Q1gEHwJFe9t1fqOY"
WEBHOOK_URL_BASE = "https://atros-stars.onrender.com"
WEBHOOK_URL_PATH = "/{}/".format(TOKEN)

KASPI_NUMBER = "+77052749708"
OWNER_ID = 6149380634
STAR_PRICE = 9.9
SHOP_NAME = "Atros Stars"

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

ORDERS_FILE = "orders.json"
ORDER_LIFETIME = 60 * 60 * 24 * 3  # 3 days

if os.path.exists(ORDERS_FILE):
    with open(ORDERS_FILE, "r", encoding="utf-8") as f:
        orders = json.load(f)
else:
    orders = {}

def save_orders():
    with open(ORDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(orders, f, ensure_ascii=False, indent=2)

def cleanup_old_orders():
    now = time.time()
    to_delete = []
    for user_id, order in list(orders.items()):
        if "timestamp" in order and now - order["timestamp"] > ORDER_LIFETIME:
            to_delete.append(user_id)
    for user_id in to_delete:
        del orders[user_id]
    if to_delete:
        save_orders()

cleanup_old_orders()

# Bot handlers
@bot.message_handler(commands=['start'])
def start(msg):
    text = (
        f"👋 Привет! Добро пожаловать в магазин {SHOP_NAME}.\n\n"
        "💡 Введи, сколько звёзд ты хочешь купить (от 50 до 10 000).\n"
        f"Курс: 1⭐ = {STAR_PRICE}₸\n\n"
        "После выбора пришли чек (текстом или файлом/скриншотом)."
    )
    bot.send_message(msg.chat.id, text)

@bot.message_handler(commands=['help'])
def help_cmd(msg):
    text = ("🤖 Команды:\n"
            "/start — начать покупку\n"
            "/status — статус заказа\n"
            "/help — справка")
    bot.send_message(msg.chat.id, text)

@bot.message_handler(commands=['status'])
def status(msg):
    uid = str(msg.chat.id)
    if uid not in orders:
        bot.send_message(msg.chat.id, "У вас нет активных заказов.")
        return
    order = orders[uid]
    bot.send_message(msg.chat.id, f"📦 Статус заказа:\n{order.get('amount')}⭐ | {order.get('price')}₸\nСтатус: {order.get('status')}")

@bot.message_handler(func=lambda m: m.text and m.text.strip().isdigit())
def choose_amount(msg):
    try:
        amount = int(msg.text.strip())
    except:
        bot.send_message(msg.chat.id, "⚠️ Введите корректное число.")
        return
    if amount < 50 or amount > 10000:
        bot.send_message(msg.chat.id, "⚠️ Введи число от 50 до 10 000.")
        return
    price = round(amount * STAR_PRICE, 2)
    orders[str(msg.chat.id)] = {"amount": amount, "price": price, "status": "waiting_payment", "timestamp": time.time()}
    save_orders()
    bot.send_message(msg.chat.id, f"💫 Отлично! Ты выбрал {amount}⭐.\n💰 К оплате: {price} ₸\n\nПереведи на Kaspi номер:\n➡️ {KASPI_NUMBER}\n\nПосле оплаты отправь сюда чек (фото/скриншот/PDF).")

@bot.message_handler(func=lambda m: str(m.chat.id) in orders and orders[str(m.chat.id)]['status'] == 'waiting_payment',
                     content_types=['text', 'photo', 'document', 'video', 'audio', 'sticker'])
def receive_payment(msg):
    order = orders[str(msg.chat.id)]
    amount = order['amount']
    price = order['price']
    owner_text = (f"⚠️ Новый заказ!\n\nПокупатель: @{msg.from_user.username if msg.from_user and msg.from_user.username else msg.chat.id}\nUser ID: {msg.chat.id}\nКоличество: {amount}⭐\nСумма: {price} ₸\n\nЧтобы подтвердить: /confirm {msg.chat.id}\nЧтобы отменить: /cancel {msg.chat.id}")
    bot.send_message(OWNER_ID, owner_text)
    try:
        bot.forward_message(OWNER_ID, msg.chat.id, msg.message_id)
    except Exception as e:
        bot.send_message(OWNER_ID, f"Ошибка при пересылке файла: {e}")
    bot.send_message(msg.chat.id, "⏳ Спасибо! Чек получен и отправлен администратору для проверки.")
    orders[str(msg.chat.id)]['status'] = 'waiting_confirm'
    save_orders()

@bot.message_handler(commands=['confirm'])
def confirm(msg):
    if msg.chat.id != OWNER_ID:
        return
    try:
        parts = msg.text.split()
        if len(parts) < 2:
            bot.send_message(OWNER_ID, "Укажи user_id: /confirm <user_id>")
            return
        user_id = parts[1].strip()
        if user_id not in orders:
            bot.send_message(OWNER_ID, "❌ Заказ не найден.")
            return
        order = orders[user_id]
        amount = order['amount']
        bot.send_message(int(user_id), f"✅ Оплата подтверждена!\n🎁 Твои {amount}⭐ зачислены.\nСпасибо 💙")
        orders[user_id]['status'] = 'done'
        save_orders()
        bot.send_message(OWNER_ID, f"✅ Заказ {user_id} отмечен как выполненный.")
    except Exception as e:
        bot.send_message(OWNER_ID, f"⚠️ Ошибка в /confirm: {e}")

@bot.message_handler(commands=['cancel'])
def cancel(msg):
    if msg.chat.id != OWNER_ID:
        return
    try:
        parts = msg.text.split()
        if len(parts) < 2:
            bot.send_message(OWNER_ID, "Укажи user_id: /cancel <user_id>")
            return
        user_id = parts[1].strip()
        if user_id not in orders:
            bot.send_message(OWNER_ID, "❌ Заказ не найден.")
            return
        orders[user_id]['status'] = 'cancelled'
        save_orders()
        bot.send_message(int(user_id), "❌ Ваш заказ был отменён администратором.")
        bot.send_message(OWNER_ID, f"🚫 Заказ {user_id} отменён.")
    except Exception as e:
        bot.send_message(OWNER_ID, f"⚠️ Ошибка: {e}")

# Flask webhook handling
@app.route('/', methods=['GET'])
def index():
    return f"{SHOP_NAME} is running ✅"

@app.route(WEBHOOK_URL_PATH, methods=['POST'])
def webhook():
    json_str = request.get_data().decode('utf-8')
    update = telebot.types.Update.de_json(json_str)
    bot.process_new_updates([update])
    return '', 200

if __name__ == "__main__":
    # set webhook on startup (Telegram requires https)
    webhook_url = WEBHOOK_URL_BASE + WEBHOOK_URL_PATH
    try:
        bot.remove_webhook()
    except:
        pass
    bot.set_webhook(url=webhook_url)
    print("Webhook set to:", webhook_url)
    print("Bot started! Listening for updates...")
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
