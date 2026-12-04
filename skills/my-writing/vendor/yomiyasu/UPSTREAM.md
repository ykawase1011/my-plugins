# 同梱した yomiyasu

- 出典: [nanaism/yomiyasu](https://github.com/nanaism/yomiyasu)
- バージョン: 3.4.1
- 固定コミット: [`3979c750b5e1fe9892bd47bb354f0fb51d534ff2`](https://github.com/nanaism/yomiyasu/tree/3979c750b5e1fe9892bd47bb354f0fb51d534ff2)
- 配布元: 上記コミットの `skills/yomiyasu/` 全体。上流ファイルは改変せず、この説明と `SHA256SUMS` を追加している。
- ライセンス: [MIT](LICENSE)。Unicode由来のデータに関する [Unicode License V3](UNICODE-LICENSE.txt) も同梱。

my-writing の日本語の仕上げから SKILL.md を読む。単独の `/yomiyasu` コマンドとしての登録は前提にしない。参照資料・検査スクリプト・ライセンスが同じフォルダ内にあるため、my-writing の個別導入にも付属する。

検査には Python 3.9 以上を使い、追加のPythonパッケージは不要。検査スクリプトはローカルファイルを読み、同梱の lint・diff を子プロセスで実行する。ネットワーク送信は行わない。通常の検査は作業先の `.yomiyasu/` に原文等の写しと検査記録を保存する（場所は上流の `--state-dir` / `YOMIYASU_STATE_DIR` で変更できる）。記録を保存しない指定や実行できない場合の扱いは SKILL.md に従う。

上流の任意の `yomiyasu_hook.py` は配布物との一致のため含めるが、my-plugins の hook には登録しない。外部ライブラリの導入、上流のコーパス作成・取得、任意hookの有効化は行わない。

## 更新するには

1. 上流のリリースとコミットを選び、`skills/yomiyasu/`、LICENSE、参照先、Pythonの必要バージョンを確認する。コードの入出力、子プロセス、通信、任意hookへの変更を精査する。
2. このフォルダの上流ファイルをそのコミットの配布物で置き換え、削除されたファイルも除く。この説明の版・コミットを更新する。`SHA256SUMS` は上流の各ファイルを相対パス順に並べた SHA-256 とし、この説明とチェックサム自身を除く。
3. `node --test test/*.test.mjs` を実行する。移動先からの検査実行、個別スキルと各プラグインのクリーン導入・更新、既存hook、新しいセッションでの新規作成・改稿を確認する。Python未導入など実行できなかった経路は報告する。
4. my-plugins の3つのバージョン（package.json と Claude Code・Codex の plugin.json）をそろえて更新し、公開後にREADMEの導入・更新手順で利用端末へ反映する。公開コミットと導入ファイルを比較する。
