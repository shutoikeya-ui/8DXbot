
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

intents = discord.Intents.default()

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


@bot.event
async def on_ready():
    print(f"ログイン成功: {bot.user}")

    await bot.tree.sync()
    print("スラッシュコマンド同期完了")


@bot.tree.command(
    name="ping",
    description="Botの動作確認"
)
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(
        "8DXbot は正常に動作しています！"
    )


token = os.getenv("DISCORD_TOKEN")

if not token:
    raise RuntimeError("DISCORD_TOKEN が設定されていません")

bot.run(token)
