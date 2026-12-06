#!/usr/bin/env python
# pylint: disable=unused-argument, wrong-import-position
# This program is dedicated to the public domain under the CC0 license.

"""
Basic example for a bot that uses inline keyboards. For an in-depth explanation, check out
 https://github.com/python-telegram-bot/python-telegram-bot/wiki/InlineKeyboard-Example.
"""

import asyncio
import logging
import os
from pathlib import Path

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import baseball_score
import football_score
import volleyball_score
from kbo_rank import fetch_kbo_team_stats_single_line
from kleague import fetch_kfootball_team_stats

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)


async def reply(update, text):
    # Stay below Telegram's limit, including UTF-16 surrogate pairs for emoji.
    while len(text) > 2000:
        split = text.rfind("\n", 0, 2001)
        split = split if split > 0 else 2000
        await update.effective_message.reply_text(text[:split])
        text = text[split:].lstrip("\n")
    if text:
        await update.effective_message.reply_text(text)


async def baseball(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await asyncio.to_thread(baseball_score.get_baseball)
    await reply(update, msg)


async def football(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await asyncio.to_thread(football_score.get_football)
    await reply(update, msg)


async def all_score(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    scores = await asyncio.gather(
        asyncio.to_thread(baseball_score.get_baseball),
        asyncio.to_thread(football_score.get_football),
        asyncio.to_thread(volleyball_score.get_volleyball),
    )
    for title, score in zip(("야구", "축구", "배구"), scores):
        await reply(update, f"{title}\n{score}")


async def volleyball(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await asyncio.to_thread(volleyball_score.get_volleyball)
    await reply(update, msg)


async def kbo_rank(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await asyncio.to_thread(fetch_kbo_team_stats_single_line)
    await reply(update, msg)


async def kleague_rank(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = await asyncio.to_thread(fetch_kfootball_team_stats)
    await reply(update, msg)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Displays info on how to use the bot."""
    await update.message.reply_text("/all /baseball /football /volleyball /kbo /kleague")


async def mark_ready(application: Application) -> None:
    Path("/tmp/sport-bot-ready").touch()


def main() -> None:
    """Run the bot."""
    # Create the Application and pass it your bot's token.
    Path("/tmp/sport-bot-ready").unlink(missing_ok=True)
    application = Application.builder().token(os.environ["TOKEN"]).post_init(mark_ready).build()

    application.add_handler(CommandHandler(("all"), all_score))
    application.add_handler(CommandHandler("baseball", baseball))
    application.add_handler(CommandHandler("football", football))
    application.add_handler(CommandHandler("volleyball", volleyball))
    application.add_handler(CommandHandler("kbo", kbo_rank))
    application.add_handler(CommandHandler("kleague", kleague_rank))

    application.add_handler(CommandHandler("help", help_command))

    # Run the bot until the user presses Ctrl-C
    application.run_polling()


if __name__ == "__main__":
    main()
