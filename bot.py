import os
import asyncio
import discord
from discord.ext import commands
from dotenv import load_dotenv
import yt_dlp 
from dataclasses import dataclass, field

load_dotenv()
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

@dataclass
class Track:
    title: str
    url: str


@dataclass
class GuildPlayer:
    queue: list = field(default_factory=list)
    index: int = 0
    manual: bool = False  # True when a button stopped the song


players: dict[int, GuildPlayer] = {}


def get_player(guild_id: int) -> GuildPlayer:
    return players.setdefault(guild_id, GuildPlayer())


def fetch_playlist(url: str) -> list[Track]:
    opts = {"extract_flat": True, "quiet": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    entries = info.get("entries") or [info]
    return [
        Track(e.get("title", "Unknown"), e.get("url") or f"https://www.youtube.com/watch?v={e['id']}")
        for e in entries if e
    ]

#starts the bot
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")


#join command
@bot.tree.command(name="join", description="Join your voice channel")
async def join(interaction: discord.Interaction):
    #ches if usser is in a voice channel
    if not interaction.user.voice:
        await interaction.response.send_message("Join a voice channel first.", ephemeral=True)
        return
    channel = interaction.user.voice.channel
    vc = interaction.guild.voice_client
    if vc:
        await vc.move_to(channel)
    else:
        await channel.connect()
    await interaction.response.send_message(f"Joined {channel.name}")

#leave command
@bot.tree.command(name="leave", description="Leave the voice channel")
async def leave(interaction: discord.Interaction):
    vc = interaction.guild.voice_client
    #checks if user is in vc
    if not vc:
        await interaction.response.send_message("I'm not in a voice channel.", ephemeral=True)
        return
    await vc.disconnect()
    await interaction.response.send_message("Left the voice channel.")



bot.run(os.getenv("DISCORD_TOKEN"))