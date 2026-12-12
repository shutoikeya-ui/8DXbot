
import os
import io
import logging

import aiohttp
import discord
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

# =========================
# 設定
# =========================

LOUNGE_URL = "https://lounge.mkcentral.com"
CURRENT_SEASON = int(os.getenv("CURRENT_SEASON", "16"))
GAME = "mk8dx"

intents = discord.Intents.default()

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)


# =========================
# Lounge APIからプレイヤー情報を取得
# =========================

async def get_player(player_name: str):
    url = f"{LOUNGE_URL}/api/player/details"

    params = {
        "name": player_name,
        "season": CURRENT_SEASON,
        "game": GAME
    }

    timeout = aiohttp.ClientTimeout(total=15)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.get(url, params=params) as response:
            if response.status != 200:
                return None

            data = await response.json()

    # 完全一致のみ許可
    if not isinstance(data, dict):
        return None

    if data.get("name") != player_name:
        return None

    return data


# =========================
# MMR推移グラフ
# =========================

def create_mmr_graph(player):
    changes = player.get("mmrChanges", [])

    events = [
        event for event in changes
        if event.get("reason") == "Table"
        and event.get("newMmr") is not None
    ]

    events.reverse()

    if not events:
        return None

    first = events[0]

    history = [
        first["newMmr"] - first.get("mmrDelta", 0)
    ]

    history.extend(
        event["newMmr"] for event in events
    )

    fig, ax = plt.subplots(figsize=(10, 4))

    ax.plot(
        range(len(history)),
        history,
        linewidth=2
    )

    ax.set_title(
        f"{player['name']} - Season {CURRENT_SEASON}"
    )

    ax.set_xlabel("Matches")
    ax.set_ylabel("MMR")
    ax.grid(True, alpha=0.3)

    image = io.BytesIO()

    fig.tight_layout()
    fig.savefig(image, format="png", dpi=150)
    plt.close(fig)

    image.seek(0)

    return image


# =========================
# Bot起動・コマンド同期
# =========================

_synced = False


@bot.event
async def on_ready():
    global _synced

    print(f"ログイン成功: {bot.user}")

    if not _synced:
        try:
            synced = await bot.tree.sync()
            _synced = True

            print("同期完了！")
            print("登録コマンド：")

            for command in synced:
                print(f"/{command.name}")

        except Exception as e:
            print(
                f"コマンド同期エラー: "
                f"{type(e).__name__}: {e}"
            )


# =========================
# /ping
# =========================

@bot.tree.command(
    name="ping",
    description="Botの動作確認"
)
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(
        "8DXbot は正常に動作しています！"
    )


# =========================
# /mmr
# =========================

@bot.tree.command(
    name="mmr",
    description="プレイヤーのMMRを表示"
)
async def mmr(
    interaction: discord.Interaction,
    player: str
):
    await interaction.response.defer()

    try:
        data = await get_player(player)

        if data is None:
            await interaction.followup.send(
                f"「{player}」は見つかりませんでした。"
            )
            return

        embed = discord.Embed(
            title=f"{data['name']} - MMR",
            url=(
                f"{LOUNGE_URL}/mk8dx/PlayerDetails/"
                f"{data['playerId']}"
            ),
            color=0x3498DB
        )

        embed.add_field(
            name="Rank",
            value=data.get("rank", "N/A")
        )

        embed.add_field(
            name="MMR",
            value=data.get("mmr", "N/A")
        )

        embed.add_field(
            name="Peak MMR",
            value=data.get("maxMmr", "N/A")
        )

        await interaction.followup.send(embed=embed)

    except Exception:
        logging.exception("/mmr error")

        await interaction.followup.send(
            "データ取得中にエラーが発生しました。"
        )


# =========================
# /stats
# =========================

@bot.tree.command(
    name="stats",
    description="プレイヤーの詳細Statsを表示"
)
async def stats(
    interaction: discord.Interaction,
    player: str
):
    await interaction.response.defer()

    try:
        data = await get_player(player)

        if data is None:
            await interaction.followup.send(
                f"「{player}」は見つかりませんでした。"
            )
            return

        changes = data.get("mmrChanges", [])

        events = [
            event for event in changes
            if event.get("reason") == "Table"
        ]

        deltas = [
            event.get("mmrDelta", 0)
            for event in events
        ]

        largest_gain = (
            max(deltas) if deltas else "N/A"
        )

        losses = [
            delta for delta in deltas
            if delta < 0
        ]

        largest_loss = (
            min(losses) if losses else "N/A"
        )

        win_loss = data.get(
            "winLossLastTen",
            "N/A"
        )

        gain_loss = data.get(
            "gainLossLastTen",
            "N/A"
        )

        embed = discord.Embed(
            title=(
                f"{data['name']} - "
                f"Season {CURRENT_SEASON} Stats"
            ),
            url=(
                f"{LOUNGE_URL}/mk8dx/PlayerDetails/"
                f"{data['playerId']}"
            ),
            color=0x3498DB
        )

        embed.add_field(
            name="Rank",
            value=data.get("rank", "N/A")
        )

        embed.add_field(
            name="MMR",
            value=data.get("mmr", "N/A")
        )

        embed.add_field(
            name="Peak MMR",
            value=data.get("maxMmr", "N/A")
        )

        embed.add_field(
            name="Win Rate",
            value=f"{data.get('winRate', 0) * 100:.1f}%"
        )

        embed.add_field(
            name="W-L",
            value=win_loss
        )

        embed.add_field(
            name="+/-",
            value=gain_loss
        )

        embed.add_field(
            name="Avg. Score",
            value=data.get("averageScore", "N/A")
        )

        embed.add_field(
            name="Partner Avg.",
            value=data.get("partnerAverage", "N/A")
        )

        embed.add_field(
            name="Largest Gain",
            value=largest_gain
        )

        embed.add_field(
            name="Largest Loss",
            value=largest_loss
        )

        # MMR推移グラフ
        graph = create_mmr_graph(data)

        if graph:
            file = discord.File(
                graph,
                filename="mmr_history.png"
            )

            embed.set_image(
                url="attachment://mmr_history.png"
            )

            await interaction.followup.send(
                embed=embed,
                file=file
            )

        else:
            await interaction.followup.send(
                embed=embed
            )

    except Exception:
        logging.exception("/stats error")

        await interaction.followup.send(
            "Stats取得中にエラーが発生しました。"
        )


# =========================
# Bot起動
# =========================

token = os.getenv("DISCORD_TOKEN")

if not token:
    raise RuntimeError(
        "DISCORD_TOKEN が設定されていません"
    )

bot.run(token)
