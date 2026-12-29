# Herdr Local Usage

A macOS sidebar mod for [Herdr](https://herdr.dev/) with Japanese labels. Check remaining Codex and Claude Code allowances without leaving the terminal.

## 表示内容

- **5h / 7d** は各 CLI のアカウントで使える残りの割合です。右端は次回のリセット日時（Mac の現地時刻）です。
- **Fable 7d** は Claude Code が Fable 専用の週間枠を返したときだけ表示します。[プランによる違い](https://support.claude.com/en/articles/11647753-how-do-usage-and-length-limits-work)
- 「—」は情報が取れない状態です。残り 0% は 0% と表示します。
- 表示中は **3分ごと** に更新します。見出しをクリックすると手動更新できます。「使用状況 ↗」は [Codex](https://chatgpt.com/codex/settings/usage) または [Claude](https://claude.ai/settings/usage) の公式ページを開きます。

## 導入方法

macOS で Herdr を起動し、使用する CLI にログインしてください。補助プログラムは /usr/bin/python3（Python 3.9 以降）と ~/.local/bin/codex、~/.local/bin/claude を使用します。CLI の場所が異なる場合は limits.py の exe を調整してください。

1. このリポジトリを取得し、Mod をコピーします。既に同名の Mod がある場合はコピーを中止します。

```sh
git clone https://github.com/yiiino/herdr-local-usage.git
cd herdr-local-usage
dest="$HOME/.config/herdr-app/mods/local-usage"
mkdir "$dest" && cp mods/local-usage/main.js mods/local-usage/mod.json mods/local-usage/limits.py "$dest/" && herdr-app check "$dest"
```

2. 標準レイアウトを使っている場合は、Herdr のコマンドパレットで「Duplicate layout」を実行します。個人用レイアウトを使っている場合はそのまま次に進みます。
3. ~/.config/herdr-app/layouts/ 内の個人用 JSON をバックアップし、sidebar の children 配列で sidebar-footer の直前に次のブロックを追加します。後続の要素との間にはカンマを入れてください。

```json
{
  "id": "local-usage",
  "type": "block",
  "size": { "px": 178 },
  "content": { "mod": "local-usage" }
}
```

反映されない場合は `herdr-app status` と layout.error を確認します。削除する場合は、先にレイアウトからこのブロックを外し、次に Mod のフォルダを削除します。

## データの扱い

Python 標準ライブラリを使い、Codex の account/rateLimits/read と Claude Code の get_usage を呼び出します。認証とサービスへの通信は各 CLI に任せます。Mod 自身は認証ファイル、キーチェーン、会話履歴を直接読み取らず、利用履歴も保存しません。リンクをクリックしたときだけ /usr/bin/open を実行します。CLI のバージョンや契約によっては枠情報が取得できません。

## テスト

```sh
python3 -B -m unittest discover -s tests
```

テストは架空の応答を使うため、ログインや通信は不要です。
