import json
import os
import threading
from flask import Flask, jsonify
from flask_cors import CORS
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# --- Configuration ---
TOKEN = '8231758308:AAHzAvEtxvSneTSy9F28ZTULTBy6ZDWeyHY'
DATA_FILE = 'users.json'
PRE_DECIDED_MESSAGE = "⚠️ GEOFENCE ALERT: The device has moved OUTSIDE the boundary!"

# --- Flask Setup (The Bridge) ---
server = Flask(__name__)
CORS(server) # Allows your HTML page to talk to this script
app_bot = None # Global bot instance

# --- Helper Functions ---
def load_users():
    if not os.path.exists(DATA_FILE): return []
    try:
        with open(DATA_FILE, 'r') as f: return json.load(f)
    except: return []

def save_users(users):
    with open(DATA_FILE, 'w') as f: json.dump(users, f)

# --- Bot Commands ---
async def login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    users = load_users()
    if user_id not in users:
        users.append(user_id)
        save_users(users)
        await update.message.reply_text("✅ Logged in! You'll now receive GPS updates.")
    else:
        await update.message.reply_text("You are already logged in.")

async def logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_chat.id
    users = load_users()
    if user_id in users:
        users.remove(user_id)
        save_users(users)
        await update.message.reply_text("👋 Logged out.")
    else:
        await update.message.reply_text("You aren't logged in.")

# --- The "Send Message" Trigger ---
@server.route('/trigger_alert', methods=['GET'])
def trigger_alert():
    """This function is called by your HTML Tracker via the Web"""
    users = load_users()
    if not users: return jsonify({"status": "no users"}), 200

    # Use the bot instance to send messages
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    async def broadcast():
        for user_id in users:
            try:
                await app_bot.bot.send_message(chat_id=user_id, text=PRE_DECIDED_MESSAGE)
            except Exception as e:
                print(f"Error sending to {user_id}: {e}")

    loop.run_until_complete(broadcast())
    return jsonify({"status": "sent", "count": len(users)}), 200

# --- Execution ---
def run_flask():
    server.run(host='0.0.0.0', port=5000)

if __name__ == '__main__':
    app_bot = Application.builder().token(TOKEN).build()
    app_bot.add_handler(CommandHandler("login", login))
    app_bot.add_handler(CommandHandler("logout", logout))

    # Start Flask in a background thread
    threading.Thread(target=run_flask).start()

    print("Backend API running on port 5000...")
    print("Bot is running...")
    app_bot.run_polling()
