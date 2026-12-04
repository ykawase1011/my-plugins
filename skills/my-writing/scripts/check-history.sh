#!/usr/bin/env bash
# 検討経緯の残存表現を検出する。ヒットは候補であって自動削除対象ではない。
# 参照先が会話なら削除、コードベースや既存仕様なら残す。
set -uo pipefail

if [ $# -eq 0 ]; then
  echo "usage: check-history.sh <file> [file...]" >&2
  exit 2
fi

PAT_TIME='当初|元々|もともと|以前は|変更前|旧案|旧仕様|さっき|先ほど|今回の修正|今回の変更で|最終的に|結局'
PAT_TALK='ご指摘|指摘のとおり|指摘の通り|議論の結果|検討の結果|やりとりの'
PAT_PLAN='[ABC]案|案[0-9１-９]|見送り|見送っ|却下|ボツ|不採用'
PAT_VER='旧版|前バージョン|初版|v[0-9]+ ?では|第[0-9]+ ?版'
PAT_NEG='はやらない|は行わない|は不要と判断|は対象外とした|は扱わないことに'

hit=0
for f in "$@"; do
  if [ ! -f "$f" ]; then
    echo "skip (not a file): $f" >&2
    continue
  fi
  found=0
  for entry in "時系列:$PAT_TIME" "会話参照:$PAT_TALK" "案の比較:$PAT_PLAN" "版:$PAT_VER" "否定形:$PAT_NEG"; do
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
  if [ $found -eq 1 ]; then
    hit=1
  fi
done

if [ $hit -eq 0 ]; then
  echo "検出なし"
else
  echo
  echo "※ 上記は候補。3分岐(昇格/退避/削除)で仕分けること。スコープ外宣言は残す。"
fi
exit 0
