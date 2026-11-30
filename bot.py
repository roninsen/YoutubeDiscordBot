import os
import asyncio
import discord
from discord.ext import commands
from dotenv import load_dotenv
import yt_dlp 
from dataclasses import dataclass, field
import logging
import random

#create the bots and loads the libraries
load_dotenv()
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)
if not discord.opus.is_loaded():
    discord.opus.load_opus("/opt/homebrew/lib/libopus.dylib")

#basic class for eac track in the queue
@dataclass
class Track:
    title: str
    url: str

#class for the play list
@dataclass
class GuildPlayer:
    queue: list = field(default_factory=list)
    index: int = 0
    manual: bool = False  # True when a button stopped the song


players: dict[int, GuildPlayer] = {}


def get_player(guild_id: int) -> GuildPlayer:
    return players.setdefault(guild_id, GuildPlayer())

#fetches the playlist from the url and returns a list of tracks
def fetch_playlist(url: str) -> list[Track]:
    opts = {"extract_flat": True, "quiet": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    entries = info.get("entries") or [info]
    return [
        Track(e.get("title", "Unknown"), e.get("url") or f"https://www.youtube.com/watch?v={e['id']}")
        for e in entries if e
    ]

FFMPEG_OPTS = {"options": "-vn"}


DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

#converts the audio from the video so it can be played in discord
def download_audio(video_url: str) -> str:
    opts = {
        "format": "bestaudio/best",
        "quiet": True,
        "noplaylist": True,
        "outtmpl": os.path.join(DOWNLOAD_DIR, "%(id)s.%(ext)s"),
        "remote_components": ["ejs:github"],
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(video_url, download=True)
        return ydl.prepare_filename(info)

#plays the current track in the queue
async def play_current(guild: discord.Guild):
    player = get_player(guild.id)
    vc = guild.voice_client
    loop = asyncio.get_running_loop()
    track = player.queue[player.index]
    filepath = await loop.run_in_executor(None, download_audio, track.url)

    def after(error):
        if error:
            print("Playback error:", error)
        if player. manual:  # a button already set the new index
            player.manual =False
            asyncio.run_coroutine_threadsafe(play_current(guild), loop)
        elif player.index + 1 < len(player.queue):
            player.index += 1
            asyncio.run_coroutine_threadsafe(play_current(guild), loop)

    source = discord.PCMVolumeTransformer(discord.FFmpegPCMAudio(filepath, **FFMPEG_OPTS), volume=1.0)
    vc.play(source, after=after)

#jumps to the next position in the queue and plays it
async def go_to(guild: discord.Guild, new_index: int):
    player = get_player(guild.id)
    vc = guild.voice_client
    player.index = new_index
    if vc.is_playing() or vc.is_paused():
        player.manual = True
        vc.stop()  # triggers after(), which plays the new index
    else:
        await play_current(guild)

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

#test command to play a beep sound
@bot.tree.command(name="beep", description="Play a test tone")
async def beep(interaction: discord.Interaction):
    if not interaction.user.voice:
        await interaction.response.send_message("Join a voice channel first.", ephemeral=True)
        return
    if not interaction.guild.voice_client:
        await interaction.user.voice.channel.connect()
    vc = interaction.guild.voice_client
    vc.play(discord.FFmpegPCMAudio("sine=frequency=440:duration=5", before_options="-f lavfi", options="-vn"))
    await interaction.response.send_message("Playing a 5 second beep.")

#command to sgtart playig a playlist or video from a url
@bot.tree.command(name="play", description="Play a YouTube playlist or video link")
async def play(interaction: discord.Interaction, url: str):
    if not interaction.user.voice:
        await interaction.response.send_message("Join a voice channel first.", ephemeral=True)
        return
    await interaction.response.defer()
    if not interaction.guild.voice_client:
        await interaction.user.voice.channel.connect()
    loop = asyncio.get_running_loop()
    tracks = await loop.run_in_executor(None, fetch_playlist, url)
    if not tracks:
        await interaction.followup.send("I couldn't find any tracks at that link.")
        return
    player = get_player(interaction.guild.id)
    player.queue = tracks
    await go_to(interaction.guild, 0)
    await interaction.followup.send(f"Loaded {len(tracks)} tracks. Now playing: **{tracks[0].title}**")

#command to shuffle the rest of the playlist
@bot.tree.command(name="shuffle", description="Shuffle the rest of the playlist")
async def shuffle(interaction: discord.Interaction):
    player = get_player(interaction.guild.id)
    if len(player.queue) < 2:
        await interaction.response.send_message(
            "Play a playlist first. There's nothing to shuffle.", ephemeral=True
        )
        return
    upcoming = player.queue[player.index + 1:]
    if not upcoming:
        await interaction.response.send_message(
            "That's the last track, so there's nothing left to shuffle.", ephemeral=True
        )
        return
    random.shuffle(upcoming)
    player.queue = player.queue[: player.index + 1] + upcoming
    preview = "\n".join(f"{i + 1}. {t.title}" for i, t in enumerate(upcoming[:3]))
    await interaction.response.send_message(
        f"Shuffled {len(upcoming)} upcoming tracks. Up next:\n{preview}"
    )

if __name__ == "__main__":
    bot.run(os.getenv("DISCORD_TOKEN"))