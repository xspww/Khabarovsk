import fs from "node:fs";

const file = process.argv[2] || "ui/components/icons.js";
const src = fs.readFileSync(file, "utf8").trim();

const starts = [
  ["ICON_ALIASES", "const ICON_ALIASES="],
  ["ICONS", ",ICONS="],
  ["ICON_VIEWBOX", ",ICON_VIEWBOX="],
];
const positions = starts.map(([name, marker]) => {
  const at = src.indexOf(marker);
  if (at < 0) throw new Error(`marker not found: ${marker}`);
  return { name, marker, at };
});
const tailMarker = ";export function solarIcon";
const tailAt = src.indexOf(tailMarker, positions[2].at);
if (tailAt < 0) throw new Error("function tail marker not found");

function formatObject(body) {
  const inner = body.trim().replace(/^{/, "").replace(/}$/, "");
  const entries = [];
  let depth = 0;
  let quote = null;
  let buffer = "";
  for (const ch of inner) {
    if (quote) {
      buffer += ch;
      if (ch === quote) quote = null;
      continue;
    }
    if (ch === '"' || ch === "'") {
      quote = ch;
      buffer += ch;
      continue;
    }
    if (ch === "{") depth += 1;
    if (ch === "}") depth -= 1;
    if (ch === "," && depth === 0) {
      entries.push(buffer.trim());
      buffer = "";
      continue;
    }
    buffer += ch;
  }
  if (buffer.trim()) entries.push(buffer.trim());
  return `{\n${entries.map((entry) => `  ${entry},\n`).join("")}}`;
}

function objectAt(index) {
  const { marker, at } = positions[index];
  const end = index + 1 < positions.length ? positions[index + 1].at : tailAt;
  return formatObject(src.slice(at + marker.length, end));
}

const aliases = objectAt(0);
const icons = objectAt(1);
const viewbox = objectAt(2);
const tail = src.slice(tailAt + 1);

const output = `const ICON_ALIASES = ${aliases};\n\nconst ICONS = ${icons};\n\nconst ICON_VIEWBOX = ${viewbox};\n\n${tail}\n`;
fs.writeFileSync(file, output);
console.log(`formatted ${file}`);
