import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const reader = fileURLToPath(new URL("../skills/my-settings/scripts/general_settings.py", import.meta.url));
const formats = new Map([
  ["bullets", "箇条書き"],
  ["plain-text", "Markdown の記法を使わないプレーンテキスト"],
  ["markdown", "Markdown"],
]);

function folderPreference(cwd) {
  const result = spawnSync("python3", [reader, "read"], {
    cwd, encoding: "utf8", timeout: 2_000,
  });
  if (result.status !== 0) return "";
  const { effective } = JSON.parse(result.stdout);
  const format = formats.get(effective.outputFormat);
  if (!format) return "";
  return `開始フォルダー ${JSON.stringify(cwd)} での通常の返答は ${format} を既定とします。今回の明示的な指示と成果物の指定が優先です。対象フォルダーが異なる場合や設定を更新した場合は、対象フォルダーで設定を読み直してください。`;
}

export function sessionContext(cwd) {
  const skill = readFileSync(new URL("../skills/my-session/SKILL.md", import.meta.url), "utf8");
  const [, , body] = skill.split(/^---\r?$/m, 3);

  return [
    "以下は my-session の手順です。依頼ごとに着手時の手順を使い、実際に仕事を終えて成果を報告する前に完了報告の前の手順を使ってください。",
    `対象フォルダーが一意なら、短い質問でも返答前に対象フォルダーで python3 を使い、${JSON.stringify(reader)} を read 引数付きで実行してください。effective.outputFormat は今回の指示や成果物の指定がない場合に適用します。`,
    cwd && folderPreference(cwd),
    "質問への回答、確認待ちや中断を案件の完了として扱わないでください。閲覧・反映の権限は元の依頼に従ってください。",
    body.trim(),
  ].filter(Boolean).join("\n\n");
}
