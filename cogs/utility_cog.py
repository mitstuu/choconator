from discord.ext import commands, tasks
import discord
from discord import app_commands
import datetime

class UtilityCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_birthdays.start() # start the loop task for birthdays feature

    @commands.Cog.listener()
    async def on_member_join(self, member):
        # check if the member is not a bot and has no previous join date
        if (not member.bot) and (member.joined_at is None):
            # welcome card in welcome channel
            channel = discord.utils.get(member.guild.text_channels, id=775210285853835265)
            rules_channel = discord.utils.get(member.guild.text_channels, id=775210186364813372)
            embed = discord.Embed(title=f'Welcome to Choco Bar, {member.display_name}!', description=f'Please read the {rules_channel.mention}, and we hope you enjoy your stay!', color=0xd95455)
            embed.set_thumbnail(url=member.avatar.url)
            embed.set_footer(text=f'Joined at {datetime.datetime.now()}')
            if channel is not None:
                await channel.send(embed=embed)

            # welcome message in general chat
            channel = discord.utils.get(member.guild.text_channels, id=820784545426964480)
            welcomers = discord.utils.get(member.guild.roles, id=880797572166467644)
            if channel is not None and welcomers is not None:
                await channel.send(f'Welcome to Choco Bar, {member.mention}! {welcomers.mention}s, assemble!')

    # ping command to measure response time
    @app_commands.command(name="ping", description="Check the bot's latency")
    @app_commands.guilds(discord.Object(id=775209879921098792))  # your Choco Bar guild ID
    async def ping(self, interaction: discord.Interaction):
        """Reports the bot’s latency."""
        # bot.latency is in seconds; convert to ms and round
        latency_ms = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"Pong! My latency is currently {latency_ms} milliseconds (ms)")

    # command to set a user's birthday
    @commands.command(name='bday', aliases=['birthday'])
    async def birthday(self, ctx, day: int, month: int, year: int | None = None):
        """
        Set your birthday. Example: c.bday 1 1 (for January 1st)
        :param day: The day of your birthday.
        :param month: The month of your birthday.
        :param year: (optional) The year of your birthday.
        """
        try:
            birthday = datetime.date(year or 2000, month, day)
        except ValueError:
            await ctx.send("Please provide a valid birthday.")
            return
        await ctx.send(f"Birthday set to {birthday.strftime('%d %B')}.")

    # loop task for birthday checker
    @tasks.loop(hours=24)
    async def check_birthdays(self):
        return None

    # before_loop function for the loop task
    @check_birthdays.before_loop
    async def before_check_birthdays(self):
        return None

async def setup(bot):
    await bot.add_cog(UtilityCog(bot))

    guild = discord.Object(id=775209879921098792)  # your Choco Bar guild ID
    await bot.tree.sync(guild=guild)  # Sync the command tree for the specific guild