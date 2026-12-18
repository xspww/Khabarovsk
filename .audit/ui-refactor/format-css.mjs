import fs from "node:fs";

const file = process.argv[2];
if (!file) throw new Error("usage: node format-css.mjs <css-file>");
const src = fs.readFileSync(file, "utf8");

let out = "";
let indent = 0;
let buffer = "";
let i = 0;
const pad = () => "  ".repeat(indent);

function flush() {
  const token = buffer.trim();
  if (token) out += pad() + token + "\n";
  buffer = "";
}

while (i < src.length) {
  const ch = src[i];
  if (ch === "/" && src[i + 1] === "*") {
    const end = src.indexOf("*/", i + 2);
    if (end < 0) throw new Error("unterminated comment");
    flush();
    out += pad() + src.slice(i, end + 2) + "\n";
    i = end + 2;
    continue;
  }
  if (ch === '"' || ch === "'") {
    const quote = ch;
    buffer += ch;
    i += 1;
    while (i < src.length) {
      buffer += src[i];
      const current = src[i];
      if (current === quote && src[i - 1] !== "\\") {
        i += 1;
        break;
      }
      i += 1;
    }
    continue;
  }
  if (ch === "{") {
    const head = buffer.trim();
    buffer = "";
    out += pad() + (head ? `${head} {` : "{") + "\n";
    indent += 1;
    i += 1;
    continue;
  }
  if (ch === "}") {
    flush();
    indent = Math.max(0, indent - 1);
    out += pad() + "}\n";
    i += 1;
    continue;
  }
  if (ch === ";") {
    buffer += ch;
    flush();
    i += 1;
    continue;
  }
  buffer += ch;
  i += 1;
}
flush();

fs.writeFileSync(file, out);
console.log(`formatted ${file}`);
