// Blocks Claude Code from editing files listed in .claude/frozen.txt.
// Runs before every Edit/Write. Exit code 2 = block the edit and show the message to Claude.
import { readFileSync } from "node:fs";
import path from "node:path";

const root = process.env.CLAUDE_PROJECT_DIR || process.cwd();
let input = "";
for await (const chunk of process.stdin) input += chunk;

let filePath = "";
try {
  const data = JSON.parse(input);
  filePath = data?.tool_input?.file_path || data?.tool_input?.notebook_path || "";
} catch {
  process.exit(0); // can't read the request: don't block
}
if (!filePath) process.exit(0);

let frozen = [];
try {
  frozen = readFileSync(path.join(root, ".claude", "frozen.txt"), "utf8")
    .split("\n").map((l) => l.trim()).filter((l) => l && !l.startsWith("#"));
} catch {
  process.exit(0); // no frozen.txt: nothing is frozen
}

const rel = path.relative(root, path.resolve(root, filePath)).split(path.sep).join("/");
const hit = frozen.find((f) => (f.endsWith("/") ? rel.startsWith(f) : rel === f));
if (hit) {
  console.error(
    `BLOCKED: "${rel}" is frozen (matches "${hit}" in .claude/frozen.txt). ` +
    `Do not change it. Add new code in a new file instead, or ask the developer to unfreeze it.`
  );
  process.exit(2);
}
process.exit(0);
