---
name: my-orca
description: Orca での待機、担当の引き継ぎ、本人の対話型 CLI 入力の準備、自分で手配したタブや一時 worktree の片付けに使う。
---

# Orca での待機・引き継ぎ・片付け

対象環境の Orca CLI を使う。環境が実行ファイルを指定していればそれを使う。`orca` が別製品を指す場合があるため、実体を確認し、その CLI のヘルプで構文を確かめる。

## 待機を登録する

1. 作業記録と `orca automations list` を確認する。確認担当を一人決め、対象、再開条件、起動するチャット、依頼の締切と再確認期限を記録する。
2. 結果を待たずにできる準備と検証を進める。自分で始めた短い処理は終了まで確認する。担当先の完了通知や本人の返答だけを待つ段階では、通知で再開できることを確認してターンを終える。

PR は原則として開いた担当が追う。一回の待機には、環境で使える `orca automations watch-pr` を使う。イベントと期限のどちらで再開しても、PR の現在の状態を確認する。継続監視では `orca automations trigger-options` で対応イベントを確かめる。定期実行が必要なら、利用可能な事前判定で起動を絞り、終了条件と解除担当を記録する。

## 担当を引き継ぐ

目的、確定事項、成果の場所、残件と再開条件を渡す。有効な待機・定期実行の名前と起動先、記録した worktree・タブと片付け担当も伝え、受領を確認する。成果を受け取る側は、結果と検証内容を確認してから作業を完了する。

## 本人の対話型 CLI 入力を準備する

1. 対象端末とサービスの状態を確認する。認証済みなら作業を続ける。
2. 入力が必要なら、本人が開ける workspace に専用ターミナルを用意する。例は `orca terminal create --worktree <selector> --title "<用途>" --command "<対話コマンド>" --focus --json`。ワーカー終了後も本人が使う場合は `terminal create` に `--keep-open` を付ける。環境、worktree、ハンドル、表示名、片付け担当を記録する。
3. `orca terminal list --worktree <selector> --include-visual-layouts --json` でタブを照合し、入力待ちを確認する。秘密入力では TTY のエコーが無効であることも確認する。端末名、workspace、タブ名、操作を伝え、本人が直接入力する。担当は入力内容、画面録画、スクロールバックを取得しない。本人からタブが見えないと連絡があれば、サービスとタブの状態を確認し、必要に応じて同じタブを表示する。
4. 別プロセスから認証と対話コマンドの終了を確認し、専用ターミナルを片付ける。macOS 標準 Terminal では、記録した窓 ID と TTY が一致する専用窓を閉じる。タブと表示窓が消え、元の TTY の処理が終了したことを確認する。非表示の窓 ID が残った場合は記録する。

## 自分で手配したタブと一時 worktree を片付ける

作成時に環境、worktree selector、片付け担当を記録する。開いたタブはページ ID、ターミナルのハンドル、または Agent のセッション ID も控える。自分がワーカー用に手配したものも記録する。

監督側は `worker_done` を受け取ったら、作成記録を `orca orchestration worker-list --environment <environment> --json` の dispatch、`next`、保持理由と照合する。情報が足りなければ `--full` や `worker-show --dispatch <id>` で補う。

- `reclaimable` で `autoReleaseAt` があれば Orca に任せ、タブが消えるまで待機せず残りの作業を進める。
- 明示的に保持したもの、再利用中のもの、本人が使うものは維持する。新規 worktree の既定保持は起動結果の `keepOpenByDefault` を確認する。
- 自動返却が予定されておらず、作業を終えても残っているワーカーは、所有を確認でき、継続利用の予定がない場合に限り `orca orchestration worker-release --environment <environment> --dispatch <id> --json` で返却する。`release_pending` や `release_unknown` が返ったら、結果の `next` や指示に従う。

独立して開いたタブや、旧ホスト・旧版で自動回収の対象と確認できない付随タブは、個別に照合する。

引き継ぎと、担当するレビュー・CI・検証が済んでから、記録を現在の一覧と照合する。環境を明示して対象を一つずつ閉じ、一覧から消えたことを確認する。共有対象、他者のペイン、未保存の入力・編集、使用中の処理、所有や利用状況が曖昧な対象は維持する。

| 対象 | 一覧で照合 | 閉じる操作 |
| --- | --- | --- |
| ブラウザ | `orca tab list --worktree <selector> --json` | `orca tab close --page <pageId> --worktree <selector> --json` |
| ターミナル | `orca terminal list --worktree <selector> --include-visual-layouts --json` | `orca terminal close --terminal <handle> --json` |
| ネイティブチャット | `orca agent list --worktree <selector> --json` | CLI に操作がなければ Orca の画面で閉じる |

一時 worktree は `orca worktree show` で作成記録と照合する。変更、未追跡・無視対象のファイル、stash、未配信の必要コミットに成果が残っていないかを調べ、合意した保存先から成果を再取得できることを確認する。残すタブ、使用中のセッション、従属作業があれば worktree ごと維持する。主 checkout と本人・他者の workspace も維持する。

対象外の場所から `orca worktree rm --environment <environment> --worktree <selector> --json` で個別に削除する。必要な Archive hook を実行し、失敗したら確認を止める。強制指定やブランチ削除を避け、Orca の一覧と、可能なら Git の一覧で削除を確認する。

完了報告には片付けた対象と検証結果を添える。保留した対象は理由、担当、再確認条件を記録し、担当を渡すときは受領を確認する。
