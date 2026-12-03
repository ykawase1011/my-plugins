# my-plugins

ykawase1011 が AI エージェントと仕事を進めるためのスキル集です。9 本のスキルは個別に導入できます。my-session の手順を自動でモデルに渡したい場合は、任意でプラグインを追加できます。

## スキルを選ぶ

| スキル | 使う場面 |
| --- | --- |
| [my-session](skills/my-session/SKILL.md) | 着手時に必要な知見を確認し、完了報告の前に記録やスキルの更新を判断する |
| [my-kaizen](skills/my-kaizen/SKILL.md) | 会話で確定した学びをその場で反映する、または指定された終了済みセッションを振り返り、残っている改善を実行する |
| [my-soul](skills/my-soul/SKILL.md) | 仕事の目的、優先順位、担当を決める |
| [my-development](skills/my-development/SKILL.md) | 開発中の変更を守り、テストして成果を渡す |
| [my-init](skills/my-init/SKILL.md) | 対象の作業ツリーに Git の事前許可を設定する |
| [my-settings](skills/my-settings/SKILL.md) | Git の操作前に、対象リポジトリの事前許可を読む |
| [my-writing](skills/my-writing/SKILL.md) | 読み物、共有文書、連絡文を読者と目的に合わせて書く |
| [my-orca](skills/my-orca/SKILL.md) | Orca で待機、引き継ぎ、本人の CLI 入力、片付けを行う |
| [my-obsidian-knowledge](skills/my-obsidian-knowledge/SKILL.md) | Obsidian に知見と根拠を残し、あとから参照する |

## 個別に導入する

Node.js 22.20.0 以上で、使いたいスキルの行を実行します。Vercel の skills CLI 1.10.0 がユーザー環境に導入します。

```sh
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-session -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-kaizen -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-soul -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-development -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-init -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-settings -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-writing -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-orca -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-obsidian-knowledge -g -y
```

実行元のエージェントを識別できる場合は、そのエージェントと共通の `~/.agents/skills` が対象です。実行元が分からない場合は、設定ディレクトリなどから導入先を検出し、検出がゼロなら CLI が扱う全エージェントを対象にします。

Codex、Claude Code、OpenCode 2 の3つに導入する場合は、`-a` で明示できます。OpenCode 2 の起動名が `opencode2` でも、skills CLI の指定名は `opencode` です。

```sh
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-writing -g -a codex claude-code opencode -y
```

この例では Codex と OpenCode 2 が `~/.agents/skills` を読み、Claude Code は `~/.claude/skills` から同じファイルを参照します。導入済みの一覧は `npx --yes skills@1.10.0 list -g` で確認できます。

新しいセッションで、たとえば Codex なら `$my-soul`、Claude Code なら `/my-soul` を指定します。OpenCode 2 ではスキル名を伝えます。Orca CLI や Vault を使う場合は、対象の環境と権限を確認します。

毎回使う場合は、利用するエージェントのユーザー共通指示に「着手時と完了報告の前に、利用できる場合は `my-session` を使う」と記載します。

## プラグインを使う

`npx skills add --skill …` で導入するのはスキルのファイルだけです。自動で手順を渡す機能はプラグインを導入した環境で有効になります。プラグインは、リポジトリの [my-session の正本](skills/my-session/SKILL.md) から手順を読み込みます。共通指示ですでに同じ手順を指定している環境では、案内を重ねたくないときに共通指示かプラグインのどちらかを選べます。

### Claude Code と Codex

Node.js が起動時の `PATH` にあることを確認し、利用するエージェントの行を実行します。

```sh
npx --yes plugins@1.3.9 discover ykawase1011/my-plugins
npx --yes plugins@1.3.9 add ykawase1011/my-plugins --target claude-code
npx --yes plugins@1.3.9 add ykawase1011/my-plugins --target codex
```

Claude Code では、代わりに `/plugin install my-session --marketplace ykawase1011/my-plugins` で導入できます。導入・更新後は新しいセッションを開始します。

Codex では、対話セッションの `/hooks` を開き、`my-session@my-plugins` の `SessionStart` からコマンドと出所を確認し、利用する本人が信頼を承認します。承認後に新しいセッションを開始します。定義が変わった場合は再度確認します。プラグインが有効で、対象の hook が信頼済みの場合に自動で手順が渡ります。 [Codex の Hooks リファレンス](https://developers.openai.com/codex/hooks)

両者とも `SessionStart` で着手時と完了報告前の手順を一緒に渡します。完了報告のタイミングの判断と手順の実行はモデルが担当します。

更新は導入時と同じ `npx plugins add` を実行します。Claude Code のネイティブ導入では `claude plugin marketplace update my-plugins`、`claude plugin update my-session@my-plugins` の順に実行します。解除には `claude plugin uninstall my-session@my-plugins` または `codex plugin remove my-session@my-plugins` を使います。登録したカタログも解除する場合は、対応する CLI の `plugin marketplace remove my-plugins` を実行します。

### OpenCode 2

OpenCode 2 ではネイティブのローカルプラグイン設定を使います。手動でも呼べるように、上記の個別導入手順で `my-session` も入れます。

```sh
git clone https://github.com/ykawase1011/my-plugins.git
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-session -g -a opencode -y
```

ユーザーの `~/.config/opencode/opencode.json(c)`（または対象プロジェクトの `opencode.json(c)`）の `plugins` に、クローンの `opencode2` ディレクトリの絶対パスを追記します。既存の設定には配列の要素だけを追加します。 [OpenCode 2 のプラグイン設定](https://opencode.ai/v2/docs/build/plugins/)

```json
{
  "plugins": ["/absolute/path/to/my-plugins/opencode2"]
}
```

新しいセッションを起動します。常駐サーバーを利用していて設定が反映されない場合は、`opencode2 reload` で読み込み直すか、`opencode2 --standalone` で確認します。`context` hook がモデル呼び出し前に両方の手順をシステムメッセージへ加えます。同じメッセージがすでに含まれている場合は追加しません。

更新はクローン先で `git pull --ff-only` を実行し、プラグインを読み込み直します。解除は `plugins` から追加したパスを取り除き、設定を読み込み直します。

プラグインはモデルに手順を渡し、完了・質問・中断の判定はモデルに委ねます。hook は案件記録や Git の書き込み、Vault の探索、プロンプトの記録を行いません。

## リポジトリごとに Git の事前許可を設定する

`my-init` と `my-settings` を導入し、Python 3.9 以上が使える macOS または Linux で、設定したいリポジトリを開いて `my-init` を指定します。質問の直前か質問カード内に対象のパスが表示されます。コミット、push、デフォルトブランチへの直接 push のうち、未設定の操作ごとに「はい」「いいえ」の順で選択肢が表示されます。「いいえ」を選んだ操作は都度確認します。直接 push の確認を省くには、保存後の push と直接 push の設定が両方 `true` である必要があります。

すべての回答を明示的に送信すると、Git ルートの `.my-skills/settings.json` に保存されます。設定はその作業ツリーだけに適用されます。無回答、部分回答、取消の場合は書き込みません。初回は全項目を選び、再実行時は存在しない項目だけを追加します。既存の値は `null` も含めて保持します。追加できる項目がなければ、質問も書き込みも行いません。`.my-skills/` は Git の除外設定に含め、設定ファイルはローカルに置きます。

## 個別に更新する

更新したいスキルの行を実行し、新しいセッションで確認します。

旧リポジトリ名 `ykawase1011/my-skills` から導入済みの場合は、初回だけ「[個別に導入する](#個別に導入する)」の該当行を再実行し、導入元を `ykawase1011/my-plugins` に切り替えてください。

```sh
npx --yes skills@1.10.0 update my-session -g
npx --yes skills@1.10.0 update my-kaizen -g
npx --yes skills@1.10.0 update my-soul -g
npx --yes skills@1.10.0 update my-development -g
npx --yes skills@1.10.0 update my-init -g
npx --yes skills@1.10.0 update my-settings -g
npx --yes skills@1.10.0 update my-writing -g
npx --yes skills@1.10.0 update my-orca -g
npx --yes skills@1.10.0 update my-obsidian-knowledge -g
```

## 公開版と手元の導入内容をそろえる

スキルを変更したら、GitHub の `main` で公開内容を確認します。作業端末で、新規スキルには「[個別に導入する](#個別に導入する)」、導入済みスキルには「[個別に更新する](#個別に更新する)」の該当行を使います。公開したコミットに含まれるファイルとグローバルに導入されたファイルを比較し、一致を確認します。
