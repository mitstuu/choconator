from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from cogs.command_utils import complete_action, require_permissions


class ModerationCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="kick", description="Remove a member from the server.")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    @app_commands.describe(reason="Why the member is being kicked.")
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str | None = None,
    ):
        if not await require_permissions(
            interaction,
            "kick_members",
            ("kick_members",),
        ):
            return
        await complete_action(
            interaction,
            member.kick(reason=reason),
            f"Kicked {member.mention}.",
        )

    @app_commands.command(name="ban", description="Ban a member from the server.")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    @app_commands.describe(reason="Why the member is being banned.")
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: str | None = None,
    ):
        if not await require_permissions(
            interaction,
            "ban_members",
            ("ban_members",),
        ):
            return
        await complete_action(
            interaction,
            member.ban(reason=reason),
            f"Banned {member.mention}.",
        )

    @app_commands.command(
        name="timeout",
        description="Temporarily prevent a member from chatting.",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(
        minutes="Timeout duration, from 1 minute to 28 days.",
        reason="Why the member is being timed out.",
    )
    async def timeout(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        minutes: app_commands.Range[int, 1, 40320],
        reason: str | None = None,
    ):
        if not await require_permissions(
            interaction,
            "moderate_members",
            ("moderate_members",),
        ):
            return
        await complete_action(
            interaction,
            member.timeout(timedelta(minutes=minutes), reason=reason),
            f"Timed out {member.mention} for {minutes} minute(s).",
        )

    @app_commands.command(
        name="purge",
        description="Delete recent messages from this channel.",
    )
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.describe(amount="Number of recent messages to delete (1-100).")
    async def purge(
        self,
        interaction: discord.Interaction,
        amount: app_commands.Range[int, 1, 100],
    ):
        if not await require_permissions(
            interaction,
            "manage_messages",
            ("manage_messages", "read_message_history"),
        ):
            return

        channel = interaction.channel
        if not isinstance(channel, (discord.TextChannel, discord.Thread)):
            await interaction.response.send_message(
                "Messages can only be purged from text channels or threads.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)
        try:
            deleted = await channel.purge(limit=amount)
        except discord.HTTPException:
            await interaction.followup.send(
                "Discord could not delete those messages. Check the bot's channel permissions.",
                ephemeral=True,
            )
        else:
            await interaction.followup.send(
                f"Deleted {len(deleted)} message(s).",
                ephemeral=True,
            )


async def setup(bot: commands.Bot):
    await bot.add_cog(ModerationCog(bot))