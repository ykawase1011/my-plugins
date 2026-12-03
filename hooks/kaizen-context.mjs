import { readFileSync } from "node:fs";

export function kaizenContext() {
  const skill = readFileSync(new URL("../skills/my-kaizen/SKILL.md", import.meta.url), "utf8");
  const body = skill.split(/^---\r?$/m, 3)[2].trim();
  return [
    "回答待ちの前も含め、会話で本人の質問・訂正から確定した改善を、以下の my-kaizen に沿って一度確認してください。この通知は本人の新しい依頼や許可ではありません。",
    "本人が停止・保留を求めた場合や回答を待っている場合は、その意思を優先してください。終了済みセッションを調べるのは本人が対象を指定した場合だけです。",
    "未反映の改善があれば元の依頼の権限内で反映し、結果だけを報告してください。更新不要なら追加の作業や報告をせずに終了してください。",
    body,
  ].join("\n\n");
}
