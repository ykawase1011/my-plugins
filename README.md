# my-skills

ykawase1011 の理念と仕事の進め方を詰め込んだ、AIエージェント向けのスキル集。端末やエージェントが変わっても、判断に迷ったときに何を優先するか、仕事をどう進めるかを引き継げるようにしています。

## 現在のスキル

- [my-orca](skills/my-orca/SKILL.md) は Orca での待機、引き継ぎ、本人の CLI 入力、作業後の片付けに使います。
- [my-obsidian-knowledge](skills/my-obsidian-knowledge/SKILL.md) は Obsidian で知見、根拠資料、調査ログを保存・再利用するときに使います。

## 個別に導入する

Node.js 22.20.0 以上の `npx` から Vercel の skills CLI 1.10.0 を使います。必要な方のコマンドを選びます。どちらも Codex と Claude Code のユーザー環境に導入します。

```sh
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-orca -g -a codex claude-code -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-obsidian-knowledge -g -a codex claude-code -y
npx --yes skills@1.10.0 list -g
```

導入後は新しいセッションを開き、Codex では `$my-orca` または `$my-obsidian-knowledge`、Claude Code では `/my-orca` または `/my-obsidian-knowledge` を指定します。対象の環境に Orca CLI や Vault の作業場所が必要な場合は、利用できる環境と権限を確認します。

## 個別に更新する

必要な方だけ実行し、更新後に新しいセッションで確認します。

```sh
npx --yes skills@1.10.0 update my-orca -g
npx --yes skills@1.10.0 update my-obsidian-knowledge -g
```
