"""
[機能] F17 使い方の案内 (/help)

Bot を知らない人が /help を実行すると、Bot でできることと認証のしかたがわかり、
メニューかオプションでコマンドを選ぶと、そのコマンドの使い方 (手順・オプション・入力例) がわかることを確認します。
"""

from .conftest import ADMIN_ID

COMMAND = "help"
MEMBER_ID = "111"

GENERAL_COMMANDS = ["auth", "help", "health_check"]
ADMIN_COMMANDS = ["register", "import_students", "list_students", "edit_student", "delete_student", "update_grades", "export_students"]


def embed_text(embed) -> str:
    """埋め込み表示の文字をすべてつなげる (タイトル・本文・各欄・フッター)"""
    parts = [embed.title or "", embed.description or ""]
    parts += [f"{field.name}\n{field.value}" for field in embed.fields]
    parts.append(embed.footer.text or "")
    return "\n".join(parts)


def menu_commands(view) -> list[str]:
    """メニューで選べるコマンドの一覧"""
    menu = next(item for item in view.children if hasattr(item, "options"))
    return [option.value for option in menu.options]


async def test_誰が実行しても_Botでできることと認証のしかたがわかる(driver):
    driver.discord.add_member(MEMBER_ID)

    response = await driver.run_command_for_response(MEMBER_ID, COMMAND)

    text = embed_text(response.embed)
    assert "認証" in response.embed.description
    # 認証の手順: DM で質問 → 4 項目に答える → メールの認証コード
    for keyword in ["DM", "氏名", "学籍番号", "学年", "@shizuoka.ac.jp", "認証コード", "/auth"]:
        assert keyword in text, keyword


async def test_一般のメンバーには_誰でも使えるコマンドだけを一覧にする(driver):
    driver.discord.add_member(MEMBER_ID)

    response = await driver.run_command_for_response(MEMBER_ID, COMMAND)

    text = embed_text(response.embed)
    for name in GENERAL_COMMANDS:
        assert f"/{name}" in text
    for name in ADMIN_COMMANDS:
        assert f"/{name}" not in text
    assert menu_commands(response.view) == GENERAL_COMMANDS


async def test_管理者には_管理者用のコマンドと仕事の流れも一覧にする(driver):
    response = await driver.run_command_for_response(ADMIN_ID, COMMAND)

    text = embed_text(response.embed)
    for name in GENERAL_COMMANDS + ADMIN_COMMANDS:
        assert f"/{name}" in text
    assert "authbot-logs" in text  # 変更履歴の残る場所も案内する
    assert menu_commands(response.view) == GENERAL_COMMANDS + ADMIN_COMMANDS


async def test_コマンドを指定すると_手順_オプション_入力例がわかる(driver):
    response = await driver.run_command_for_response(ADMIN_ID, COMMAND, command="register")

    embed = response.embed
    assert "/register" in embed.title
    fields = {field.name: field.value for field in embed.fields}
    assert "使い方" in fields
    # オプションは実際のコマンドの定義から作る (必須かどうかも)
    options = fields["オプション"]
    for name in ["name", "student_number", "grade", "email"]:
        assert f"`{name}`" in options
    assert "必須" in options
    assert "/register name:" in fields["入力例"]


async def test_省略できるオプションと選択肢もわかる(driver):
    response = await driver.run_command_for_response(ADMIN_ID, COMMAND, command="list_students")

    options = next(field.value for field in response.embed.fields if field.name == "オプション")
    assert "省略可" in options
    assert "認証済み / 未認証" in options


async def test_オプションの無いコマンドは_オプションが無いとわかる(driver):
    driver.discord.add_member(MEMBER_ID)

    response = await driver.run_command_for_response(MEMBER_ID, COMMAND, command="health_check")

    options = next(field.value for field in response.embed.fields if field.name == "オプション")
    assert options == "なし"


async def test_一般のメンバーが管理者用のコマンドを指定すると_管理者用だとわかる(driver):
    driver.discord.add_member(MEMBER_ID)

    response = await driver.run_command_for_response(MEMBER_ID, COMMAND, command="delete_student")

    assert "/delete_student" in response.embed.title
    assert "管理者" in response.embed.description


async def test_メニューでコマンドを選ぶと使い方に切り替わり_一覧に戻れる(driver):
    driver.discord.add_member(MEMBER_ID)
    response = await driver.run_command_for_response(MEMBER_ID, COMMAND)

    selected = driver.component_interaction(MEMBER_ID)
    await response.view.show_topic(selected, "auth")
    detail = selected.sent[-1]
    assert "/auth" in detail.embed.title
    assert "やり直し" in embed_text(detail.embed)

    back = driver.component_interaction(MEMBER_ID)
    await detail.view.show_overview(back)
    assert back.sent[-1].embed.title == response.embed.title


async def test_使い方を表示しているときだけ_一覧に戻るボタンを出す(driver):
    overview = await driver.run_command_for_response(ADMIN_ID, COMMAND)
    detail = await driver.run_command_for_response(ADMIN_ID, COMMAND, command="register")

    def has_back_button(view) -> bool:
        return any(getattr(item, "label", None) == "◀ 一覧に戻る" for item in view.children)

    assert not has_back_button(overview.view)
    assert has_back_button(detail.view)


async def test_すべての表示が_Discordの埋め込み表示の上限に収まる(driver):
    responses = [await driver.run_command_for_response(ADMIN_ID, COMMAND)]
    for name in GENERAL_COMMANDS + ADMIN_COMMANDS:
        responses.append(await driver.run_command_for_response(ADMIN_ID, COMMAND, command=name))

    for response in responses:
        embed = response.embed
        assert len(embed) <= 6000, embed.title
        assert len(embed.title) <= 256
        assert len(embed.description or "") <= 4096, embed.title
        assert len(embed.fields) <= 25
        for field in embed.fields:
            assert len(field.name) <= 256 and len(field.value) <= 1024, (embed.title, field.name)
        assert len(embed.footer.text or "") <= 2048
