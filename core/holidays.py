"""Configurable holiday greetings for the daily routine."""

import datetime
import json
import random
from pathlib import Path

import util
from core import log


HOLIDAYS_FILE = Path("resources/holidays.json")


def easter_sunday(year):
    """Return Gregorian Easter Sunday using the Meeus/Jones/Butcher algorithm.
       Simple Lovely. Making it a fixed day would be too easy, I guess.
    """
    golden_year = year % 19
    century, year_in_century = divmod(year, 100)
    leap_centuries, century_remainder = divmod(century, 4)
    lunar_correction = (century + 8) // 25
    solar_correction = (century - lunar_correction + 1) // 3
    epact = (19 * golden_year + century - leap_centuries - solar_correction + 15) % 30
    leap_years, year_remainder = divmod(year_in_century, 4)
    weekday_correction = (32 + 2 * century_remainder + 2 * leap_years - epact - year_remainder) % 7
    exception = (golden_year + 11 * epact + 22 * weekday_correction) // 451
    month, day = divmod(epact + weekday_correction - 7 * exception + 114, 31)
    return datetime.date(year, month, day + 1)


def is_holiday(holiday, today):
    """Match a fixed DD.MM date or a day offset from Easter Sunday."""
    if not holiday.get("enabled", True):
        return False
    if "date" in holiday:
        return holiday["date"] == today.strftime("%d.%m")
    return today == easter_sunday(today.year) + datetime.timedelta(days=holiday["easter_offset"])


@log.safe_call
async def send_holiday_messages(bot, today=None):
    """Send the configured greetings matching today's date."""
    today = today or datetime.date.today()
    config = json.loads(HOLIDAYS_FILE.read_text(encoding="utf-8"))
    if not config.get("enabled", True):
        return
    holidays = config["holidays"]
    ids = [holiday["id"] for holiday in holidays]
    if len(set(ids)) != len(ids):
        raise ValueError("Holiday IDs must be unique")
    matches = [holiday for holiday in holidays if is_holiday(holiday, today)]
    if not matches:
        return

    channel_id = config.get("channel_id") or util.LABAR_CHANNEL_ID
    for holiday in matches:
        try:
            holiday_id = holiday["id"]
            gif_link = f"[!]({random.choice(holiday['gifs'])})"
            before, separator, after = holiday["message"].rpartition("!")
            message = f"{before}{gif_link}{after}" if separator else f"{after}{gif_link}"
            await bot.get_channel(channel_id).send(message)
            log.write(f"Holiday {holiday_id} for {today}: sent in channel {channel_id}")
        except Exception as error:
            log.error(error)
