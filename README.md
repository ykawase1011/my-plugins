# my-skills

ykawase1011 が AI エージェントと仕事を進めるためのスキル集です。

## スキルを選ぶ

| スキル | 使う場面 |
| --- | --- |
| [my-session](skills/my-session/SKILL.md) | 着手時に必要な知見を確認し、完了報告の前に記録やスキルの更新を判断する |
| [my-kaizen](skills/my-kaizen/SKILL.md) | 会話で確定した学びをその場で反映する、または指定された終了済みセッションを振り返り、残っている改善を実行する |
| [my-soul](skills/my-soul/SKILL.md) | 仕事の目的、優先順位、担当を決める |
| [my-development](skills/my-development/SKILL.md) | 開発中の変更を守り、テストして成果を渡す |
| [my-writing](skills/my-writing/SKILL.md) | 読み物、共有文書、連絡文を読者と目的に合わせて書く |
| [my-orca](skills/my-orca/SKILL.md) | Orca で待機、引き継ぎ、本人の CLI 入力、片付けを行う |
| [my-obsidian-knowledge](skills/my-obsidian-knowledge/SKILL.md) | Obsidian に知見と根拠を残し、あとから参照する |

## 個別に導入する

Node.js 22.20.0 以上で、使いたいスキルの行を実行します。Vercel の skills CLI 1.10.0 がユーザー環境に導入します。

```sh
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-session -g -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-kaizen -g -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-soul -g -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-development -g -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-writing -g -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-orca -g -y
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-obsidian-knowledge -g -y
```

実行元のエージェントを識別できる場合は、そのエージェントと共通の `~/.agents/skills` が対象です。実行元が分からない場合は、設定ディレクトリなどから導入先を検出し、検出がゼロなら CLI が扱う全エージェントを対象にします。

Codex、Claude Code、OpenCode 2 の3つに導入する場合は、`-a` で明示できます。OpenCode 2 の起動名が `opencode2` でも、skills CLI の指定名は `opencode` です。

```sh
npx --yes skills@1.10.0 add ykawase1011/my-skills --skill my-writing -g -a codex claude-code opencode -y
```

この例では Codex と OpenCode 2 が `~/.agents/skills` を読み、Claude Code は `~/.claude/skills` から同じファイルを参照します。導入済みの一覧は `npx --yes skills@1.10.0 list -g` で確認できます。

新しいセッションで、たとえば Codex なら `$my-soul`、Claude Code なら `/my-soul` を指定します。OpenCode 2 ではスキル名を伝えます。Orca CLI や Vault を使う場合は、対象の環境と権限を確認します。

毎回使う場合は、利用するエージェントのユーザー共通指示に「着手時と完了報告の前に、利用できる場合は `my-session` を使う」と記載します。

## 個別に更新する

更新したいスキルの行を実行し、新しいセッションで確認します。

```sh
npx --yes skills@1.10.0 update my-session -g
npx --yes skills@1.10.0 update my-kaizen -g
npx --yes skills@1.10.0 update my-soul -g
npx --yes skills@1.10.0 update my-development -g
npx --yes skills@1.10.0 update my-writing -g
npx --yes skills@1.10.0 update my-orca -g
npx --yes skills@1.10.0 update my-obsidian-knowledge -g
```

## 公開版と手元の導入内容をそろえる

スキルを変更したら、GitHub の `main` で公開内容を確認します。作業端末で、新規スキルには「[個別に導入する](#個別に導入する)」、導入済みスキルには「[個別に更新する](#個別に更新する)」の該当行を使います。公開したコミットに含まれるファイルとグローバルに導入されたファイルを比較し、一致を確認します。
