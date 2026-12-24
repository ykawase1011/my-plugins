import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

const folders = ["未反映", "反映済み", "非採用"];
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/;
const isConfirmed = (review) => ["confirmed", "confirmed_zero"].includes(review?.status)
  && typeof review.evidence === "string" && review.evidence.trim() !== "";

// Read the prototype Markdown format used by the synthetic save test.
export function reconcileSessions(root, sessionIds) {
  const materials = new Map();
  for (const folder of folders) {
    for (const entry of readdirSync(join(root, folder), { withFileTypes: true })) {
      if (!entry.name.endsWith(".md")) continue;
      if (!entry.isFile()) throw new Error("Material must be a regular file");
      const match = readFileSync(join(root, folder, entry.name), "utf8")
        .match(/^# [^\n]+\n```json\n([^\n]+)\n```(?:\n|$)/);
      if (!match) throw new Error("Missing material metadata");
      const data = JSON.parse(match[1]);
      const id = data.session_id;
      if (typeof id !== "string" || !uuid.test(id) || entry.name !== id + ".md") {
        throw new Error("Material filename and session ID disagree");
      }
      if (materials.has(id)) throw new Error("Duplicate material for session ID");
      materials.set(id, { folder, data });
    }
  }

  const extractionPending = [];
  const awaitingReflection = [];
  const reflected = [];
  const nonAdopted = [];
  for (const id of new Set(sessionIds)) {
    const material = materials.get(id);
    if (!isConfirmed(material?.data.A) || !isConfirmed(material?.data.B)) {
      extractionPending.push(id);
    } else if (material.folder === "反映済み") {
      reflected.push(id);
    } else if (material.folder === "非採用" && typeof material.data.reason === "string" && material.data.reason.trim()) {
      nonAdopted.push(id);
    } else {
      awaitingReflection.push(id);
    }
  }

  return {
    extractedCount: awaitingReflection.length + reflected.length + nonAdopted.length,
    reflectedCount: reflected.length,
    extractionPending, awaitingReflection, reflected, nonAdopted,
  };
}
