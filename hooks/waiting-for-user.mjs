const marker = "<!-- my-session: waiting-for-user -->";

export const waitingForUserInstruction =
  `本人の回答・判断がないと先へ進めず、返答を待ってターンを終える場合だけ、質問に続けて最終応答の末尾の独立した行に ${marker} を付けてください。普通の回答や完了報告、任意の問いかけには付けないでください。本人の回答後に仕事を終えるときは、質問前からの合意も見直してください。`;

export function waitingForUser(text) {
  return typeof text === "string" && text.trimEnd().split(/\r?\n/).at(-1) === marker;
}
