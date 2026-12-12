import asyncio
from interactions import (
    Extension,
    slash_command,
    SlashContext,
    slash_option,
    OptionType,
    SlashCommandChoice,
)

import util
from core import log


def setup(bot):
    Reddit(bot)


SUBBREDDITS = {
    "Anime Memes": "goodanimemes",
    "Anti Meme": "antimeme",
    "Birds aren't real": "BirdsArentReal",
    "Dank Memes": "dankmemes",
    "Football Circlejerk": "soccercirclejerk",
    "Formula Dank": "formuladank",
    "ich_iel": "ich_iel",
    "JoJo": "ShitPostCrusaders",
    "Kopiernudeln": "kopiernudeln",
    "LeagueOfMemes": "leagueofmemes",
    "OK Brudi Mongo": "okbrudimongo",
    "Pferde sind Kacke": "pferdesindkacke",
    "Scientific Shitpost": "ScienceShitposts",
    "Vexillology Circlejerk": "vexillologycirclejerk",
    "Wortwitzkasse": "wortwitzkasse",
    "You don't surf": "youdontsurf",
}


class Reddit(Extension):
    @slash_command(name="reddit", description="Zufälliges Reddit Meme")
    @slash_option(
        name="subreddit",
        description="Subreddit",
        required=True,
        opt_type=OptionType.STRING,
        choices=[SlashCommandChoice(name=name, value=value) for name, value in SUBBREDDITS.items()],
    )
    async def reddit_function(self, ctx: SlashContext, subreddit):
        await ctx.defer()
        link = await asyncio.to_thread(get_reddit_link, subreddit)
        if link is None:
            await ctx.send(embed=util.get_error_embed("api_down"))
            return
        await ctx.send(link)


def get_reddit_link(subreddit):
    url = f"https://meme-api.com/gimme/{subreddit}"

    response = log.safe_request(url, log_message="Reddit")
    if response is None: return None

    if not isinstance(response, dict):
        log.write(f"ERROR: Reddit API returned an invalid response for {subreddit}")
        return None

    title = response.get("title")
    link = response.get("postLink")
    previews = response.get("preview")
    if (
        not isinstance(title, str) or not title.strip()
        or not isinstance(link, str) or not link.strip()
        or not isinstance(previews, list) or not previews
        or not isinstance(previews[-1], str) or not previews[-1].strip()
    ):
        log.write(f"ERROR: Reddit API returned incomplete meme data for {subreddit}")
        return None
    picture_link = previews[-1]

    return f"[`{title}`](<{link}>) | [Bild Link]({picture_link})"
