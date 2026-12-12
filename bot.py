
import os
import json
from datetime import datetime, timedelta, timezone

from telegram import (
    Update,
    MenuButtonCommands,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
)

# =====================================
# BOT CONFIGURATION
# =====================================

TOKEN = os.getenv("9143177491:AAGipCC5uEuQwIGStqBqs50E7SgzHh5-KgM")

if not TOKEN:
    raise ValueError("Please set your BOT_TOKEN environment variable.")

DATA_FILE = "koinkaster_data.json"

CHANNEL_LINK = "https://t.me/koinkasterl"

BOT_USERNAME = "KoinkasterBot"  # Change if your bot username differs.

REFERRAL_RATE = 0.07
EARNING_REWARD = 0.1
WELCOME_BONUS = 2
EARNING_COOLDOWN = 10

# =====================================
# CPA LINKS
# =====================================

CPA_LINKS = [
    "https://asiafilm.org/4/43fba31217e2057884e2fc80182b9659",
    "https://uplcm.com/4/12476750",
    "https://idolizedoffice.com/2Phedc",
    "https://asiafilm.org/4/104cdaf48b4331671f28c2e18c838b07",
    "https://uplcm.com/4/12476749",
    "https://idolizedoffice.com/tPTZ3R",
    "https://uplcm.com/4/12476739",
    "https://asiafilm.org/4/a9bbca474cbe1100ad3537f4f87a81b4",
    "https://idolizedoffice.com/jQkWPB",
    "https://uplcm.com/4/12476737",
    "https://uplcm.com/4/12476739",
    "https://asiafilm.org/4/9221b3bd1c0a2daae54d3833099c2faf",
    "https://idolizedoffice.com/e67iCq",
    "https://asiafilm.org/4/591f7e02a702842857bc6bdb21213732",
]

# =====================================
# DATABASE
# =====================================

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as file:
                return json.load(file)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


users = load_data()


def save_data():
    with open(DATA_FILE, "w") as file:
        json.dump(users, file, indent=4)


def get_user(user_id):
    user_id = str(user_id)

    if user_id not in users:
        users[user_id] = {
            "coins": 0,
            "referral_earnings": 0,
            "referrer": None,
            "started": False,
            "current_link_index": 0,
            "last_mine_time": None,
        }

    user = users[user_id]

    # Support users already saved in an older version.
    user.setdefault("coins", 0)
    user.setdefault("referral_earnings", 0)
    user.setdefault("referrer", None)
    user.setdefault("started", False)
    user.setdefault("current_link_index", 0)
    user.setdefault("last_mine_time", None)

    return user


# =====================================
# REFERRAL FUNCTIONS
# =====================================

def get_direct_referrals(user_id):
    user_id = str(user_id)

    return [
        uid for uid, data in users.items()
        if data.get("referrer") == user_id
    ]


def get_total_team_members(user_id, visited=None):
    user_id = str(user_id)

    if visited is None:
        visited = set()

    if user_id in visited:
        return 0

    visited.add(user_id)

    total = 0

    for referral_id in get_direct_referrals(user_id):
        if referral_id not in visited:
            total += 1
            total += get_total_team_members(referral_id, visited)

    return total


def pay_referral_commission(user_id, reward):
    user_id = str(user_id)

    referrer_id = users[user_id].get("referrer")

    if referrer_id and referrer_id in users:
        commission = round(reward * REFERRAL_RATE, 6)

        users[referrer_id]["coins"] = round(
            users[referrer_id]["coins"] + commission, 6
        )

        users[referrer_id]["referral_earnings"] = round(
            users[referrer_id]["referral_earnings"] + commission, 6
        )


# =====================================
# START COMMAND
# =====================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user = get_user(user_id)

    if not user["started"]:

        # Record a valid referral only once.
        if context.args:
            referrer_id = context.args[0]

            if (
                referrer_id in users
                and referrer_id != user_id
                and user["referrer"] is None
            ):
                user["referrer"] = referrer_id

        user["coins"] = round(
            user["coins"] + WELCOME_BONUS, 6
        )

        user["started"] = True

        save_data()

        message = (
            "🎉 Welcome to Koinkaster!\n\n"
            f"🎁 Welcome Bonus: {WELCOME_BONUS} Coins\n"
            f"⛏️ Earn {EARNING_REWARD} Coins every "
            f"{EARNING_COOLDOWN} seconds.\n\n"
            "Use /earn to start earning.\n"
            "Use /balance to check your wallet.\n"
            "Use /referral to access your referral centre.\n\n"
            f"📢 Join our Telegram channel:\n{CHANNEL_LINK}"
        )

    else:
        message = (
            "Welcome back to Koinkaster! 👋\n\n"
            "Use /earn to continue earning coins.\n"
            "Use /balance to check your wallet."
        )

    await update.message.reply_text(message)


# =====================================
# EARN COMMAND
# =====================================

async def earn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user = get_user(user_id)

    if not CPA_LINKS:
        await update.message.reply_text(
            "No earning links are currently available."
        )
        return

    now = datetime.now(timezone.utc)

    last_mine_time = user.get("last_mine_time")

    if last_mine_time:
        try:
            last_time = datetime.fromisoformat(last_mine_time)

            if last_time.tzinfo is None:
                last_time = last_time.replace(tzinfo=timezone.utc)

            elapsed = (now - last_time).total_seconds()

            if elapsed < EARNING_COOLDOWN:
                remaining = int(EARNING_COOLDOWN - elapsed) + 1

                await update.message.reply_text(
                    f"⏳ Please wait {remaining} seconds before "
                    "earning again."
                )
                return

        except ValueError:
            pass

    # Credit the mining reward.
    user["coins"] = round(
        user["coins"] + EARNING_REWARD, 6
    )

    user["last_mine_time"] = now.isoformat()

    # Pay 7% commission to the direct referrer.
    pay_referral_commission(user_id, EARNING_REWARD)

    # Select the next CPA link for this individual user.
    index = user["current_link_index"] % len(CPA_LINKS)

    link = CPA_LINKS[index]

    # Rotate to the next link for the user's next earning request.
    user["current_link_index"] = (
        index + 1
    ) % len(CPA_LINKS)

    save_data()

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "👉 CLICK HERE TO EARN",
                url=link
            )
        ]
    ])

    await update.message.reply_text(
        "🎯 Earn 0.1 Koinkaster Coins!\n\n"
        "Complete the task using the button below.\n\n"
        "💰 Reward: 0.1 Coins",
        reply_markup=keyboard
    )


# =====================================
# REFERRAL CENTRE
# =====================================

async def referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user = get_user(user_id)

    direct_referrals = len(get_direct_referrals(user_id))

    total_team = get_total_team_members(user_id)

    referral_link = (
        f"https://t.me/{BOT_USERNAME}?start={user_id}"
    )

    earnings = user["referral_earnings"]

    message = (
        "👥 KOINKASTER REFERRAL CENTRE\n\n"
        f"👤 Direct Referrals: {direct_referrals}\n"
        f"🌳 Total Team Members: {total_team}\n"
        f"💰 Referral Earnings: {earnings:.6f} Coins\n\n"
        f"🎁 Commission Rate: 7%\n\n"
        "🔗 YOUR PERSONAL REFERRAL LINK:\n"
        f"{referral_link}\n\n"
        "Invite friends and earn 7% whenever your "
        "direct referrals earn mining coins!"
    )

    await update.message.reply_text(message)


# =====================================
# BALANCE COMMAND
# =====================================

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user = get_user(user_id)

    message = (
        "💰 YOUR KOINKASTER WALLET\n\n"
        f"🪙 Total Coins: {user['coins']:.6f}\n"
        f"👥 Referral Earnings: "
        f"{user['referral_earnings']:.6f} Coins"
    )

    await update.message.reply_text(message)


# =====================================
# BOT COMMAND MENU
# =====================================

async def post_init(application):
    commands = [
        ("start", "Start Koinkaster"),
        ("earn", "Earn coins"),
        ("balance", "Check your balance"),
        ("reffer", "Open referral centre"),
        ("referral", "Open referral centre"),
    ]

    from telegram import BotCommand

    await application.bot.set_my_commands(
        [BotCommand(command, description) for command, description in commands]
    )

    await application.bot.set_chat_menu_button(
        menu_button=MenuButtonCommands()
    )


# =====================================
# MAIN FUNCTION
# =====================================

def main():
    application = (
        ApplicationBuilder()
        .token(TOKEN)
        .post_init(post_init)
        .build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("earn", earn))
    application.add_handler(CommandHandler("balance", balance))
    application.add_handler(CommandHandler("reffer", referral))
    application.add_handler(CommandHandler("referral", referral))

    print("Koinkaster bot is starting...")

    application.run_polling()


if __name__ == "__main__":
    main()
              
