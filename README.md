# my-skills

ykawase1011 の理念と仕事の進め方を詰め込んだ、AIエージェント向けのスキル集。端末やエージェントが変わっても、判断に迷ったときに何を優先するか、仕事をどう進めるかを引き継げるようにしています。

## 現在のスキル

- [my-soul](skills/my-soul/SKILL.md) は、ykawase1011 が仕事を任せるとき、引き継ぐとき、仕組みを選ぶときに大切にする考え方をまとめています。
- [my-development](skills/my-development/SKILL.md) は、作業中の変更を守って比較する方法、テスト結果の確認、成果の引き渡しに使います。
- [my-writing](skills/my-writing/SKILL.md) は、読み物、共有・参照用の文書、連絡文を読者と目的に合わせて書くときに使います。
- [my-orca](skills/my-orca/SKILL.md) は Orca での待機、引き継ぎ、本人の CLI 入力、作業後の片付けに使います。
- [my-obsidian-knowledge](skills/my-obsidian-knowledge/SKILL.md) は Obsidian で知見、根拠資料、調査ログを保存・再利用するときに使います。

## 個別に導入する

Node.js 22.20.0 以上の `npx` から Vercel の skills CLI 1.10.0 を使います。使いたいスキルのコマンドを選ぶと、Codex と Claude Code のユーザー環境に導入できます。

```sh
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-soul -g -a codex claude-code -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-development -g -a codex claude-code -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-writing -g -a codex claude-code -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-orca -g -a codex claude-code -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-obsidian-knowledge -g -a codex claude-code -y
npx --yes skills@1.10.0 list -g
```

導入後は新しいセッションを開き、スキル名を指定します。たとえば my-soul は、Codex では `$my-soul`、Claude Code では `/my-soul` で呼び出せます。Orca CLI や Vault を使うスキルでは、対象の環境と権限を確認します。

## 個別に更新する

更新したいスキルのコマンドを実行し、新しいセッションで確認します。

```sh
npx --yes skills@1.10.0 update my-soul -g
npx --yes skills@1.10.0 update my-development -g
npx --yes skills@1.10.0 update my-writing -g
npx --yes skills@1.10.0 update my-orca -g
npx --yes skills@1.10.0 update my-obsidian-knowledge -g
```
