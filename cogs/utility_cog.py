import datetime

import discord
from discord import app_commands
from discord.ext import commands


MODERATION_HELP = (
    ("/kick member [reason]", "Remove a member.", "kick_members"),
    ("/ban member [reason]", "Ban a member.", "ban_members"),
    (
        "/timeout member minutes [reason]",
        "Temporarily prevent a member from chatting.",
        "moderate_members",
    ),
    ("/purge amount", "Delete up to 100 recent messages.", "manage_messages"),
)


class UtilityCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        if member.bot:
            return

        channel = discord.utils.get(member.guild.text_channels, id=775210285853835265)
        rules_channel = discord.utils.get(member.guild.text_channels, id=775210186364813372)
        if channel is not None and rules_channel is not None:
            embed = discord.Embed(
                title=f"Welcome to Choco Bar, {member.display_name}!",
                description=f"Please read the {rules_channel.mention}, and we hope you enjoy your stay!",
                color=0xd95455,
            )
            embed.set_thumbnail(url=member.display_avatar.url)
            embed.set_footer(text=f"Joined at {datetime.datetime.now()}")
            await channel.send(embed=embed)

        channel = discord.utils.get(member.guild.text_channels, id=820784545426964480)
        welcomers = discord.utils.get(member.guild.roles, id=880797572166467644)
        if channel is not None and welcomers is not None:
            await channel.send(
                f"Welcome to Choco Bar, {member.mention}! "
                f"{welcomers.mention}s, assemble!"
            )

    @app_commands.command(name="help", description="Show commands and their permissions.")
    @app_commands.guild_only()
    async def help(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="Choconator commands",
            description="Commands shown here match your server permissions.",
            color=0xd95455,
        )
        embed.add_field(
            name="Community",
            value=(
                "`/ping` — Check bot latency.\n"
                "`/birthday day month [year]` — Validate a birthday date "
                "(also available as `c.bday`).\n"
                "`/revivechat` — Encourage chat in the configured channel."
            ),
            inline=False,
        )
        embed.add_field(
            name="Fun",
            value=(
                "`/coinflip` — Flip a coin.\n"
                "`/roll [sides]` — Roll a die (2–100 sides; defaults to 6).\n"
                "`/eightball question` — Ask the magic 8-ball."
            ),
            inline=False,
        )

        permissions = interaction.permissions
        if permissions.manage_messages:
            embed.add_field(
                name="Administration (Manage Messages)",
                value=(
                    "`/announce message` — Send an announcement here without "
                    "role or user pings."
                ),
                inline=False,
            )

        moderation_commands = [
            f"`{usage}` — {description} (requires `{permission}`)."
            for usage, description, permission in MODERATION_HELP
            if getattr(permissions, permission, False)
        ]
        if moderation_commands:
            embed.add_field(
                name="Moderation",
                value="\n".join(moderation_commands),
                inline=False,
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="ping", description="Check the bot's latency.")
    @app_commands.guilds(discord.Object(id=775209879921098792))
    async def ping(self, interaction: discord.Interaction):
        latency_ms = round(self.bot.latency * 1000)
        await interaction.response.send_message(
            f"Pong! My latency is currently {latency_ms} milliseconds (ms)"
        )

    @commands.hybrid_command(
        name="birthday",
        aliases=["bday"],
        description="Validate a birthday date.",
    )
    async def birthday(
        self,
        ctx: commands.Context,
        day: int,
        month: int,
        year: int | None = None,
    ):
        """Validate a birthday date. Example: /birthday 1 1."""
        try:
            birthday = datetime.date(year or 2000, month, day)
        except ValueError:
            await ctx.send("Please provide a valid birthday.")
            return
        await ctx.send(f"Valid birthday date: {birthday.strftime('%d %B')}.")


async def setup(bot: commands.Bot):
    await bot.add_cog(UtilityCog(bot))
