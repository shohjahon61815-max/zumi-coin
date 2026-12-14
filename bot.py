import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime
import telebot
from telebot import types

BOT_TOKEN = os.getenv("BOT_TOKEN", "9236564823:AAEelzaBZA6DwhwYqMYh3_2GGFTAaO1M7nQ")
ADMIN_ID = 8014418451
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://shohjahon61815-max.github.io/zumi-coin/")
BANNER_PHOTO = os.getenv("BANNER_PHOTO", "")

CHANNELS = [
    {"id": "@zumi_coin", "title": "Zumi Coin Kanal", "reward": 250},
    {"id": "@zumi_promo", "title": "Zumi Promo Kanal", "reward": 250},
    {"id": "@zumi_chati", "title": "Zumi Chat", "reward": 250},
]

DB_FILE = "zumi_db.json"
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"ZumiCoin bot is running")

    def log_message(self, format, *args):
        return


def start_port_server():
    port = int(os.getenv("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def load_db():
    if not os.path.exists(DB_FILE):
        return {
            "users": {},
            "blocked": [],
            "promos": {"ZUMI100": 500, "ZUMI2026": 1000},
            "used_promos": {},
        }
    with open(DB_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def ensure_user(data, uid):
    s_uid = str(uid)
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    month_str = now.strftime("%Y-%m")

    if s_uid not in data["users"]:
        data["users"][s_uid] = {
            "coins": 1000,
            "referrals": 0,
            "claimed_tasks": [],
            "first_seen": today_str,
            "last_seen": today_str,
            "last_month": month_str,
        }
    else:
        data["users"][s_uid]["last_seen"] = today_str
        data["users"][s_uid]["last_month"] = month_str

    if uid in data["blocked"]:
        data["blocked"].remove(uid)
    return data["users"][s_uid]


def is_subscribed_all(uid):
    for ch in CHANNELS:
        try:
            member = bot.get_chat_member(ch["id"], uid)
            if member.status in ("left", "kicked"):
                return False, ch["id"]
        except Exception:
            return False, ch["id"]
    return True, None


def main_menu_kb(uid):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row(types.KeyboardButton("🪙 Zumi Coin", web_app=types.WebAppInfo(url=WEBAPP_URL)))
    kb.row("📋 Vazifalar", "👥 Do'st taklif qilish")
    kb.row("🎟️ Promokod", "💰 Balans")
    if uid == ADMIN_ID:
        kb.row("👑 Admin Panel")
    return kb


def welcome_caption(user_coins):
    return (
        "🎮 <b>Hammasi tekin — barchasi qo'lingizda!</b>\n\n"
        "🎁 Bepul <b>Zumi</b> tangalarini yig'ing, vazifalarni bajaring va "
        "<b>Shashka</b> hamda <b>Shaxmat</b> o'yinlarida tangalarni <b>1.5x</b> ga ko'paytiring.\n"
        "Do'stlarni taklif qilib baraban aylantiring!\n\n"
        f"💰 Joriy balans: <b>{user_coins} Zumi</b>\n"
        "📢 Reklama va hamkorlik: @ToychiyevShohjahon"
    )


@bot.message_handler(commands=["start"])
def cmd_start(message):
    uid = message.from_user.id
    parts = message.text.split()
    ref_id = None
    if len(parts) > 1 and parts[1].startswith("ref_"):
        try:
            ref_id = int(parts[1].replace("ref_", ""))
        except ValueError:
            ref_id = None

    data = load_db()
    is_new = str(uid) not in data["users"]
    u = ensure_user(data, uid)

    if is_new and ref_id and ref_id != uid and str(ref_id) in data["users"]:
        data["users"][str(ref_id)]["referrals"] += 1
        data["users"][str(ref_id)]["coins"] += 500

    save_db(data)

    cap = welcome_caption(u["coins"])
    kb = main_menu_kb(uid)

    if BANNER_PHOTO:
        bot.send_photo(uid, BANNER_PHOTO, caption=cap, reply_markup=kb)
    else:
        bot.send_message(uid, cap, reply_markup=kb)


@bot.message_handler(func=lambda m: m.text == "💰 Balans")
def btn_balance(message):
    data = load_db()
    u = ensure_user(data, message.from_user.id)
    save_db(data)
    bot.send_message(
        message.chat.id,
        f"💰 Sizning balansingiz: <b>{u['coins']} Zumi</b>\n👥 Taklif qilingan do'stlar: <b>{u['referrals']}</b>",
    )


@bot.message_handler(func=lambda m: m.text == "👥 Do'st taklif qilish")
def btn_invite(message):
    uid = message.from_user.id
    bot_info = bot.get_me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{uid}"
    bot.send_message(
        message.chat.id,
        "👥 <b>Do'stlarni taklif qiling va bonus oling!</b>\n\n"
        f"🔗 Sizning shaxsiy havolangiz:\n<code>{ref_link}</code>\n\n"
        "Har bir yangi do'st uchun <b>+500 Zumi</b> beriladi.",
    )


@bot.message_handler(func=lambda m: m.text == "📋 Vazifalar")
def btn_tasks(message):
    uid = message.from_user.id
    data = load_db()
    u = ensure_user(data, uid)
    save_db(data)

    kb = types.InlineKeyboardMarkup(row_width=1)
    for ch in CHANNELS:
        done = ch["id"] in u["claimed_tasks"]
        status_txt = "✅ Bajarildi" if done else f"➕ +{ch['reward']} Zumi"
        kb.add(
            types.InlineKeyboardButton(
                f"{ch['title']} ({ch['id']}) — {status_txt}",
                url=f"https://t.me/{ch['id'].lstrip('@')}",
            )
        )
    kb.add(types.InlineKeyboardButton("🔄 Obunani tekshirish va coin olish", callback_data="check_subs"))

    bot.send_message(
        message.chat.id,
        "📋 <b>Majburiy vazifalar:</b>\n\n"
        "Quyidagi kanallar va chatga a'zo bo'ling, so'ng <b>«Obunani tekshirish va coin olish»</b> tugmasini bosing:\n"
        "• @zumi_coin\n• @zumi_promo\n• @zumi_chati",
        reply_markup=kb,
    )


@bot.callback_query_handler(func=lambda c: c.data == "check_subs")
def cb_check_subs(call):
    uid = call.from_user.id
    ok, missing_ch = is_subscribed_all(uid)
    if not ok:
        bot.answer_callback_query(
            call.id,
            f"❌ Siz hali {missing_ch} ga a'zo bo'lmadingiz!",
            show_alert=True,
        )
        return

    data = load_db()
    u = ensure_user(data, uid)
    added = 0
    for ch in CHANNELS:
        if ch["id"] not in u["claimed_tasks"]:
            u["claimed_tasks"].append(ch["id"])
            u["coins"] += ch["reward"]
            added += ch["reward"]
    save_db(data)

    if added > 0:
        bot.answer_callback_query(call.id, f"✅ +{added} Zumi balansingizga qo'shildi!", show_alert=True)
        bot.send_message(call.chat.id, f"🎉 Tabriklaymiz! Vazifalar uchun <b>+{added} Zumi</b> berildi. Balans: <b>{u['coins']} Zumi</b>.")
    else:
        bot.answer_callback_query(call.id, "ℹ️ Bu vazifalar uchun coin allaqachon olingan.", show_alert=True)


@bot.message_handler(func=lambda m: m.text == "🎟️ Promokod")
def btn_promo(message):
    msg = bot.send_message(message.chat.id, "🎟️ Promokod nomini kiriting:")
    bot.register_next_step_handler(msg, process_user_promo)


def process_user_promo(message):
    uid = message.from_user.id
    code = (message.text or "").strip().upper()
    data = load_db()
    u = ensure_user(data, uid)
    used_list = data["used_promos"].setdefault(str(uid), [])

    if code in used_list:
        bot.send_message(message.chat.id, "❌ Siz bu promokoddan allaqachon foydalangansiz.")
        return

    if code not in data["promos"]:
        bot.send_message(message.chat.id, "❌ Bunday promokod topilmadi.")
        return

    reward = data["promos"][code]
    used_list.append(code)
    u["coins"] += reward
    save_db(data)
    bot.send_message(message.chat.id, f"✅ Promokod faollashtirildi! Sizga <b>+{reward} Zumi</b> berildi.")


# ==================== ADMIN PANEL (FAQAT 8014418451) ====================
@bot.message_handler(func=lambda m: m.text == "👑 Admin Panel" or m.text.startswith("/admin"))
def admin_panel(message):
    if message.from_user.id != ADMIN_ID:
        return

    data = load_db()
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    month_str = now.strftime("%Y-%m")

    total_users = len(data["users"])
    blocked_count = len(data["blocked"])
    today_users = sum(1 for u in data["users"].values() if u.get("last_seen") == today_str)
    month_users = sum(1 for u in data["users"].values() if u.get("last_month") == month_str)

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("➕ Promokod qo'shish", callback_data="admin_add_promo"))

    text = (
        "👑 <b>ADMIN STATISTIKASI</b>\n\n"
        f"👤 Jami /start bosganlar: <b>{total_users}</b>\n"
        f"🚫 Bloklaganlar: <b>{blocked_count}</b>\n"
        f"📅 Bugun kirganlar: <b>{today_users}</b>\n"
        f"🗓 Shu oy kirganlar: <b>{month_users}</b>\n\n"
        f"🎟️ Mavjud promokodlar: <b>{len(data['promos'])} ta</b>"
    )
    bot.send_message(message.chat.id, text, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data == "admin_add_promo" and c.from_user.id == ADMIN_ID)
def cb_admin_add_promo(call):
    msg = bot.send_message(
        call.message.chat.id,
        "Yangi promokod qo'shish uchun quyidagi formatda yozing:\n"
        "<code>PROMONOMI COIN_MIQDORI</code>\n\n"
        "Masalan:\n<code>ZUMI500 500</code>",
    )
    bot.register_next_step_handler(msg, save_new_promo)


def save_new_promo(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = (message.text or "").strip().split()
    if len(parts) != 2:
        bot.send_message(message.chat.id, "❌ Format xato! Masalan: <code>ZUMI500 500</code>")
        return

    code = parts[0].upper()
    try:
        coins = int(parts[1])
        if coins <= 0:
            raise ValueError()
    except ValueError:
        bot.send_message(message.chat.id, "❌ Coin miqdori musbat butun son bo'lishi kerak.")
        return

    data = load_db()
    data["promos"][code] = coins
    save_db(data)
    bot.send_message(message.chat.id, f"✅ Promokod saqlandi: <b>{code}</b> → <b>+{coins} Zumi</b>")


if __name__ == "__main__":
    start_port_server()
    bot.infinity_polling(skip_pending=True)
