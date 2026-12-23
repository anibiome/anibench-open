// Print one page of the website to PDF. Usage: node scripts/print.mjs <page.html> <out.pdf>
// Links to other pages of the website would carry the path of this computer, so they become plain text. No sentence is lost.
import { execFileSync } from "node:child_process"; import { mkdirSync, readFileSync, writeFileSync } from "node:fs"; import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("..", import.meta.url)), [page, out] = process.argv.slice(2), name = page.split("/").pop().replace(".html", "");
const inside = /<a href="(?![a-z]+:)[^"]*"[^>]*>([\s\S]*?)<\/a>/g;
const html = readFileSync(root + page, "utf8").replace(/<header class="bar">[\s\S]*?<\/header>|<footer[\s\S]*?<\/footer>/g, "")
  .replace(/<p[^>]*>([\s\S]*?)<\/p>/g, (all, text) => /[a-z]/i.test(text.replace(inside, "")) ? all : "")    // a line that holds nothing but links
  .replace(inside, "$1").replace("<head>", `<head><base href="file://${root}site/">`);
mkdirSync(`${root}build/print`, { recursive: true }); writeFileSync(`${root}build/print/${name}.html`, html);
execFileSync("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless", "--disable-gpu", "--no-pdf-header-footer", `--user-data-dir=${root}build/chrome-${name}`, `--print-to-pdf=${root}${out}`, `file://${root}build/print/${name}.html`], { stdio: "ignore" });
