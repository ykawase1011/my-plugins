import { readFileSync } from "node:fs";
import { waitingForUserInstruction } from "./waiting-for-user.mjs";

export function sessionContext() {
  const skill = readFileSync(new URL("../skills/my-session/SKILL.md", import.meta.url), "utf8");
  const [, , body] = skill.split(/^---\r?$/m, 3);

  return [
    "以下は my-session の手順です。依頼ごとに着手時の手順を使い、実際に仕事を終えて成果を報告する前に完了報告の前の手順を使ってください。",
    "質問への回答、確認待ちや中断を案件の完了として扱わないでください。閲覧・反映の権限は元の依頼に従ってください。",
    waitingForUserInstruction,
    body.trim(),
  ].join("\n\n");
}
