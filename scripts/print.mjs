// Print one page of the website to PDF. Usage: node scripts/print.mjs <page.html> <out.pdf>
// Links to other pages of the website would carry the path of this computer, so they become plain text. No sentence is lost.
import { homedir } from "node:os";
import { execFileSync } from "node:child_process"; import { existsSync, readdirSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"; import { fileURLToPath } from "node:url";
const root = fileURLToPath(new URL("..", import.meta.url)), [page, out] = process.argv.slice(2), name = page.split("/").pop().replace(".html", "");
const inside = /<a href="(?![a-z]+:)[^"]*"[^>]*>([\s\S]*?)<\/a>/g;
const html = readFileSync(root + page, "utf8").replace(/<header class="bar">[\s\S]*?<\/header>|<footer[\s\S]*?<\/footer>/g, "")
  .replace(/<script[^>]*>[\s\S]*?<\/script>/g, "")
  .replace(/<p[^>]*>([\s\S]*?)<\/p>/g, (all, text) => /[a-z]/i.test(text.replace(inside, "")) ? all : "")    // a line that holds nothing but links
  .replace(inside, "$1").replace("<head>", `<head><base href="file://${root}site/">`);
mkdirSync(`${root}build/print`, { recursive: true }); writeFileSync(`${root}build/print/${name}.html`, html);
try {
  execFileSync("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless", "--disable-gpu", "--no-pdf-header-footer", `--user-data-dir=${root}build/chrome-${name}`, `--print-to-pdf=${root}${out}`, `file://${root}build/print/${name}.html`], { stdio: "ignore" });
  console.log("Printed with Chrome:", out);
} catch (error) {
  if (!["SIGABRT", "SIGTRAP"].includes(error.signal) && error.code !== "ENOENT") throw error;
  const user = homedir() + "/Library/Python";
  const local = existsSync(user) && readdirSync(user).sort().reverse().map(v => user + "/" + v + "/bin/weasyprint").find(existsSync);
  const weasyprint = process.env.WEASYPRINT || local || "weasyprint";
  const env = { ...process.env };
  if (process.platform === "darwin") env.DYLD_FALLBACK_LIBRARY_PATH ||= "/opt/homebrew/lib:/usr/local/lib";
  console.warn("Chrome unavailable. Rendering the same print HTML with WeasyPrint.");
  execFileSync(weasyprint, ["--quiet", root + "build/print/" + name + ".html", root + out], { stdio: "inherit", env });
}
