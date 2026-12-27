// Build a fresh offline release. --check reconstructs each expected file in memory.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, renameSync, rmdirSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname } from "node:path";

const root = fileURLToPath(new URL("..", import.meta.url)), site = root+"site/";
const review = process.argv.includes("--review"), check = process.argv.includes("--check");
const into = root+(review?"dist/review/":"dist/"), read = f=>readFileSync(site+f,"utf8");
const repo = /<a\b[^>]*href="https:\/\/github\.com\/anibiome\/anibench-open[^"]*"[^>]*>([\s\S]*?)<\/a>/g;
const bare = t => t.replace(/from "\.\/(\w+)\.mjs"/g, 'from "anibench/$1"').replace('await fetch("data.json").then(r => r.json())', '(await import("anibench/data")).default');
const pack = t => "data:text/javascript;base64," + Buffer.from(t).toString("base64");
const modules = Object.fromEntries(readdirSync(site).filter(f => f.endsWith(".mjs")).sort().map(f => [f.slice(0, -4), bare(read(f))]));
for (const [f,t] of Object.entries(modules)) if (t.includes('"data.json"')) throw new Error(f+".mjs still loads data.json");
const map = JSON.stringify({ imports: { "anibench/data": pack("export default " + read("data.json")), ...Object.fromEntries(Object.entries(modules).map(([k,t])=>["anibench/"+k,pack(t)])) } });
function render(f) {
  if (!f.endsWith(".html")) return readFileSync(site+f);
  return Buffer.from(read(f).replace(repo,(link,text)=>!review?link:/GitHub/.test(text)?"":text)
    .replace(/<meta http-equiv="Content-Security-Policy"[^>]*>\n?/,"").replaceAll('href="./"','href="index.html"').replaceAll('href="./#','href="index.html#')
    .replace(/<script type="module" src="(\w+)\.mjs"><\/script>/,(_,m)=>`<script type="importmap">${map}</script>\n<script type="module">import "anibench/${m}";</script>`));
}
function files(dir,prefix="") {
  return readdirSync(dir,{withFileTypes:true}).flatMap(e=>{
    const f=prefix+e.name;
    if(e.isSymbolicLink()) throw Error("Unexpected symlink "+f);
    return e.isDirectory()?files(dir+e.name+"/",f+"/"):[f];
  });
}
const assets=files(site).filter(f=>!f.endsWith(".mjs") && f!=="data.json").sort();
const out=into+"anibench/";
if(existsSync(out) && files(out).some(f=>!assets.includes(f))) throw Error("Unexpected offline asset");
if(check) {
  for(const f of assets) if(!render(f).equals(readFileSync(out+f))) throw Error("Stale offline page "+f);
} else {
  mkdirSync(into,{recursive:true});
  const stage=mkdtempSync(into+".4.1-")+"/";
  for(const f of assets) {
    const dest=stage+"anibench/"+f;
    mkdirSync(dirname(dest),{recursive:true}); writeFileSync(dest,render(f));
  }
  execFileSync("zip",["-qrX","anibench.zip","anibench"],{cwd:stage});
  execFileSync("unzip",["-tq","anibench.zip"],{cwd:stage});
  for(const f of assets) {
    mkdirSync(dirname(out+f),{recursive:true});
    renameSync(stage+"anibench/"+f,out+f);
  }
  renameSync(stage+"anibench.zip",into+"anibench.zip");
  function removeEmpty(dir) {
    for(const e of readdirSync(dir,{withFileTypes:true})) if(e.isDirectory()) removeEmpty(dir+e.name+"/");
    rmdirSync(dir);
  }
  removeEmpty(stage);
  console.log(out+"index.html and "+into+"anibench.zip");
}
