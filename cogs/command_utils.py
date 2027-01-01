from collections.abc import Awaitable

import discord


async def require_permissions(
    interaction: discord.Interaction,
    user_permission: str,
    bot_permissions: tuple[str, ...] = (),
) -> bool:
    if not getattr(interaction.permissions, user_permission, False):
        await interaction.response.send_message(
            f"You need the `{user_permission}` permission to use this command.",
            ephemeral=True,
        )
        return False

    missing_permissions = [
        permission
        for permission in bot_permissions
        if not getattr(interaction.app_permissions, permission, False)
    ]
    if missing_permissions:
        missing = ", ".join(f"`{permission}`" for permission in missing_permissions)
        await interaction.response.send_message(
            f"I need these permissions to complete that action: {missing}.",
            ephemeral=True,
        )
        return False

    return True


async def complete_action(
    interaction: discord.Interaction,
    action: Awaitable[object],
    success_message: str,
) -> None:
    try:
        await action
    except discord.HTTPException:
        await interaction.response.send_message(
            "Discord could not complete that action. Check the target's role "
            "position and the bot's permissions.",
            ephemeral=True,
        )
    else:
        await interaction.response.send_message(success_message, ephemeral=True)
