import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import time
import logging
import config

# Configure logging to terminal
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Initialize bot
bot = telebot.TeleBot(config.BOT_TOKEN)

# Anti-spam dictionary
user_last_action = {}

def is_spam(user_id):
    """Check if the user is spamming the bot clicking buttons too fast."""
    current_time = time.time()
    if user_id in user_last_action:
        if current_time - user_last_action[user_id] < config.COOLDOWN_SECONDS:
            return True
    user_last_action[user_id] = current_time
    return False

def check_membership(user_id):
    """Verify if the user is a member of all required channels."""
    for channel in config.REQUIRED_CHANNELS:
        try:
            # Checking using the username (e.g., @incometechx)
            status = bot.get_chat_member(channel["username"], user_id).status
            if status not in ['member', 'administrator', 'creator']:
                return False
        except Exception as e:
            logger.error(f"Error checking membership for {channel['username']}: {e}")
            # If bot fails to check (usually because it's not an admin), return False
            return False
    return True

def generate_join_keyboard():
    """Generate side-by-side buttons for channels."""
    markup = InlineKeyboardMarkup(row_width=2)
    buttons = []
    
    for channel in config.REQUIRED_CHANNELS:
        buttons.append(InlineKeyboardButton(text=channel["name"], url=channel["url"]))
    
    # Add buttons side by side dynamically
    markup.add(*buttons)
    
    # Add the verification button at the bottom
    markup.row(InlineKeyboardButton("✅ I've Joined", callback_data="check_join"))
    return markup

@bot.message_handler(commands=['start'])
def start_command(message):
    user_id = message.from_user.id
    
    if is_spam(user_id):
        return

    logger.info(f"User {user_id} started the bot.")
    
    if check_membership(user_id):
        send_success_message(message.chat.id)
    else:
        text = (
            "👋 *Welcome to the Bot!*\n\n"
            "🔒 To use this bot, you must join our official channels first.\n"
            "Please join using the buttons below, then click *I've Joined*."
        )
        bot.send_message(
            message.chat.id, 
            text, 
            parse_mode="Markdown", 
            reply_markup=generate_join_keyboard()
        )

@bot.callback_query_handler(func=lambda call: call.data == "check_join")
def verify_join_callback(call):
    user_id = call.from_user.id
    
    if is_spam(user_id):
        bot.answer_callback_query(call.id, "⏳ Please wait a moment before clicking again.", show_alert=False)
        return

    logger.info(f"User {user_id} requested verification.")
    
    if check_membership(user_id):
        bot.answer_callback_query(call.id, "✅ Verification Successful!", show_alert=True)
        bot.delete_message(call.message.chat.id, call.message.message_id)
        send_success_message(call.message.chat.id)
    else:
        bot.answer_callback_query(
            call.id, 
            "❌ You haven't joined all channels yet! Please join IncomeTech X and IncomeTech Chat, then try again.", 
            show_alert=True
        )

def send_success_message(chat_id):
    """Send the final success message with the Contact Owner button."""
    markup = InlineKeyboardMarkup()
    contact_btn = InlineKeyboardButton(
        "👤 Contact Owner", 
        url=f"https://t.me/{config.OWNER_USERNAME}"
    )
    markup.add(contact_btn)
    
    text = (
        "🎉 *Verification Complete!*\n\n"
        "Thank you for joining our channels. You now have full access.\n"
        "If you need help, click the button below to contact Sourav."
    )
    bot.send_message(chat_id, text, parse_mode="Markdown", reply_markup=markup)

if __name__ == "__main__":
    logger.info("Bot is starting...")
    while True:
        try:
            bot.infinity_polling(timeout=10, long_polling_timeout=5)
        except Exception as e:
            logger.error(f"Critical error: {e}")
            time.sleep(5) # Auto restart cooldown
