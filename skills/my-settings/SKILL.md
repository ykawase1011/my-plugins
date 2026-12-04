---
name: my-settings
description: フォルダーの一般設定を参照する。コミット・push・PR 作成・PR マージの前には、対象のローカル Git リポジトリに保存された事前許可を確認する。
---

# my-settings

## 一般設定

対象フォルダーで `python3 <このスキルのディレクトリ>/scripts/general_settings.py read` を実行する。Git の有無にかかわらず、実行したフォルダー直下の `.my-plugins/settings.json` を読む。フォルダーに指定がない項目は `~/.config/my-plugins/settings.json` の本人共通値を使う。親フォルダーは探索しない。読み取りではファイルを作成・変更しない。

`effective.outputFormat` が `plain-text` ならプレーンテキスト、`markdown` なら Markdown、`bullets` なら箇条書きを出力の既定形式として使う。今回の本人の指示、成果物の指定、適用される作業手順を優先する。読み取りに失敗した場合は、設定の参照依頼ならエラーを伝え、通常の依頼なら設定を適用せずに進める。追加・更新は `my-init` を使う。

一般設定のファイルは Git で共有できる。対応値を出力形式の既定値として扱う。操作権限は Git の事前許可の手順で判定する。

## Git の事前許可

対象の Git 作業ツリー内で `python3 <このスキルのディレクトリ>/scripts/git_settings.py read` を実行する。結果の `root` は設定を読んだ作業ツリー、`effective` はその作業ツリーで都度確認を省ける操作を示す。Git 外、読み取り失敗、未設定、または明示的な JSON の `true` がない操作は都度確認する。

| キー | 都度確認を省ける操作 |
| --- | --- |
| `commit` | ローカルでのコミット |
| `push` | push 先リモートのデフォルトブランチ以外への push |
| `pushDefaultBranch` | push 先リモートのデフォルトブランチへの直接 push。設定値の `push` と `pushDefaultBranch` が両方 `true` の場合に有効 |
| `createPullRequest` | PR の作成（Draft を含む）。この項目だけが `true` なら有効 |
| `mergePullRequest` | 通常の PR マージ。この項目だけが `true` なら有効 |

push の前に実際のリモートと更新先のブランチを確認する。リモートのデフォルトブランチを特定できず、両方の許可がなければ、その push について本人に確認する。複数のブランチを更新する場合は更新先ごとに判定する。

PR を作成・マージする前に、PR を作る先・マージ先のリポジトリを確認し、その操作の対象作業ツリーで `read` を実行する。`root` がその作業ツリーであり、マージ先リポジトリに対応することをリモートで確認でき、作成なら `effective.createPullRequest`、マージなら `effective.mergePullRequest` が `true` の場合に都度確認を省く。対象が特定できない場合や、作成先・マージ先が設定を読んだ作業ツリーのリポジトリと異なる場合（fork 元への PR など）は、本人に確認する。PR 作成、PR マージ、push の許可はそれぞれ独立して判定する。

作業中の明示的な許可・禁止を優先し、実行環境で必要な権限も確認する。

Git の共通ディレクトリ（`git rev-parse --path-format=absolute --git-common-dir`）直下の `my-skills-git-permissions.json` に Git 事前許可だけを保存する。同じ共通ディレクトリを持つ作業ツリーで共有される。別 clone、別リポジトリ、グローバル設定からは継承しない。`root` は引き続き実行元の作業ツリーを示す。`missing` は未設定のキーを示し、明示的な `false` は含まない。

共有設定がまだない場合は、互換性のため作業ツリー直下の旧 `.my-skills/settings.json` をその作業ツリー内でだけ読む。旧設定にない PR 作成・PR マージは都度確認する。旧設定パスが作業ツリーのインデックスまたは HEAD で追跡されていれば、読み取りも保存も拒否する。`read` は書き込みを行わない。

未設定項目を追加するときは、`my-init` で対象と保存のタイミングを示し、本人が未設定項目すべての回答を送信してから保存する。
