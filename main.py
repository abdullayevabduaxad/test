import telebot
from telebot import types
from pymongo import MongoClient
from config import *

bot = telebot.TeleBot(TOKEN)

# obuna bo'lish kerak bo'lgan kanallar
CHANNELS = [
    "@qwertyyasdf1",
    "@qazxswe32k",
    "@testq1q221",
]

CHANNEL_NAMES = ["🎬 Kino Kanali", "📺 Serial Kanali", "🍿 Yangiliklar Kanali"]

# Instagram akkaunt linki
INSTAGRAM_URL = "https://www.instagram.com/goldmedi_a"
INSTAGRAM_NAME = "📸 Bizni Instagramda kuzating"
YOUTUBE_URL = "https://www.youtube.com/@Pr1me_Vision"
YOUTUBE_NAME = '📸 Bizni Yutube kanal'
# MongoDB ulanish

client = MongoClient(MONGO_URL)
db = client["Cinema_bot"]
collection = db["videos"]
users_collection = db["users"]  # foydalanuvchilarni saqlash uchun


# Kanalga video joylanganda saqlash
@bot.channel_post_handler(content_types=["video"])
def handle_channel_post(message):
    if message.chat.username == "goldmedia_0110":
        collection.insert_one({
            "file_id": message.video.file_id,
            "caption": message.caption
        })


# Obuna bo'lmagan kanallarni qaytaradi
def get_unsubscribed_channels(user_id):
    unsubscribed = []
    for ch in CHANNELS:
        try:
            status = bot.get_chat_member(ch, user_id).status
            if status in ['left', 'kicked']:
                unsubscribed.append(ch)
        except:
            unsubscribed.append(ch)
    return unsubscribed


# obuna so'rovi
def ask_to_subscribe(chat_id, unsubscribed_channels=None):
    markup = types.InlineKeyboardMarkup()

    if unsubscribed_channels is None:
        unsubscribed_channels = CHANNELS

    for ch in unsubscribed_channels:
        index = CHANNELS.index(ch)
        markup.add(
            types.InlineKeyboardButton(
                text=CHANNEL_NAMES[index],
                url=f"https://t.me/{ch[1:]}"
            )
        )

    markup.add(types.InlineKeyboardButton(text=INSTAGRAM_NAME, url=INSTAGRAM_URL))
    markup.add(types.InlineKeyboardButton(text=YOUTUBE_NAME, url=YOUTUBE_URL))
    markup.add(types.InlineKeyboardButton("✅ Tekshirish", callback_data="check"))

    bot.send_message(
        chat_id,
        '⚠️ Botdan foydalanish uchun quyidagi kanallarga obuna bo‘lishingiz shart:\n\nObuna bo‘lgach, "✅ Tekshirish" '
        'tugmasini bosing.',
        reply_markup=markup
    )


# foydalanuvchini bazaga qo‘shish
def add_user(user_id):
    if not users_collection.find_one({"user_id": user_id}):
        users_collection.insert_one({"user_id": user_id})


# /start komandasi
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    add_user(user_id)
    unsubscribed = get_unsubscribed_channels(user_id)
    if not unsubscribed:
        bot.send_message(message.chat.id, "🎬 Botdan foydalanishingiz mumkin!")
    else:
        ask_to_subscribe(message.chat.id, unsubscribed)


# "Tekshirish" tugmasi
@bot.callback_query_handler(func=lambda call: call.data == "check")
def check_callback(call):
    user_id = call.from_user.id
    unsubscribed = get_unsubscribed_channels(user_id)
    if not unsubscribed:
        bot.send_message(call.message.chat.id, "✅ Botdan foydalanishingiz mumkin!")
    else:
        names = [CHANNEL_NAMES[CHANNELS.index(ch)] for ch in unsubscribed]
        msg = "❌ Siz hali quyidagi kanallarga obuna bo‘lmadingiz:\n" + "\n".join(names)
        bot.send_message(call.message.chat.id, msg)
        ask_to_subscribe(call.message.chat.id, unsubscribed)


# 📨 /send komandasi (faqat admin uchun)
@bot.message_handler(commands=['send'])
def send_broadcast(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "❌ Sizda bu buyruqdan foydalanish huquqi yo‘q.")
        return

    bot.reply_to(message, "📨 Xabar yuboring (matn, rasm, video yoki fayl bo‘lishi mumkin):")
    bot.register_next_step_handler(message, process_broadcast)


# Xabarni barcha foydalanuvchilarga yuborish
def process_broadcast(message):
    users = users_collection.find()
    count = 0
    for user in users:
        try:
            if message.content_type == "text":
                bot.send_message(user["user_id"], message.text)
            elif message.content_type == "photo":
                bot.send_photo(user["user_id"], message.photo[-1].file_id, caption=message.caption)
            elif message.content_type == "video":
                bot.send_video(user["user_id"], message.video.file_id, caption=message.caption)
            elif message.content_type == "document":
                bot.send_document(user["user_id"], message.document.file_id, caption=message.caption)
            count += 1
        except:
            pass
    bot.send_message(message.chat.id, f"✅ Xabar {count} ta foydalanuvchiga yuborildi.")


# 🧮 /stats komandasi (faqat admin uchun)
@bot.message_handler(commands=['stats'])
def show_stats(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "❌ Sizda bu buyruqdan foydalanish huquqi yo‘q.")
        return

    users = list(users_collection.find())
    total_users = len(users)

    subscribed = 0
    unsubscribed = 0

    # har bir foydalanuvchining obuna holatini tekshirish
    for user in users:
        user_id = user["user_id"]
        try:
            status_all = [bot.get_chat_member(ch, user_id).status for ch in CHANNELS]
            if all(status not in ['left', 'kicked'] for status in status_all):
                subscribed += 1
            else:
                unsubscribed += 1
        except:
            unsubscribed += 1

    total_videos = collection.count_documents({})

    # Yakuniy natija
    text = (
        f"📊 <b>Statistika:</b>\n\n"
        f"👥 Umumiy foydalanuvchilar: <b>{total_users}</b>\n"
        f"✅ Obuna bo‘lganlar: <b>{subscribed}</b>\n"
        f"❌ Obuna bo‘lmaganlar: <b>{unsubscribed}</b>\n"
        f"🎬 Yuborilgan videolar: <b>{total_videos}</b>"
    )

    bot.send_message(message.chat.id, text, parse_mode="HTML")


# 🔧 ADMIN PANEL
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "❌ Sizda bu bo‘limdan foydalanish huquqi yo‘q.")
        return

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("📢 Xabar yuborish", callback_data="admin_send"),
        types.InlineKeyboardButton("📊 Statistika", callback_data="admin_stats"),
    )
    bot.send_message(
        message.chat.id,
        "⚙️ <b>Admin panel</b> — kerakli bo‘limni tanlang:",
        parse_mode="HTML",
        reply_markup=markup
    )


# 🔘 ADMIN PANEL CALLBACKLAR
@bot.callback_query_handler(func=lambda call: call.data in ["admin_send", "admin_stats"])
def admin_actions(call):
    if call.from_user.id != ADMIN_ID:
        bot.answer_callback_query(call.id, "❌ Siz admin emassiz!", show_alert=True)
        return

    # 📢 Xabar yuborish
    if call.data == "admin_send":
        bot.send_message(call.message.chat.id, "📨 Xabar yuboring (matn, rasm, video yoki fayl bo‘lishi mumkin):")
        bot.register_next_step_handler(call.message, process_broadcast)

    # 📊 Statistika
    elif call.data == "admin_stats":
        users = list(users_collection.find())
        total_users = len(users)

        subscribed = 0
        unsubscribed = 0

        for user in users:
            user_id = user["user_id"]
            try:
                status_all = [bot.get_chat_member(ch, user_id).status for ch in CHANNELS]
                if all(status not in ['left', 'kicked'] for status in status_all):
                    subscribed += 1
                else:
                    unsubscribed += 1
            except:
                unsubscribed += 1

        total_videos = collection.count_documents({})

        text = (
            f"📊 <b>Statistika:</b>\n\n"
            f"👥 Umumiy foydalanuvchilar: <b>{total_users}</b>\n"
            f"✅ Obuna bo‘lganlar: <b>{subscribed}</b>\n"
            f"❌ Obuna bo‘lmaganlar: <b>{unsubscribed}</b>\n"
            f"🎬 Yuborilgan videolar: <b>{total_videos}</b>"
        )
        bot.send_message(call.message.chat.id, text, parse_mode="HTML")


# Har qanday xabarni tekshirish
@bot.message_handler(func=lambda message: True)
def all_messages(message):
    user_id = message.from_user.id
    add_user(user_id)
    unsubscribed = get_unsubscribed_channels(user_id)
    if unsubscribed:
        msg = "❌ Siz hali quyidagi kanallarga obuna bo‘lmadingiz:\n" + "\n".join(
            [CHANNEL_NAMES[CHANNELS.index(ch)] for ch in unsubscribed])
        bot.send_message(message.chat.id, msg)
        ask_to_subscribe(message.chat.id, unsubscribed)
        return

    if message.text.isdigit():
        found = False
        for video in collection.find():
            if f"Kod: {message.text}" in video["caption"]:
                bot.send_video(
                    message.chat.id,
                    video["file_id"],
                    caption=video["caption"]
                )
                found = True
        if not found:
            bot.send_message(message.chat.id, "❌ Bunday kod topilmadi.")
    else:
        bot.send_message(message.chat.id, "ℹ️ Iltimos, faqat kodni yuboring (raqam).")

from flask import Flask
import threading
app = Flask(__name__)

@app.route("/", methods=["GET"])
def home():
    return "salom bot ishlayapti", 200

def run_bot():
    bot.polling(non_stop=True)

if __name__ == "__main__":
    threading.Thread(target=run_bot).start()
    app.run(host="0.0.0.0", port=5000, debug=False)

