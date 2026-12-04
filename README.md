# my-plugins

ykawase1011 が AI エージェントと仕事を進めるためのスキル集です。

`my-writing` は、日本語の新規作成と改稿の仕上げに、別途導入した [yomiyasu](https://github.com/nanaism/yomiyasu) を使います。原文の意味・事実と、文体や最小修正などの指定を保ち、日本語以外には適用しません。[yomiyasuの導入と更新](#yomiyasuの導入と更新)も行ってください。

## プラグインを使う

### Claude Code と Codex

Node.js がエージェント起動時の `PATH` にある環境で、使うエージェントの行を実行します。

```sh
npx --yes plugins@1.3.9 add ykawase1011/my-plugins --target claude-code
npx --yes plugins@1.3.9 add ykawase1011/my-plugins --target codex
```

**Codex の初回設定**では、対話セッションの `/hooks` で `my-plugins@my-plugins` の `SessionStart` と `Stop` を開き、両方のコマンドと出所を確認して信頼を承認します。更新後に再確認を求められた場合も同じ操作を行います。 [Codex の Hooks リファレンス](https://developers.openai.com/codex/hooks)

Claude Code は導入後、Codex は信頼の承認後に新しいセッションを開始します。

[OpenCode 2 の導入手順](#opencode-2) · [11 本のスキルを個別に導入する](#個別に導入する) · [プラグインの更新と解除](#プラグインの更新と解除)

### OpenCode 2

初回は GitHub からプラグインを追加します。

```sh
opencode2 plugin add github:ykawase1011/my-plugins
```

以後は `opencode2 plugin update` で、導入済みのパッケージプラグインをまとめて更新できます。起動中のサーバーにも変更を反映するには `opencode2 reload` を使います。

このプラグインは同梱の `my-writing` も登録します。同名の個別スキルがある場合はその設定を優先するため、個別に導入済みの `my-writing` も[更新](#個別に更新する)してください。my-pluginsだけを更新するには `opencode2 plugin update github:ykawase1011/my-plugins` を使えます。

以前の手順でローカルの `opencode2` フォルダを登録した場合は、導入後に設定の `plugins` 配列からそのパスだけを外してください。スキルを個別に選びたい場合は[個別の導入手順](#個別に導入する)を参照してください。

### 手順がモデルに渡るタイミング

| エージェント | hook | いつ動くか | 何が効くか |
| --- | --- | --- | --- |
| Claude Code・Codex | `SessionStart` | セッション開始など、エージェントがこのイベントを通知したとき | `my-session` を渡す。着手時に判断軸と必要な知見を確認し、完了報告の前に記録や改善の反映を見直す。 |
| OpenCode 2 | `context` | モデルを呼ぶ直前。ツール実行後の再呼び出しも対象 | 同じ `my-session` を渡す。そのリクエストに同じ手順があれば追加を省く。 |
| Claude Code・Codex | `Stop` | 各ターンの応答を終えようとしたとき | 最終応答が回答待ちなら確認を持ち越す。通常は `my-kaizen` の確認を一度追加する。 |
| OpenCode 2 | `experimental.idle` | ユーザー入力に応じた作業が終わり、セッションが待機に入る直前 | そのセッション自身のバックグラウンド作業が終わってから、同じ条件で確認を追加する。 |

### 応答を終えるときの改善

たとえば、ユーザーが「次回からこの手順で」と決めたら、[my-kaizen](skills/my-kaizen/SKILL.md) が既存の記録やスキルを確認し、未反映の内容を許可された範囲で更新します。終了済みの別セッションを振り返るのは、ユーザーが対象を指定したときだけです。案件の知見を私用 Obsidian に残す場合は `my-obsidian-knowledge` を使います。

本人の回答や判断がないと先へ進めない場合、モデルは質問の後に HTML コメント形式の目印（`<!-- my-session: waiting-for-user -->`）を付けて応答を終えます。hook が最終応答の末尾でこの目印を読めた場合は、モデルを追加で呼ばず、回答後の通常の終了まで確認を持ち越します。その際は質問前からの合意も確認します。通常の回答、任意の問いかけ、回答待ちの目印を読めなかった場合は、従来どおり改善確認のためのモデル呼び出しが1回発生します。目印の表示はエージェントの画面により異なります。

個別にスキルだけを導入した場合、上表の hook を使うにはプラグインも導入してください。[着手・完了報告前の手順](skills/my-session/SKILL.md) · [Claude Code・Codex の hook 定義](hooks/hooks.json) · [OpenCode 2 の実装](opencode2/index.js)

### プラグインの更新と解除

- **Claude Code・Codex**で `plugins` CLI を使った場合は、[導入コマンド](#claude-code-と-codex)をもう一度実行して更新します。
- **Claude Code の CLI** だけで導入する場合は、`claude plugin marketplace add ykawase1011/my-plugins`、`claude plugin install my-plugins@my-plugins` の順に実行します。この方法で導入した場合の更新は、`claude plugin marketplace update my-plugins`、`claude plugin update my-plugins@my-plugins` の順です。
- **Claude Code・Codex**からプラグインを解除するには、`claude plugin uninstall my-plugins@my-plugins` または `codex plugin remove my-plugins@my-plugins` を使います。登録したカタログも解除する場合は、対応する CLI で `plugin marketplace remove my-plugins` を実行します。
- **OpenCode 2**で更新するには `opencode2 plugin update`、このプラグインを解除するには `opencode2 plugin remove github:ykawase1011/my-plugins` を実行します。

## スキルを選ぶ

11 本のスキルはそれぞれ単独で使えます。手順を hook で自動的に渡したい場合は、使うエージェントに[プラグインを追加できます](#プラグインを使う)。

| スキル | 使う場面 |
| --- | --- |
| [my-session](skills/my-session/SKILL.md) | 着手時に必要な知見を確認し、完了報告の前に記録やスキルの更新を判断する |
| [my-kaizen](skills/my-kaizen/SKILL.md) | 会話で確定した学びをその場で反映する、または指定された終了済みセッションを振り返り、残っている改善を実行する |
| [my-soul](skills/my-soul/SKILL.md) | 仕事の目的、優先順位、担当を決める |
| [my-development](skills/my-development/SKILL.md) | 開発中の変更を守り、テストして成果を渡す |
| [my-init](skills/my-init/SKILL.md) | 対象の作業ツリーに Git の事前許可を設定する |
| [my-settings](skills/my-settings/SKILL.md) | Git の操作前に、対象リポジトリの事前許可を読む |
| [my-writing](skills/my-writing/SKILL.md) | 読み物、共有文書、連絡文を読者と目的に合わせて書く。検討の経緯が残った成果物を最終形に書き直す。macOS では、Slack に貼ると装飾が再現される形でクリップボードに入れる |
| [my-review](skills/my-review/SKILL.md) | PR や修正を、実際に動かして壊して確かめ、🔴🟠🟡で指摘する |
| [my-score-and-improve](skills/my-score-and-improve/SKILL.md) | 成果物を採点表で点数化し、目標点まで改善を繰り返す |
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
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-review -g -y
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-score-and-improve -g -y
```

実行元のエージェントを識別できる場合は、そのエージェントと共通の `~/.agents/skills` が対象です。実行元が分からない場合は、設定ディレクトリなどから導入先を検出し、検出がゼロなら CLI が扱う全エージェントを対象にします。

Codex、Claude Code、OpenCode 2 の3つに導入する場合は、`-a` で明示できます。OpenCode 2 の起動名が `opencode2` でも、skills CLI の指定名は `opencode` です。

```sh
npx --yes skills@1.10.0 add ykawase1011/my-plugins --skill my-writing -g -a codex claude-code opencode -y
```

この例では Codex と OpenCode 2 が `~/.agents/skills` を読み、Claude Code は `~/.claude/skills` から同じファイルを参照します。導入済みの一覧は `npx --yes skills@1.10.0 list -g` で確認できます。

新しいセッションで、たとえば Codex なら `$my-soul`、Claude Code なら `/my-soul` を指定します。OpenCode 2 ではスキル名を伝えます。Orca CLI や Vault を使う場合は、対象の環境と権限を確認します。

個別に導入した `my-session` を毎回使いたい場合は、エージェントのユーザー共通指示に「着手時と完了報告の前に、利用できる場合は `my-session` を使う」と記載します。

## リポジトリごとに Git の事前許可を設定する

`my-init` と `my-settings` を導入し、Python 3.9 以上が使える macOS または Linux で、設定したいリポジトリを開いて `my-init` を指定します。質問の直前か質問カード内に対象のパスが表示されます。コミット、push、デフォルトブランチへの直接 push、通常の PR マージのうち、未設定の操作ごとに「はい」「いいえ」の順で選択肢が表示されます。未設定の操作や「いいえ」を選んだ操作は都度確認します。直接 push の確認を省くには、保存後の push と直接 push の設定が両方 `true` である必要があります。通常の PR マージの確認を省くには、マージ先リポジトリに対応する作業ツリーで PR マージの設定が `true` である必要があります。直接 push の許可とは独立しています。

すべての回答を明示的に送信すると、Git の共通ディレクトリ直下の `my-skills-git-permissions.json` に4項目を保存します。同じローカルリポジトリの既存・今後の linked worktree はその設定を共有します。別 clone では同じリモートを使っていても設定が必要です。無回答、部分回答、取消の場合は書き込みません。再実行時は共有設定の未設定項目だけを追加し、「いいえ」と答えた操作は都度確認のまま保持します。

旧 `.my-skills/settings.json` の Git 設定は、共有設定を作るまでは各作業ツリーで有効です。旧設定が3項目の場合、PR マージは都度確認します。共有を始めるときは `my-init` で4項目すべてに回答します。既存の作業ツリーに回答と異なる値や不正値がある場合は、保存を拒否します。旧ファイルはそのまま保ちます。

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
npx --yes skills@1.10.0 update my-review -g
npx --yes skills@1.10.0 update my-score-and-improve -g
```

個別に導入したスキルを解除するには、対象の名前を指定します。たとえば `npx --yes skills@1.10.0 remove my-session -g` を実行します。

## yomiyasuの導入と更新

my-writingから利用するyomiyasuは、上流から独立したスキルとして導入します。Claude Code・Codex・OpenCode 2の3つで使う場合は次を実行し、新しいセッションを開始してください。対象を絞る場合は `-a` の後に使うエージェントだけを指定します。

```sh
npx --yes skills@1.10.0 add nanaism/yomiyasu --skill yomiyasu -g -a codex claude-code opencode -y
```

my-pluginsのプラグイン導入・更新や、個別my-writingの導入・更新だけでは、このコマンドは自動実行されません。yomiyasuも更新するときは次を実行します。

```sh
npx --yes skills@1.10.0 update yomiyasu -g
```

検証した版はyomiyasu 3.4.1（[3979c750](https://github.com/nanaism/yomiyasu/tree/3979c750b5e1fe9892bd47bb354f0fb51d534ff2)）です。my-plugins内には複製せず、上記コマンドは実行時の上流版を導入します。検査にはPython 3.9以上を使い、追加のPythonパッケージは不要です。検査記録には原文等の写しが含まれ、通常は作業先の `.yomiyasu/` に保存されます。スキル未導入や検査を実行できない場合は、その制約を伝えたうえで可能な範囲で仕上げます。

### 導入後に確認すること

| 対象 | 導入先・認識 | 別途必要な操作 |
| --- | --- | --- |
| Claude Code | 個別のyomiyasuは `~/.claude/skills/yomiyasu` から共通の `~/.agents/skills/yomiyasu` を参照 | 新しいセッションを開始する |
| Codex | 個別のyomiyasuは `~/.agents/skills/yomiyasu` | my-plugins初回導入時のhook信頼承認は[上記手順](#claude-code-と-codex)で行い、新しいセッションを開始する。yomiyasu用hookの追加は不要 |
| OpenCode 2 | 個別のyomiyasuは `~/.agents/skills/yomiyasu`。CLIの対象名は `opencode` | 起動中なら `opencode2 reload` を実行し、新しいセッションを開始する |
| 共通 | `npx --yes skills@1.10.0 list -g` でyomiyasuの導入元を確認 | `python3 --version` で3.9以上が使えることを確認する。Python自体はnpxで入らないため、未導入ならOSに合う方法で用意する |

新しいセッションで「my-writingで短い日本語の案内を書いて」と依頼し、導入済みのyomiyasuが読み込まれ、Python検査が実行されることを確認します。本文だけを指定した場合、検査記録は返答に付かないため、ツール実行履歴で確認してください。

依存関係を自動導入する別の仕組みとして、Claude Code標準の [plugin dependencies](https://code.claude.com/docs/en/plugins/dependencies) と、プロジェクトの `package.json` から取得する [skills sync](https://github.com/vercel-labs/skills/blob/main/docs/commands.md#skills-sync) があります。このREADMEの `plugins@1.3.9 add` とグローバルな `skills add -g` に共通する導入手順としては、上記の独立インストールを使います。

## 公開版と手元の導入内容をそろえる

スキルを変更したら、GitHub の `main` で公開内容を確認します。作業端末で、新規スキルには「[個別に導入する](#個別に導入する)」、導入済みスキルには「[個別に更新する](#個別に更新する)」の該当行を使います。公開したコミットに含まれるファイルとグローバルに導入されたファイルを比較し、一致を確認します。

プラグインとして導入したものは「[プラグインの更新と解除](#プラグインの更新と解除)」の手順でも更新します。個別スキルとプラグインの両方がある場合は両方を更新し、新しいセッションで確認します。yomiyasuは独立した導入元と照合し、my-pluginsの公開コミットとは分けて版を確認します。
