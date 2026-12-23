import asyncio
import datetime
from functools import partial

from interactions import Task, IntervalTrigger, DateTrigger

from core import holidays, log
from extensions import lol_patchnotes, reddit
from extensions import weather
from extensions.formula1 import formula1

import util
import secret


@log.safe_call
async def formula1_info(bot, now):
    """If it's Monday or Thursday and the corresponding message hasn't been sent, send a message with f1 info"""
    if now.weekday() not in (0, 3):
        return
    embed = await asyncio.to_thread(formula1.auto_info)
    if embed is not None:
        if (now.weekday() == 0 and not util.message_sent("rawe_ceek")) or (
            now.weekday() == 3 and not util.message_sent("race_schedule")
        ):
            await bot.get_channel(util.SPORTS_CHANNEL_ID).send(embed=embed)


@log.safe_call
async def update_patchnotes(bot):
    """Updates the patchnotes if there are new ones and sends them to the channel"""
    embed = lol_patchnotes.update()
    if embed:
        await bot.get_channel(util.LABAR_CHANNEL_ID).send(embed=embed)


@log.safe_call
async def patchnotes(bot, now):
    """Check for new patchnotes and send them if they exist"""
    try:
        await update_patchnotes(bot)
        g = partial(update_patchnotes, bot)
        Task(g, DateTrigger(now.replace(hour=20, minute=20))).start()
        if now.weekday() == 1:  # Patches normally on Tuesday
            for i in range(3):
                Task(g, DateTrigger(now.replace(hour=(21 + i), minute=20))).start()
    except Exception as e:
        log.error(e)


@log.safe_call
async def day_dependent(bot):
    """Send a message on certain days of the week"""
    if datetime.datetime.now().weekday() == 4 and not util.message_sent("friday_krabs"):
        await bot.get_channel(util.LABAR_CHANNEL_ID).send(file="resources/congratssailer.mp4")
    elif datetime.datetime.now().weekday() == 0 and not util.message_sent("monday_krabs"):
        await bot.get_channel(util.LABAR_CHANNEL_ID).send(file="resources/risesailer.mp4")


@log.safe_call
async def daily_meme(bot):
    """Every day, send a meme until the bot is finished or dead"""
    sent_already, day_count = util.day_counter(update=False)
    if sent_already:
        return
    link = await asyncio.to_thread(reddit.get_reddit_link, "LeagueOfMemes")
    if link is None:
        log.write("Daily meme skipped: Reddit API unavailable; day counter unchanged")
        return
    message = f"Jeden Tag ein Meme senden bis ich fertig oder tot bin.\nTag {day_count}\n{link}"
    await bot.get_channel(util.COMEDY_CHANNEL_ID).send(message)
    util.day_counter()


@log.safe_call
async def temperature(bot, now):
    """If it's before 9 am, check if the sun is killing people and send a message if so"""
    if now.time() < datetime.time(hour=9):
        embed, file = weather.is_sun_killing(now)
        if embed:
            await bot.get_channel(util.LABAR_CHANNEL_ID).send(embed=embed, file=file)


async def daily_messages(bot):
    """Daily procedure"""
    log.write("Running daily procedure")
    
    now = datetime.datetime.now()

    await holidays.send_holiday_messages(bot, now.date())
    await day_dependent(bot)
    await daily_meme(bot)
    await temperature(bot, now)
    
    await formula1_info(bot, now)
    await patchnotes(bot, now)

    await secret.main(bot)
