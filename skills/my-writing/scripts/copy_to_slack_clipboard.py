"""Markdownに近い下書きを、Slackに貼ると装飾が再現される形式でクリップボードに入れる。

使い方:
    python3 -I copy_to_slack_clipboard.py <下書きファイル>
        下書きをクリップボードに入れる
    python3 -I copy_to_slack_clipboard.py --from-clipboard <出力ファイル>
        Slackからコピーしたメッセージ（ユーザーが手で直したもの等）を、下書きの形式でファイルに書き出す

下書きの書き方（1行 = 1段落）:
    - 先頭が「- 」の行は箇条書き。前の半角スペース2つごとにインデントが1段深くなる
    - **太字**、[リンクの文字](URL)を使える
    - :red_circle: のような絵文字コードは、Slackの絵文字として入る。🔴 のような文字の絵文字もそのまま使える
    - 空行はそのまま空行になる

Slackからコピーしたデータでは、絵文字は文字ではなく {"slackemoji": {"text": ":red_circle:"}} という要素で入る。
--from-clipboardはこれを絵文字コードとして書き出す（読み飛ばすと絵文字が消える）。

Slack（Electron / Chromium）は、コピーしたメッセージを`org.chromium.web-custom-data`の中に
`slack/texty`（Quill Delta形式のJSON）として持つ。同じ形式で書き込むと、貼ったときに箇条書き・太字・
リンクが再現される。テキストエディタに貼ると、プレーンテキスト版が入る。
"""

import json
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

INLINE = re.compile(r"\*\*(.+?)\*\*|\[([^\]]+)\]\((https?://[^)\s]+)\)")
# 英字を1文字以上含む :name: だけを絵文字コードとみなす（10:00:00のような時刻を誤認しない）
EMOJI = re.compile(r":(?=[a-z0-9_+\-]*[a-z])[a-z0-9_+\-]+:")


def split_emoji(text: str, attrs: dict) -> list[tuple[object, dict]]:
    """文字列の中の絵文字コードを、Slackの絵文字の要素に分ける。"""
    parts: list[tuple[object, dict]] = []
    pos = 0
    for match in EMOJI.finditer(text):
        if match.start() > pos:
            parts.append((text[pos : match.start()], attrs))
        parts.append(({"slackemoji": {"text": match.group(0)}}, attrs))
        pos = match.end()
    if pos < len(text):
        parts.append((text[pos:], attrs))
    return parts


def parse_inline(text: str) -> list[tuple[object, dict]]:
    """行の中の太字・リンク・絵文字コードを(文字列または絵文字の要素, 属性)の列に分ける。"""
    parts: list[tuple[object, dict]] = []
    pos = 0
    for match in INLINE.finditer(text):
        if match.start() > pos:
            parts.extend(split_emoji(text[pos : match.start()], {}))
        if match.group(1) is not None:
            parts.extend(split_emoji(match.group(1), {"bold": True}))
        else:
            parts.append((match.group(2), {"link": match.group(3)}))
        pos = match.end()
    if pos < len(text):
        parts.extend(split_emoji(text[pos:], {}))
    return parts


def to_plain(parts: list[tuple[object, dict]]) -> str:
    out = []
    for s, a in parts:
        if isinstance(s, dict):
            out.append(s["slackemoji"]["text"])
        elif "link" in a:
            out.append(f"{s}（{a['link']}）")
        else:
            out.append(s)
    return "".join(out)


def build(draft: str) -> tuple[str, str]:
    ops: list[dict] = []
    plain: list[str] = []
    for raw in draft.rstrip("\n").split("\n"):
        bullet = re.match(r"^( *)- (.*)$", raw)
        quote = None if bullet else re.match(r"^> ?(.*)$", raw)
        body = bullet.group(2) if bullet else quote.group(1) if quote else raw
        parts = parse_inline(body)
        for s, attrs in parts:
            ops.append({"insert": s, "attributes": attrs} if attrs else {"insert": s})
        if bullet:
            indent = len(bullet.group(1)) // 2
            line_attrs: dict = {"list": "bullet"}
            if indent:
                line_attrs["indent"] = indent
            ops.append({"attributes": line_attrs, "insert": "\n"})
            plain.append("  " * indent + "・" + to_plain(parts))
        elif quote:
            ops.append({"attributes": {"blockquote": True}, "insert": "\n"})
            plain.append("> " + to_plain(parts))
        else:
            ops.append({"insert": "\n"})
            plain.append(to_plain(parts))
    texty = json.dumps({"ops": ops}, ensure_ascii=False, separators=(",", ":"))
    return texty, "\n".join(plain)


def string16(value: str) -> bytes:
    """base::PickleのWriteString16: 文字数（int32）+ UTF-16LE、4バイト境界に揃える。"""
    raw = value.encode("utf-16-le")
    out = struct.pack("<i", len(raw) // 2) + raw
    return out + b"\0" * ((-len(out)) % 4)


def to_pickle(plain: str, texty: str) -> bytes:
    payload = struct.pack("<I", 2)
    payload += string16("public.utf8-plain-text") + string16(plain)
    payload += string16("slack/texty") + string16(texty)
    return struct.pack("<I", len(payload)) + payload


JXA = """
function run(argv) {
  ObjC.import('AppKit');
  var pb = $.NSPasteboard.generalPasteboard;
  var custom = $.NSData.dataWithContentsOfFile(argv[0]);
  var plain = $.NSString.stringWithContentsOfFileEncodingError(argv[1], $.NSUTF8StringEncoding, null);
  pb.clearContents;
  var a = pb.setDataForType(custom, 'org.chromium.web-custom-data');
  var b = pb.setStringForType(plain, 'public.utf8-plain-text');
  return a && b ? 'ok' : 'failed';
}
"""


JXA_READ = """
function run(argv) {
  ObjC.import('AppKit');
  var d = $.NSPasteboard.generalPasteboard.dataForType('org.chromium.web-custom-data');
  if (!d) return 'no slack data';
  return d.writeToFileAtomically(argv[0], true) ? 'ok' : 'failed';
}
"""


def read_pickle(data: bytes) -> dict[str, str]:
    entries: dict[str, str] = {}
    pos = 8
    count = struct.unpack_from("<I", data, 4)[0]

    def read_string16(pos: int) -> tuple[str, int]:
        length = struct.unpack_from("<i", data, pos)[0]
        pos += 4
        value = data[pos : pos + length * 2].decode("utf-16-le")
        pos += length * 2
        return value, pos + (-pos) % 4

    for _ in range(count):
        key, pos = read_string16(pos)
        value, pos = read_string16(pos)
        entries[key] = value
    return entries


def to_draft(texty: str) -> str:
    """slack/textyを下書きの形式に戻す。絵文字の要素は絵文字コードにする。"""
    lines: list[str] = []
    current = ""
    for op in json.loads(texty)["ops"]:
        insert = op["insert"]
        attrs = op.get("attributes", {})
        if isinstance(insert, dict):
            if "slackemoji" in insert:
                current += insert["slackemoji"]["text"]
            else:
                raise SystemExit(f"未対応の要素があります: {json.dumps(insert, ensure_ascii=False)}")
            continue
        chunks = insert.split("\n")
        for i, chunk in enumerate(chunks):
            if chunk:
                if attrs.get("bold"):
                    chunk = f"**{chunk}**"
                if attrs.get("link"):
                    chunk = f"[{chunk}]({attrs['link']})"
                current += chunk
            if i < len(chunks) - 1:
                if attrs.get("list"):
                    current = "  " * attrs.get("indent", 0) + "- " + current
                elif attrs.get("blockquote"):
                    current = "> " + current
                lines.append(current)
                current = ""
    if current:
        lines.append(current)
    # 太字が分割されて**a****b**になったものをつなぐ
    return re.sub(r"\*\*\*\*", "", "\n".join(lines)) + "\n"


def from_clipboard(out_path: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        bin_path = Path(tmp) / "clip.bin"
        result = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", JXA_READ, str(bin_path)],
            capture_output=True, text=True, check=True,
        )
        if result.stdout.strip() != "ok":
            raise SystemExit("クリップボードにSlackのデータがありません（Slackでメッセージをコピーしてから実行する）")
        entries = read_pickle(bin_path.read_bytes())
    Path(out_path).write_text(to_draft(entries["slack/texty"]), encoding="utf-8")
    print("ok")


def main() -> None:
    if len(sys.argv) < 2 or (sys.argv[1] == "--from-clipboard" and len(sys.argv) < 3):
        print(__doc__, file=sys.stderr)
        raise SystemExit(2)
    if sys.argv[1] == "--from-clipboard":
        from_clipboard(sys.argv[2])
        return
    draft = Path(sys.argv[1]).read_text(encoding="utf-8")
    texty, plain = build(draft)
    with tempfile.TemporaryDirectory() as tmp:
        custom_path = Path(tmp) / "custom.bin"
        plain_path = Path(tmp) / "plain.txt"
        custom_path.write_bytes(to_pickle(plain, texty))
        plain_path.write_text(plain, encoding="utf-8")
        result = subprocess.run(
            ["osascript", "-l", "JavaScript", "-e", JXA, str(custom_path), str(plain_path)],
            capture_output=True, text=True, check=True,
        )
    print(result.stdout.strip())


if __name__ == "__main__":
    main()
