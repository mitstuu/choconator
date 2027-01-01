import random

import discord
from discord import app_commands
from discord.ext import commands


class FunCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="coinflip", description="Flip a coin.")
    async def coinflip(self, interaction: discord.Interaction):
        result = random.choice(("Heads", "Tails"))
        await interaction.response.send_message(f"🪙 {result}!")

    @app_commands.command(name="roll", description="Roll a die with the chosen number of sides.")
    @app_commands.describe(sides="Number of sides (2-100).")
    async def roll(
        self,
        interaction: discord.Interaction,
        sides: app_commands.Range[int, 2, 100] = 6,
    ):
        result = random.randint(1, sides)
        await interaction.response.send_message(f"🎲 You rolled **{result}** (d{sides}).")

    @app_commands.command(name="eightball", description="Ask the magic 8-ball a question.")
    @app_commands.describe(question="Your question for the 8-ball.")
    async def eightball(self, interaction: discord.Interaction, question: str):
        answer = random.choice(
            (
                "It is certain.",
                "Ask again later.",
                "Signs point to yes.",
                "My sources say no.",
            )
        )
        await interaction.response.send_message(f"🎱 {answer}")


async def setup(bot):
    await bot.add_cog(FunCog(bot))