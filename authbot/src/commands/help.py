"""
/help コマンド: Bot でできることと、各コマンドの使い方を表示する

Bot を知らない人が最初に実行するコマンドです。
引数なしで実行すると Bot の説明とコマンドの一覧を、`command` を指定するとそのコマンドの使い方を表示します。
表示の中身は `help_view` (画面) と `help_topics` (コマンドごとの使い方) にあります。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import app_commands

from .help_topics import HELP_TOPICS
from .help_view import CommandOption, HelpContext, HelpView

if TYPE_CHECKING:
    from bot import AuthBot


def setup_help_command(bot: AuthBot) -> None:
    """
    /help コマンドを Bot に登録する

    Args:
        bot (AuthBot): Bot 本体
    """

    @bot.tree.command(name="help", description="この Bot でできることと、各コマンドの使い方を表示します", guild=bot.guild_object)
    @app_commands.describe(command="使い方を見たいコマンド (省略すると、Bot の説明とコマンドの一覧を表示します)")
    @app_commands.choices(command=[app_commands.Choice(name=f"/{topic.command}", value=topic.command) for topic in HELP_TOPICS])
    async def help_command(interaction: discord.Interaction, command: str | None = None) -> None:
        # [F17] 管理者かどうかの確認に Discord への問い合わせが要るため、先に「考え中」の表示にしておく
        await interaction.response.defer(ephemeral=True, thinking=True)
        is_admin = await bot.controllers.role.is_admin(str(interaction.user.id))
        view = HelpView(_build_context(bot), is_admin, interaction.user.id, command)
        await interaction.followup.send(embed=view.render(), view=view, ephemeral=True)


def _build_context(bot: AuthBot) -> HelpContext:
    """Bot の設定と、登録されているコマンドの定義から、使い方の表示に使う情報を作る"""
    options = {
        command.name: tuple(
            CommandOption(
                name=parameter.display_name,
                description=parameter.description,
                required=parameter.required,
                choices=tuple(choice.name for choice in parameter.choices),
            )
            for parameter in command.parameters
        )
        for command in bot.tree.get_commands(guild=bot.guild_object)
        if isinstance(command, app_commands.Command)
    }
    return HelpContext(bot.config.allowed_email_domain, bot.config.log_channel_name, options)
