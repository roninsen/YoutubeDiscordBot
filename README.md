# YoutubeDiscordBot

YouTube Discord Music Bot

The Discord boat loads in youtube playlist or videos from a url and plays it in a voice channel. There is also a command to shuffle a playlist.

The Problem

The problem is that friends cant listen to the same music together in a discord voice channel. This bot allows for that to happen. Friends can have fun making a youtube playlist together and just chilling in vc together listening to the same music.

How It Works

The bot checks that the user is in a voice channel, and then joins it.
yt-dlp reads the link and returns a list of tracks. These are stored in a per-server GuildPlayer queue.
The bot downloads the current song's audio into a local downloads/ folder and plays it through FFmpeg into the voice channel.
When a song ends, an after callback fires and either moves to the next track or, if a jump was requested, plays the track that was already selected. 
/shuffle reshuffles only the tracks after the current one, so what is playing and what already played stay in place.

Tech Stack
Language: Python 3.13
Libraries: discord.py[voice], yt-dlp[default], python-dotenv, PyNaCl, davey
External tools: FFmpeg (audio), Deno (needed by yt-dlp to read YouTube), Opus (voice codec)

Setup(assumed for mac)

download python3 ffmpeg deno and opus

git clone https://github.com/roninsen/YoutubeDiscordBot.git
cd YoutubeDiscordBot
python3.13 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
(everytime you open a new terminal you need to run source venv/bin/activate)

to create the bot go to
https://discord.com/developers/applications and make a new application
Open the Bot tab, click Reset Token, and copy it.
Open OAuth2 → URL Generator. Under Scopes check bot and applications.commands. Under Bot Permissions check Connect, Speak, and Send Messages.
Open the generated URL in your browser and invite the bot to a server you own.

then create a file called .env which will contain DISCORD_TOKEN=yourtoken no spaces

then run the bot by doing python3 bot.py
in discord join a vc then run /join then you can play songs by using /play and can shuffle by using /shuffle

Roadmap
[x] Set up bot skeleton with token loading, .gitignore, and requirements.txt
[x] /join and /leave slash commands
[x] Track / GuildPlayer classes and yt-dlp playlist extraction into a queue
[x] /play with FFmpeg playback and automatic advance to the next track
[x] Attempted fix for silent playback (volume wrapper)
[x] /shuffle built on a feature branch and merged into main
[ ] /next and /previous commands (or Next/Previous buttons)
[ ] /pause, /resume, and /stop

System Diagram:
i couldnt figure out how to add it here but its in the github


Demo:https://www.youtube.com/watch?v=eOS3xXdBfNc

