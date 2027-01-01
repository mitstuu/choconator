# Description: Main file for the Choconator bot.

import os
from pathlib import Path

import discord
from dotenv import load_dotenv
from discord.ext import commands
import importlib

load_dotenv()

# set intents
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

# environment variables
CHOCONATOR_TOKEN: str = os.getenv('CHOCONATOR_TOKEN', '')
if not CHOCONATOR_TOKEN:
    print("Error: CHOCONATOR_TOKEN environment variable is not set.")
    raise SystemExit(1)

# bot instance
bot = commands.Bot(command_prefix='c.', intents=intents, help_command=None)

# load cogs
cog_directory = Path(__file__).resolve().parent / 'cogs'
async def load_cogs():
    for cog_path in cog_directory.glob('*.py'):
        if not cog_path.name.startswith('__'):
            cog_name = cog_path.stem
            try:
                module = importlib.import_module(f'cogs.{cog_name}')
                setup = getattr(module, 'setup', None)
                if setup is None:
                    continue
                await setup(bot)
                print(f'Successfully loaded cog: {cog_name}')
            except Exception as e:
                print(f'Failed to load cog {cog_name}: {e}')

## events

# check if bot is ready
@bot.event
async def on_ready():
    if bot.user is None:
        print("Logged in, but bot user information is unavailable.")
    else:
        print(f"Logged in as {bot.user} (ID: {bot.user.id}), app ID: {bot.application_id}")

    servers = ''
    
    for guilds in bot.guilds:
        servers += f'{guilds.name}\n'
    print(f'Connected to {len(bot.guilds)} server(s):\n{servers}')

    guild = discord.Object(id=775209879921098792)
    synced_guild = await bot.tree.sync(guild=guild)
    print(f"Synced {len(synced_guild)} guild command(s):", 
          [c.name for c in synced_guild])

    for cmd in synced_guild:   # Print the synced commands
        print(f" • {cmd.name}")

    global_synced = await bot.tree.sync()
    print(f"Global sync now has {len(global_synced)} command(s)") # Sync commands globally
    
    for cmd in global_synced:   # Print the synced commands
        print(f" • {cmd.name}")
    
    await bot.change_presence(activity=discord.Game(name='/help'))

# event for disconnecting
@bot.event
async def on_disconnect():
    print('Choconator has disconnected from Discord!')


# run the bot

async def main():
    # Load all cogs before connecting so Cog listeners register in time
    await load_cogs()
    await bot.start(CHOCONATOR_TOKEN)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())