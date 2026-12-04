#!/usr/bin/env bash
# 冗長・曖昧な表現、削れる定型セクション、見出しの重複を検出する。
# ヒットは候補であって自動削除対象ではない。文脈で判断する。
set -uo pipefail

if [ $# -eq 0 ]; then
  echo "usage: check.sh <file> [file...]" >&2
  exit 2
fi

PAT_ENDING='することができ|することが可能|することが出来|する事ができ|ことが可能です|を行うことができ'
PAT_VERBOSE='を行います|を実施します|を実施する|を実行します|の実施を|を行うこと'
PAT_HEDGE='と思います|と思われます|かもしれません|のような気がし|ではないでしょうか'
PAT_EMPTY='可読性が向上|保守性が向上|拡張性が向上|コード量が増え|見通しが良く|分かりやすくなり|読みやすくなり'
PAT_ABSTRACT='一気通貫|位置づけ|よしなに|いい感じに|適切に処理|柔軟に対応'
PAT_FUTURE='将来的に|今後の拡張|拡張可能性|も考えられます|余地がある|必要に応じて検討'
PAT_BOILER='^#+[[:space:]]*(背景|目的|対象読者|用語定義|はじめに|概要|前提知識)[[:space:]]*$'

hit=0
for f in "$@"; do
  if [ ! -f "$f" ]; then
    echo "skip (not a file): $f" >&2
    continue
  fi
  found=0
  for entry in \
    "回りくどい語尾:$PAT_ENDING" \
    "冗長な動詞:$PAT_VERBOSE" \
    "断定回避:$PAT_HEDGE" \
    "中身のない評価:$PAT_EMPTY" \
    "抽象語:$PAT_ABSTRACT" \
    "拡張可能性の羅列:$PAT_FUTURE" \
    "定型セクション:$PAT_BOILER" \
  ; do
    label="${entry%%:*}"
    pat="${entry#*:}"
    out=$(grep -nE "$pat" "$f" || true)
    if [ -n "$out" ]; then
      if [ $found -eq 0 ]; then
        echo "=== $f ==="
        found=1
      fi
      echo "[$label]"
      echo "$out" | sed 's/^/  /'
    fi
  done

  # 日本語と英数字の間の半角スペース。コードブロックの中も拾うので目視で判断する
  spaced=$(perl -CSD -ne 'print "$.: $_" if /[\p{Han}\p{Hiragana}\p{Katakana}ー] [A-Za-z0-9#`(]|[A-Za-z0-9`)] [\p{Han}\p{Hiragana}\p{Katakana}]/' "$f" || true)
  if [ -n "$spaced" ]; then
    if [ $found -eq 0 ]; then
      echo "=== $f ==="
      found=1
    fi
    echo "[日本語と英数字の間のスペース]"
    echo "$spaced" | sed 's/^/  /'
  fi

  dups=$(grep -E '^#+[[:space:]]' "$f" \
    | sed -E 's/^#+[[:space:]]*//' \
    | sed -E 's/[[:space:]]+$//' \
    | sort | uniq -d || true)
  if [ -n "$dups" ]; then
    if [ $found -eq 0 ]; then
      echo "=== $f ==="
      found=1
    fi
    echo "[見出し重複]"
    echo "$dups" | sed 's/^/  /'
  fi

  if [ $found -eq 1 ]; then
    hit=1
  fi
done

if [ $hit -eq 0 ]; then
  echo "検出なし"
else
  echo
  echo "※ 上記は候補。結論の位置・セクションの要否・情報の複製は目視で確認すること。"
fi
exit 0
