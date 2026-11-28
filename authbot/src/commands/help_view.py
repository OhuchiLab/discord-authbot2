"""
/help の表示 (Bot の説明・コマンドの一覧と、コマンドごとの使い方)

画面の構成:

    [埋め込み]       使い方の一覧                        コマンドの使い方
                     Bot でできること                    /register — メンバーを 1 人登録する
                     はじめての人へ (認証のしかた)        使い方 / オプション / 入力例 / 注意
                     誰でも使えるコマンド
                     管理者用のコマンド (管理者のみ)
    [セレクトメニュー] 使い方を見るコマンドを選ぶ
    [ボタン]                                             ◀ 一覧に戻る

管理者用のコマンドは、管理者が実行したときだけ一覧とメニューに表示します。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import discord

from controllers.auth_flow_controller import CODE_EXPIRE_MINUTES

from .help_topics import HELP_TOPICS, HelpTopic, find_topic

TIMEOUT_SECONDS = 14 * 60
"""この秒数が経つと、メニューとボタンは使えなくなる (Discord の応答の有効期限 15 分より短くする)"""

OVERVIEW_TITLE = "📖 認証 Bot の使い方"


@dataclass(frozen=True)
class CommandOption:
    """
    コマンドのオプション 1 つ分 (コマンドの定義から作る)

    Attributes:
        name (str): オプション名
        description (str): 説明
        required (bool): 必須か
        choices (tuple[str, ...]): 選択肢の表示名 (選択式でなければ空)
    """

    name: str
    description: str
    required: bool
    choices: tuple[str, ...] = ()


@dataclass(frozen=True)
class HelpContext:
    """
    使い方の表示に使う、Bot の設定とコマンドの定義

    Attributes:
        email_domain (str): 大学のメールアドレスのドメイン (例: shizuoka.ac.jp)
        log_channel_name (str | None): 変更履歴を投稿するチャンネル名。None なら投稿しない
        options (Mapping[str, tuple[CommandOption, ...]]): コマンド名 → オプションの一覧
    """

    email_domain: str
    log_channel_name: str | None
    options: Mapping[str, tuple[CommandOption, ...]]

    def fill(self, text: str) -> str:
        """文中の {domain} をメールアドレスのドメインに置き換える"""
        return text.replace("{domain}", self.email_domain)


def render_overview(context: HelpContext, is_admin: bool) -> discord.Embed:
    """
    Bot の説明とコマンドの一覧を作る

    Args:
        context (HelpContext): 設定とコマンドの定義
        is_admin (bool): 実行した人が管理者か (管理者用のコマンドも表示する)

    Returns:
        discord.Embed: 一覧の埋め込み表示
    """
    embed = discord.Embed(
        title=OVERVIEW_TITLE,
        description=(
            "このサーバーは研究室のメンバー専用です。\n"
            "この Bot は、参加した人が研究室のメンバーかどうかを**大学のメールアドレスで確認 (認証)** し、"
            "認証できた人にメンバー用のロールと学年のロールを付けます。"
        ),
        color=discord.Color.blurple(),
    )
    embed.add_field(
        name="🔰 はじめての人へ — 認証のしかた",
        value="\n".join(
            [
                "1. サーバーに参加すると、Bot から **DM** で質問が届きます",
                f"2. **氏名 → 学籍番号 → 学年 → 大学のメールアドレス** (@{context.email_domain}) の順に答えます",
                f"3. 大学のメールに届いた **6 桁の認証コード** を DM で送ります ({CODE_EXPIRE_MINUTES} 分以内)",
                "4. ニックネームが氏名に変わり、ロールが付いたら完了です",
                "",
                "DM が届かない・途中でやめてしまったときは `/auth` を実行してください。DM で「やり直し」と送ると最初からやり直せます。",
                "認証できるのは、管理者が事前に登録した人だけです。",
            ]
        ),
        inline=False,
    )
    embed.add_field(name="💬 誰でも使えるコマンド", value=_command_list(admin_only=False), inline=False)
    if is_admin:
        embed.add_field(name="🛠️ 管理者用のコマンド", value=_command_list(admin_only=True), inline=False)
        embed.add_field(name="🗂️ 管理者の仕事の流れ", value=_admin_workflow(context), inline=False)
    embed.set_footer(text="下のメニューでコマンドを選ぶと、使い方と入力例を表示します (/help command: でも表示できます)")
    return embed


def render_topic(context: HelpContext, topic: HelpTopic) -> discord.Embed:
    """
    1 コマンドの使い方を作る

    Args:
        context (HelpContext): 設定とコマンドの定義
        topic (HelpTopic): 表示するコマンドの使い方

    Returns:
        discord.Embed: 使い方の埋め込み表示
    """
    description = context.fill(topic.summary)
    if topic.admin_only:
        description = f"🛠️ **管理者だけが使えるコマンドです。**\n{description}"
    embed = discord.Embed(
        title=f"/{topic.command} — {topic.title}",
        description=description,
        color=discord.Color.blurple(),
    )
    embed.add_field(
        name="使い方",
        value="\n".join(f"{i}. {context.fill(step)}" for i, step in enumerate(topic.steps, start=1)),
        inline=False,
    )
    embed.add_field(name="オプション", value=_option_list(context.options.get(topic.command, ())), inline=False)
    embed.add_field(name="入力例", value="\n".join(f"`{context.fill(example)}`" for example in topic.examples), inline=False)
    if topic.notes:
        embed.add_field(name="注意・困ったとき", value="\n".join(f"・{context.fill(note)}" for note in topic.notes), inline=False)
    embed.set_footer(text="すべてのコマンドの一覧は [◀ 一覧に戻る] か /help で表示できます")
    return embed


def _command_list(admin_only: bool) -> str:
    """コマンドの一覧 (1 コマンド 1 行)"""
    return "\n".join(f"`/{topic.command}` — {topic.title}" for topic in HELP_TOPICS if topic.admin_only == admin_only)


def _admin_workflow(context: HelpContext) -> str:
    """管理者の仕事の流れ"""
    lines = [
        "1. 新しいメンバーを `/register` で登録する (何人もいるなら `/import_students`)",
        "2. 本人がサーバーに参加し、DM で認証する (管理者の操作は不要)",
        "3. 登録内容の確認・修正は `/list_students`・`/edit_student`・`/delete_student`",
        "4. 年度替わりに `/update_grades` で全員の学年を進める",
    ]
    if context.log_channel_name:
        lines.append(f"\n登録・変更・認証などの変更履歴は `#{context.log_channel_name}` チャンネルに残ります。")
    return "\n".join(lines)


def _option_list(options: tuple[CommandOption, ...]) -> str:
    """オプションの一覧 (1 オプション 1 行)"""
    if not options:
        return "なし"
    lines = []
    for option in options:
        line = f"`{option.name}` ({'必須' if option.required else '省略可'}) — {option.description}"
        if option.choices:
            line += f" [選択肢: {' / '.join(option.choices)}]"
        lines.append(line)
    return "\n".join(lines)


class HelpView(discord.ui.View):
    """
    /help の表示 (コマンドを選ぶメニューと、一覧に戻るボタン付き)

    テストからも操作できるよう、表示の切り替えは `show_topic()` / `show_overview()` で受け付けます。
    """

    def __init__(self, context: HelpContext, is_admin: bool, user_id: int, command: str | None = None):
        """
        コンストラクタ

        Args:
            context (HelpContext): 設定とコマンドの定義
            is_admin (bool): 実行した人が管理者か (管理者用のコマンドもメニューに表示する)
            user_id (int): /help を実行した人の Discord ユーザー ID (この人だけが操作できる)
            command (str | None): 最初に使い方を表示するコマンド。None なら一覧を表示する
        """
        super().__init__(timeout=TIMEOUT_SECONDS)
        self._context = context
        self._is_admin = is_admin
        self._user_id = user_id
        self._topic = find_topic(command) if command is not None else None
        self._rebuild_items()

    def render(self) -> discord.Embed:
        """今の表示 (一覧か、選んだコマンドの使い方) を作る"""
        if self._topic is None:
            return render_overview(self._context, self._is_admin)
        return render_topic(self._context, self._topic)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """/help を実行した人だけが操作できる"""
        return interaction.user.id == self._user_id

    async def show_topic(self, interaction: discord.Interaction, command: str) -> None:
        """コマンドの使い方を表示する"""
        self._topic = find_topic(command)
        self._rebuild_items()
        await interaction.response.edit_message(embed=self.render(), view=self)

    async def show_overview(self, interaction: discord.Interaction) -> None:
        """一覧に戻る"""
        self._topic = None
        self._rebuild_items()
        await interaction.response.edit_message(embed=self.render(), view=self)

    def _rebuild_items(self) -> None:
        """今の表示に合わせて、メニューとボタンを並べ直す"""
        self.clear_items()
        topics = [topic for topic in HELP_TOPICS if self._is_admin or not topic.admin_only]
        self.add_item(_TopicSelect(self, topics, self._topic))
        if self._topic is not None:
            self.add_item(_BackButton(self))


class _TopicSelect(discord.ui.Select):
    def __init__(self, view: HelpView, topics: list[HelpTopic], current: HelpTopic | None):
        options = [
            discord.SelectOption(
                label=f"/{topic.command}",
                value=topic.command,
                description=f"{'【管理者用】' if topic.admin_only else ''}{topic.title}"[:100],
                default=topic == current,
            )
            for topic in topics
        ]
        super().__init__(placeholder="使い方を見るコマンドを選ぶ", options=options, row=0)
        self._help_view = view

    async def callback(self, interaction: discord.Interaction) -> None:
        await self._help_view.show_topic(interaction, self.values[0])


class _BackButton(discord.ui.Button):
    def __init__(self, view: HelpView):
        super().__init__(label="◀ 一覧に戻る", style=discord.ButtonStyle.secondary, row=1)
        self._help_view = view

    async def callback(self, interaction: discord.Interaction) -> None:
        await self._help_view.show_overview(interaction)
