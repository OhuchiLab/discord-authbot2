"""
/help で表示する、コマンドごとの使い方

コマンドを追加・変更したら、ここの使い方も合わせて書き換えてください
(すべてのコマンドに使い方があることは `tests/api/test_commands_api.py` で検査しています)。
オプションの一覧はコマンドの定義 (`app_commands.describe` の説明) から自動で作るので、ここには書きません。

文中の `{domain}` は大学のメールアドレスのドメイン (例: shizuoka.ac.jp) に置き換えて表示します。
"""

from dataclasses import dataclass

from controllers.auth_flow_controller import CODE_EXPIRE_MINUTES
from controllers.import_controller import MAX_ROWS

from .import_students import MAX_FILE_SIZE


@dataclass(frozen=True)
class HelpTopic:
    """
    1 コマンド分の使い方

    Attributes:
        command (str): コマンド名 (先頭の / は付けない)
        title (str): 何ができるか (一言で。一覧とメニューに表示する)
        admin_only (bool): 管理者だけが使えるか
        summary (str): どんなときに使うか・何が起きるか
        steps (tuple[str, ...]): 使い方の手順 (番号は表示時に付ける)
        examples (tuple[str, ...]): 入力例
        notes (tuple[str, ...]): 注意・困ったとき
    """

    command: str
    title: str
    admin_only: bool
    summary: str
    steps: tuple[str, ...]
    examples: tuple[str, ...]
    notes: tuple[str, ...] = ()


HELP_TOPICS: tuple[HelpTopic, ...] = (
    # ------------------------------------------------------------------
    # 誰でも使えるコマンド
    # ------------------------------------------------------------------
    HelpTopic(
        command="auth",
        title="メンバー認証を始める (やり直す)",
        admin_only=False,
        summary=(
            "研究室のメンバーであることを、大学のメールアドレスで確認 (認証) します。\n"
            "参加したときの DM を見逃したときや、途中でやめてしまったときに使います。"
        ),
        steps=(
            "サーバーのチャンネルで `/auth` を実行します。",
            "Bot から DM で質問が届くので、氏名 → 学籍番号 → 学年 → 大学のメールアドレス (@{domain}) の順に答えます。",
            f"大学のメールに届いた 6 桁の認証コードを、DM で Bot に送ります (有効期限 {CODE_EXPIRE_MINUTES} 分)。",
            "ニックネームが氏名に変わり、学年のロールが付いたら完了です。",
        ),
        examples=("/auth",),
        notes=(
            "DM で「やり直し」と送ると、いつでも最初からやり直せます。",
            "DM が届かないときは、サーバーのプライバシー設定で「ダイレクトメッセージ」を許可してから、もう一度実行してください。",
            "「登録されているメンバー情報と一致しませんでした」と言われたら、管理者に登録内容を確認してもらってください。",
            "認証済みの人が実行すると、ロールとニックネームを付け直します (ロールが外れてしまったときに使えます)。",
        ),
    ),
    HelpTopic(
        command="help",
        title="この使い方を表示する",
        admin_only=False,
        summary="Bot でできることと、各コマンドの使い方を表示します。表示はあなたにだけ見えます。",
        steps=(
            "`/help` を実行すると、Bot の説明と使えるコマンドの一覧が表示されます。",
            "下のメニューでコマンドを選ぶと、そのコマンドの使い方・オプション・入力例が表示されます。",
            "`command` オプションでコマンドを指定すると、使い方を直接表示します。",
        ),
        examples=("/help", "/help command:/auth"),
    ),
    HelpTopic(
        command="health_check",
        title="Bot が動いているか確認する",
        admin_only=False,
        summary="Bot が動いていれば「I'm alive!」と返します。",
        steps=("`/health_check` を実行します。",),
        examples=("/health_check",),
        notes=("返事が無い・「アプリケーションが応答しませんでした」と表示されるときは、Bot が止まっています。管理者に連絡してください。",),
    ),
    # ------------------------------------------------------------------
    # 管理者用のコマンド (管理者の仕事の流れの順)
    # ------------------------------------------------------------------
    HelpTopic(
        command="register",
        title="メンバーを 1 人登録する",
        admin_only=True,
        summary=(
            "新しいメンバーの学生情報を登録します。認証できるのは、登録された人だけです。\n"
            "登録すると、本人がサーバーに参加したとき (または `/auth` を実行したとき) に認証できるようになります。"
        ),
        steps=(
            "氏名・学籍番号・学年・大学のメールアドレスを指定して実行します。",
            "「〇〇 さんを登録しました。」と表示されたら完了です。本人にサーバーへの参加 (参加済みなら `/auth`) を案内してください。",
        ),
        examples=("/register name:山田 太郎 student_number:AB123456 grade:M1 email:yamada.taro.21@{domain}",),
        notes=(
            "氏名は、本人が認証のときに入力する氏名と照合します (全角・半角、大文字・小文字、空白の有無は区別しません)。",
            "登録済みの学籍番号・メールアドレスは、もう一度登録できません。",
            "何人もまとめて登録するときは `/import_students` が便利です。",
            "間違えて登録したときは `/edit_student` で直すか、`/delete_student` で削除します。",
        ),
    ),
    HelpTopic(
        command="import_students",
        title="CSV からまとめて登録する",
        admin_only=True,
        summary="CSV ファイルに書いた学生を、まとめて登録します。新年度に新しいメンバーが何人も来るときに使います。",
        steps=(
            "1 行目を見出し「氏名, 学籍番号, 学年, メールアドレス」にして、2 行目から 1 人 1 行で入力します "
            "(ひな形: リポジトリの `docs/templates/import_students.csv`)。",
            "その CSV ファイルを `file` に添付して実行します。",
            "問題のある行があると、その一覧が表示され、何も登録されません。CSV を直してもう一度実行してください。",
            "問題が無ければ登録する人の一覧が表示されるので、確認して [登録する] を押します。",
        ),
        examples=("/import_students file:(CSV ファイルを添付)",),
        notes=(
            "Excel で「CSV」形式で保存したファイルも読み込めます。`/export_students` で書き出した CSV と同じ形です。",
            f"1 回に {MAX_ROWS} 人、ファイルの大きさは {MAX_FILE_SIZE // (1024 * 1024)}MB までです。",
            "[キャンセル] を押すか、14 分間操作しないと、何も登録しません。",
        ),
    ),
    HelpTopic(
        command="list_students",
        title="登録されている人の一覧を見る",
        admin_only=True,
        summary="登録されている学生情報 (氏名・学籍番号・学年・メールアドレス・認証の状態) を、学年順に一覧で表示します。",
        steps=(
            "`/list_students` を実行すると、登録されている全員が表示されます。",
            "`grade` で学年、`status` で認証済み / 未認証 を指定すると、その人だけに絞り込めます。",
            "人数が多いときは [◀ 前へ] [次へ ▶] でページを切り替えます。",
        ),
        examples=("/list_students", "/list_students status:未認証", "/list_students grade:B4"),
        notes=("まだ認証していない人を探すときは `status:未認証` が便利です。",),
    ),
    HelpTopic(
        command="edit_student",
        title="登録内容を変更する",
        admin_only=True,
        summary="1 人分の学生情報 (氏名・学籍番号・学年・メールアドレス) を変更します。Discord アカウントとの紐付けも外せます。",
        steps=(
            "対象の人を `student_number` (学籍番号) か `member` (Discord のメンバー) の、どちらか一方で選びます。",
            "変更したい項目 (`new_name` など) だけを指定して実行します。",
            "変更前と変更後が表示されるので、確認して [確定する] を押します。",
        ),
        examples=(
            "/edit_student student_number:AB123456 new_grade:M2",
            "/edit_student member:@山田 太郎 new_name:山田 太朗",
            "/edit_student member:@山田 太郎 unlink_discord:True",
        ),
        notes=(
            "認証済みの人の氏名・学年を変えると、ニックネームと学年ロールも変わります。",
            "`unlink_discord:True` にすると、その人は未認証に戻り、もう一度認証できます (Discord アカウントを作り直した人など)。",
            "[キャンセル] を押すか、14 分間操作しないと、何も変更しません。",
        ),
    ),
    HelpTopic(
        command="delete_student",
        title="登録を削除する",
        admin_only=True,
        summary="1 人分の学生情報を削除します。認証済みの人は、Discord 上で未認証の状態に戻ります。",
        steps=(
            "対象の人を `student_number` (学籍番号) か `member` (Discord のメンバー) の、どちらか一方で選んで実行します。",
            "削除する学生情報が表示されるので、確認して [削除する] を押します。",
        ),
        examples=("/delete_student student_number:AB123456", "/delete_student member:@山田 太郎"),
        notes=(
            "削除は取り消せません。登録内容を直したいだけなら `/edit_student` を使ってください。",
            "削除した学籍番号・メールアドレスは、もう一度 `/register` で登録できます。",
            "[キャンセル] を押すか、14 分間操作しないと、何も削除しません。",
        ),
    ),
    HelpTopic(
        command="update_grades",
        title="年度替わりに学年を進める",
        admin_only=True,
        summary=(
            "年度の切り替えに合わせて、現役メンバー全員の学年を 1 つ進め、学年ロールを付け替えます "
            "(B4 → M1、M1 → M2、M2 → OB/OG など)。"
        ),
        steps=(
            "年度が替わる前 (3 月ごろ) に `/update_grades` を実行すると、次の年度の更新候補が一覧で表示されます。",
            "留年・進学などで候補と違う人は、メニューでその人を選び、更新先を選び直します。",
            "確認して [確定する] を押すと、学生情報と学年ロールが更新されます。",
        ),
        examples=("/update_grades", "/update_grades fiscal_year:2027"),
        notes=(
            "`fiscal_year` を省略すると、今日の次の年度になります。4 月に入ってから実行するときは、新しい年度を指定してください。",
            "同じ年度に 2 回は実行できません。",
            "M2・D3 の人は OB/OG になります。教員と OB/OG の人は対象外です。",
            "[キャンセル] を押すか、14 分間操作しないと、何も変更しません。",
        ),
    ),
    HelpTopic(
        command="export_students",
        title="学生情報をファイルに書き出す",
        admin_only=True,
        summary="登録されている学生情報をファイルにして、実行した人にだけ渡します。",
        steps=(
            "`/export_students` を実行すると、CSV ファイルが届きます (Excel で開けます)。",
            "`format:msgpack` を指定すると、Bot の学生情報ファイルと同じ形式で書き出します (バックアップ・復元用)。",
        ),
        examples=("/export_students", "/export_students format:msgpack"),
        notes=(
            "個人情報を含むため、ファイルの取り扱いに注意してください。誰が書き出したかは変更履歴に残ります。",
            "書き出した CSV は、そのまま `/import_students` で読み込めます。",
        ),
    ),
)
"""すべてのコマンドの使い方 (一覧とメニューにはこの順に表示する)"""


def find_topic(command: str) -> HelpTopic | None:
    """
    コマンドの使い方を探す

    Args:
        command (str): コマンド名 (先頭の / は付けない)

    Returns:
        HelpTopic | None: 使い方。見つからなければ None
    """
    return next((topic for topic in HELP_TOPICS if topic.command == command), None)
