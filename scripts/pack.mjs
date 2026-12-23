// Pack the website so that it opens with a double-click, without a server: dist/anibench/ and dist/anibench.zip
//   node scripts/pack.mjs             links to the code on GitHub
//   node scripts/pack.mjs --review    dist/review/, for people without access to the repository: no links to it
import { cpSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";

const root = new URL("..", import.meta.url).pathname, site = root + "site/", review = process.argv.includes("--review"), into = root + (review ? "dist/review/" : "dist/"), out = into + "anibench/",
  REPO = /<a\b[^>]*href="https:\/\/github\.com\/anibiome\/anibench-open[^"]*"[^>]*>([\s\S]*?)<\/a>/g, read = f => readFileSync(site + f, "utf8");
mkdirSync(out, { recursive: true });
const old = readdirSync(out).filter(f => !readdirSync(site).includes(f));      // files are overwritten, never deleted
if (old.length) throw new Error(`${out} has files that the website no longer has: ${old.join(", ")}. Move them away first.`);
cpSync(site, out, { recursive: true, filter: f => !/\.(mjs|json)$/.test(f) });
// A browser refuses to load modules and data from disk, so both go inside the page.
const bare = t => t.replace(/from "\.\/(\w+)\.mjs"/g, 'from "anibench/$1"').replace('await fetch("data.json").then(r => r.json())', '(await import("anibench/data")).default');
const pack = t => "data:text/javascript;base64," + Buffer.from(t).toString("base64");
const modules = Object.fromEntries(readdirSync(site).filter(f => f.endsWith(".mjs")).map(f => [f.slice(0, -4), bare(read(f))]));
for (const [f, t] of Object.entries(modules)) if (t.includes('"data.json"')) throw new Error(`${f}.mjs still loads data.json`);
const map = JSON.stringify({ imports: { "anibench/data": pack("export default " + read("data.json")), ...Object.fromEntries(Object.entries(modules).map(([k, t]) => ["anibench/" + k, pack(t)])) } });
for (const f of readdirSync(out).filter(f => f.endsWith(".html"))) {
  const page = readFileSync(out + f, "utf8").replace(REPO, (link, text) => !review ? link : /GitHub/.test(text) ? "" : text).replace(/<meta http-equiv="Content-Security-Policy"[^>]*>\n?/, "").replaceAll('href="./"', 'href="index.html"').replaceAll('href="./#', 'href="index.html#')
    .replace(/<script type="module" src="(\w+)\.mjs"><\/script>/, (_, m) => `<script type="importmap">${map}</script>\n<script type="module">import "anibench/${m}";</script>`);
  writeFileSync(out + f, page);
}
execFileSync("zip", ["-qrX", "anibench.zip", "anibench"], { cwd: into });
console.log(`${out}index.html and ${into}anibench.zip`);
