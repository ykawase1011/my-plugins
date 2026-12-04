import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

export function sessionContext() {
  const skill = readFileSync(new URL("../skills/my-session/SKILL.md", import.meta.url), "utf8");
  const [, , body] = skill.split(/^---\r?$/m, 3);
  const reader = fileURLToPath(new URL("../skills/my-settings/scripts/general_settings.py", import.meta.url));

  return [
    "以下は my-session の手順です。依頼ごとに着手時の手順を使い、実際に仕事を終えて成果を報告する前に完了報告の前の手順を使ってください。",
    `対象フォルダーが一意なら、短い質問でも返答前に対象フォルダーで python3 を使い、${JSON.stringify(reader)} を read 引数付きで実行してください。effective.outputFormat は今回の指示や成果物の指定がない場合に適用します。`,
    "質問への回答、確認待ちや中断を案件の完了として扱わないでください。閲覧・反映の権限は元の依頼に従ってください。",
    body.trim(),
  ].join("\n\n");
}
