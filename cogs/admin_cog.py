import discord
from discord import app_commands
from discord.ext import commands

from cogs.command_utils import require_permissions


class AdminCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="announce",
        description="Send a no-ping announcement in this channel.",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    async def announce(
        self,
        interaction: discord.Interaction,
        message: app_commands.Range[str, 1, 2000],
    ):
        if not await require_permissions(
            interaction,
            "manage_messages",
            ("send_messages",),
        ):
            return

        channel = interaction.channel
        if not isinstance(channel, (discord.TextChannel, discord.Thread)):
            await interaction.response.send_message(
                "Announcements are only available in text channels.",
                ephemeral=True,
            )
            return

        await channel.send(
            message,
            allowed_mentions=discord.AllowedMentions.none(),
        )
        await interaction.response.send_message(
            "Announcement sent without notifying roles or users.",
            ephemeral=True,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(AdminCog(bot))