import os, sys, time, random, string, threading, sqlite3
from urllib.parse import urlparse, parse_qs
import telebot
from telebot import types
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service

# ── CONFIGURATION ──────────────────────────────────────
BOT_TOKEN = "8722223805:AAGglwjoCygnR0YlJW8jFVXEJasFmOe37D0"
OWNER_ID = 8694597573
ADMIN_USERNAME = "@arhacker99"
DB_FILE = "ar_bot.db"

THREADS = 3                 # Railway pe 3 best hai (crash nahi hoga)
WAIT_AFTER_CLICK = 2.5       
USE_TOR = False          
# ───────────────────────────────────────────────────────

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="Markdown")

# ── DATABASE SETUP ─────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (user_id INTEGER PRIMARY KEY, username TEXT, credits INTEGER DEFAULT 5)''')
    c.execute("SELECT * FROM users WHERE user_id=?", (OWNER_ID,))
    if not c.fetchone():
        c.execute("INSERT INTO users (user_id, username, credits) VALUES (?, ?, ?)", (OWNER_ID, "Owner", 999999))
    conn.commit()
    conn.close()

def get_credits(user_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT credits FROM users WHERE user_id=?", (user_id,))
    res = c.fetchone()
    conn.close()
    return res[0] if res else 0

def update_credits(user_id, amount, add=True):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    if add:
        c.execute("UPDATE users SET credits = credits + ? WHERE user_id=?", (amount, user_id))
    else:
        c.execute("UPDATE users SET credits = credits - ? WHERE user_id=?", (amount, user_id))
    conn.commit()
    conn.close()

def add_user(user_id, username):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)", (user_id, username))
    conn.commit()
    conn.close()

init_db()

# ── SITE CONFIG ────────────────────────────────────────
PREFIXES = ["300","301","302","303","304","305","306","307","308","309","310","311","312","313","314","315","316","317","318","319","320","321","322","323","330","331","332","333","334","335","336","337","340","341","342","343","344","345","346","347","350","351","352","353","354","355","356","357","358","359","360","361","362","363","364","365","366","367","368","369","370","371","372","373","374","375","376","377","378","379"]

stats = {"success": 0, "failed": 0}
lock = threading.Lock()

def find_firefox():
    # Railway/Linux paths
    paths = ["/usr/bin/firefox-esr", "/usr/bin/firefox", "/usr/local/bin/firefox"]
    for p in paths:
        if os.path.isfile(p): return p
    return "/usr/bin/firefox-esr"

def find_geckodriver():
    for p in ["/usr/local/bin/geckodriver", "/usr/bin/geckodriver"]:
        if os.path.isfile(p): return p
    return "/usr/local/bin/geckodriver"

def gen_phone():
    return random.choice(PREFIXES) + "".join(random.choices(string.digits, k=7))

def make_driver():
    opts = Options()
    opts.binary_location = find_firefox()
    opts.add_argument("-headless")
    opts.set_preference("dom.webdriver.enabled", False)
    opts.set_preference("permissions.default.image", 2) 
    opts.set_preference("permissions.default.stylesheet", 2)
    opts.set_preference("network.http.pipelining", True)
    opts.set_preference("network.http.proxy.pipelining", True)
    
    service = Service(find_geckodriver())
    driver = webdriver.Firefox(service=service, options=opts)
    driver.set_page_load_timeout(20)
    return driver

def register_account(driver, reg_url, phone, password):
    driver.get(reg_url)
    time.sleep(1.0) 
    
    js_script = """
    let phone_input = document.querySelector('input.form-input');
    let pass_inputs = document.querySelectorAll('input.fake-password');
    if(phone_input && pass_inputs.length >= 2) {
        phone_input.value = arguments[0];
        phone_input.dispatchEvent(new Event('input', { bubbles: true }));
        pass_inputs[0].value = arguments[1];
        pass_inputs[0].dispatchEvent(new Event('input', { bubbles: true }));
        pass_inputs[1].value = arguments[1];
        pass_inputs[1].dispatchEvent(new Event('input', { bubbles: true }));
        return true;
    }
    return false;
    """
    driver.execute_script(js_script, phone, password)
    
    js_click = """
    let btns = document.querySelectorAll('button.btn_main_style, button[type="submit"]');
    for(let b of btns) {
        if(b.innerText.includes('رجسٹر') || b.className.includes('btn_main_style')) {
            b.click(); return true;
        }
    }
    return false;
    """
    driver.execute_script(js_click)
    time.sleep(WAIT_AFTER_CLICK)

def run_engine(reg_url, count, thread_id):
    driver = None
    try:
        driver = make_driver()
        for i in range(count):
            phone = gen_phone()
            pwd = "".join(random.choices(string.ascii_letters, k=8)) + "123"
            register_account(driver, reg_url, phone, pwd)
            
            with lock:
                stats["success"] += 1
                
            try:
                driver.delete_all_cookies()
                driver.execute_script("try{localStorage.clear()}catch(e){}")
            except: pass
    except Exception as e:
        print(f"Engine {thread_id} Error: {e}")
    finally:
        if driver:
            try: driver.quit()
            except: pass

def update_progress(chat_id, msg_id, total_count):
    last_val = -1
    while stats["success"] + stats["failed"] < total_count:
        current = stats["success"]
        if current != last_val:
            try:
                percent = int((current / total_count) * 100)
                bar = "█" * (percent // 10) + "░" * (10 - (percent // 10))
                bot.edit_message_text(
                    chat_id=chat_id, message_id=msg_id,
                    text=f"⚡ **AR ENGINE RUNNING** ⚡\n\n"
                         f"📊 Progress: {current}/{total_count} ({percent}%)\n"
                         f"`{bar}`\n\n"
                         f"✅ Total Success: {current}\n"
                         f"🔥 Active Engines: {THREADS}"
                )
                last_val = current
            except: pass
        time.sleep(2)

def extract_invite_code(url):
    params = parse_qs(urlparse(url).query)
    for key in ["inviteCode", "invitationCode", "invite", "ref", "code"]:
        if key in params and params[key]: return params[key][0].strip()
    return None

# ── BOT HANDLERS ───────────────────────────────────────
def main_menu(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton("🚀 START REFERRING", callback_data="start_ref")
    btn2 = types.InlineKeyboardButton("💳 BUY CREDIT", callback_data="buy_credit")
    btn3 = types.InlineKeyboardButton("👤 CHECK PROFILE", callback_data="profile")
    btn4 = types.InlineKeyboardButton(f"📞 CONTACT OWNER", url=f"https://t.me/{ADMIN_USERNAME.replace('@','')}")
    markup.add(btn1)
    markup.add(btn2, btn3)
    markup.add(btn4)
    if user_id == OWNER_ID:
        markup.add(types.InlineKeyboardButton("👑 ADMIN PANEL", callback_data="admin_panel"))
    return markup

@bot.message_handler(commands=['start'])
def send_welcome(message):
    add_user(message.from_user.id, message.from_user.username or "User")
    text = (
        "💀 **AR REGISTRATION SYSTEM** 💀\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "Welcome to the Ultimate Auto-Farmer!\n\n"
        "🎁 **Share & Get 5 Credits!**\n\n"
        "💡 **How it works?**\n"
        "1 Credit = 1 Auto Account Creation.\n"
        "Click START REFERRING to begin."
    )
    bot.send_message(message.chat.id, text, reply_markup=main_menu(message.from_user.id))

@bot.callback_query_handler(func=lambda call: call.data == "profile")
def show_profile(call):
    credits = get_credits(call.from_user.id)
    username = call.from_user.username or "User"
    text = (
        f"👤 **PROFILE**\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 ID: `{call.from_user.id}`\n"
        f"📛 Username: `@{username}`\n"
        f"💳 Credits: `{credits}`\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🔗 Share bot link to get 5 Credits: [Click Here](https://t.me/share/url?url=https://t.me/{bot.get_me().username})"
    )
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=main_menu(call.from_user.id), disable_web_page_preview=True)

@bot.callback_query_handler(func=lambda call: call.data == "buy_credit")
def buy_credits(call):
    text = (
        "💳 **BUY CREDITS**\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "1 Credit = 1 Account\n\n"
        f"To buy credits, contact the Owner directly:\n"
        f"👉 {ADMIN_USERNAME}\n\n"
        "Send him your User ID and how many credits you need."
    )
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("📞 Message Owner", url=f"https://t.me/{ADMIN_USERNAME.replace('@','')}"))
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "start_ref")
def ask_link(call):
    credits = get_credits(call.from_user.id)
    if credits <= 0:
        bot.answer_callback_query(call.id, "❌ You have 0 credits! Buy some first.", show_alert=True)
        return
    
    msg = bot.send_message(call.message.chat.id, f"🔗 **Step 1:** Paste your 92Nova Referral Link below.\n\n*(You have {credits} Credits)*")
    bot.register_next_step_handler(msg, ask_quantity)

def ask_quantity(message):
    if not message.text or "92nova" not in message.text.lower():
        bot.send_message(message.chat.id, "❌ Invalid link. Please send a valid 92Nova referral link.")
        return
    
    invite = extract_invite_code(message.text)
    if not invite:
        bot.send_message(message.chat.id, "❌ Could not find invite code in link. Make sure it has `?inviteCode=...`")
        return

    credits = get_credits(message.from_user.id)
    msg = bot.send_message(
        message.chat.id, 
        f"✅ Link Saved! Invite Code: `{invite}`\n\n"
        f"💳 How many accounts do you want to create?\n"
        f"*(Max available: {credits})*"
    )
    bot.register_next_step_handler(msg, start_registration, message.text, invite)

def start_registration(message, link, invite):
    try:
        count = int(message.text)
        credits = get_credits(message.from_user.id)
        
        if count > credits:
            bot.send_message(message.chat.id, f"❌ You only have {credits} credits.")
            return
        if count <= 0: return
        
        update_credits(message.from_user.id, count, add=False)
        
        global stats
        stats = {"success": 0, "failed": 0}
        
        msg = bot.send_message(
            message.chat.id, 
            f"⚙️ **Initializing AR Engine...**\n"
            f"Target: {count} Accounts\n"
            f"Threads: {THREADS} (Turbo)\n\n"
            f"Please wait..."
        )
        
        threading.Thread(target=update_progress, args=(message.chat.id, msg.message_id, count), daemon=True).start()
        
        per_thread = count // THREADS
        remainder = count % THREADS
        
        for w in range(THREADS):
            n = per_thread + (1 if w < remainder else 0)
            if n <= 0: continue
            t = threading.Thread(target=run_engine, args=(link, n, w+1), daemon=True)
            t.start()
            time.sleep(1.5)
        
    except ValueError:
        bot.send_message(message.chat.id, "❌ Please send a valid number.")

@bot.callback_query_handler(func=lambda call: call.data == "admin_panel")
def admin_panel(call):
    if call.from_user.id != OWNER_ID: return
    text = "👑 **OWNER ADMIN PANEL**\n\nTo add credits, send me the User ID or Username of the user.\nFormat: `@username 50` or `8694... 50`"
    msg = bot.send_message(call.message.chat.id, text)
    bot.register_next_step_handler(msg, process_admin_add)

def process_admin_add(message):
    if message.from_user.id != OWNER_ID: return
    try:
        parts = message.text.split()
        if len(parts) != 2: raise ValueError
        target = parts[0].replace("@", "")
        amount = int(parts[1])
        
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        if target.isdigit():
            c.execute("UPDATE users SET credits = credits + ? WHERE user_id=?", (amount, int(target)))
        else:
            c.execute("UPDATE users SET credits = credits + ? WHERE username LIKE ?", (amount, f"%{target}%"))
        conn.commit()
        
        if c.rowcount > 0:
            bot.send_message(message.chat.id, f"✅ Successfully added {amount} credits to {parts[0]}.")
        else:
            bot.send_message(message.chat.id, f"❌ User not found in database.")
        conn.close()
    except:
        bot.send_message(message.chat.id, "❌ Format error. Use: `@username 50` or `ID 50`")

@bot.callback_query_handler(func=lambda call: call.data == "back_main")
def back(call):
    bot.edit_message_text("💀 **AR REGISTRATION SYSTEM** 💀", call.message.chat.id, call.message.message_id, reply_markup=main_menu(call.from_user.id))

# ── RUN BOT ────────────────────────────────────────────
if __name__ == "__main__":
    print("🚀 AR TURBO BOT STARTED...")
    try:
        bot.remove_webhook()
    except: pass
    bot.infinity_polling()
