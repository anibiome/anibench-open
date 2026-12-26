// Node 22+. Run from the repository root with "node tests/site-smoke.mjs".
// --offline checks the data, templates, local links, selectors and scores without starting Chrome.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFileSync, readdirSync, mkdtempSync, mkdirSync, existsSync } from "node:fs";
import { createServer } from "node:http";
import { extname, resolve } from "node:path";
import { score } from "../site/engine.mjs";
import { check, fromCsv, standard } from "../site/studies.mjs";
import { improve, resize, road } from "../site/plan.mjs";
import { cardRows, selectCards } from "../site/catalogue.mjs";
import { indicators, proposals } from "../site/calculator.mjs";

const read = path => readFileSync("site/" + path, "utf8");
const { studies, reference: ref, constants: con } = JSON.parse(read("data.json"));
const pages = readdirSync("site").filter(f => f.endsWith(".html"));
const files = readdirSync("site", {recursive:true}).filter(f => f !== "figures");
const template = read("template.csv"), json = readFileSync("studies/pearl.json", "utf8");
// Parallel-arm import fixture using the template assays, never part of the catalogue.
const multi = 'system,assay,features,people,days,arm,arm_n,gives,randomised\r\n' +
  'proteome,"Olink, ""Explore""",2900,60,"0,56",usual,60,,true\r\n' +
  'proteome,"Olink, ""Explore""",2900,60,"0,56",active,60,A,true\r\n' +
  'clinical,Blood tests,40,60,0 28 56,usual,60,,true\r\n' +
  'clinical,Blood tests,40,60,0 28 56,active,60,A,true\r\n' +
  'daily,Wearable,20,45,daily 56,active,60,A,true';
const from = text => fromCsv(text, ref);
const preview = card => {
  assert.deepEqual(check(card, ref), []);
  const x = score(card,ref,con), html = indicators(x,card,con);
  assert.doesNotMatch(html, /NaN|undefined|Infinity/);
  return [x.width,x.depth,x.wxd].map(v => v.toFixed(2));
};
const first = studies.filter(standard).sort((a,b) => b.levels[0].intervene - a.levels[0].intervene)[0];
const trial = JSON.parse(json), custom = from(multi);
const options = card => improve(card,ref,con).filter(v=>v.gain>0);
const path = card => road(card,ref,con).study;
const expected = { template:preview(from(template)), multi:preview(custom), json:preview(trial),
  first:first.id, original:preview(first), resized:preview(resize(first,1000)), homePlan:preview(path(first)),
  one:preview(options(first)[0].study), plan:preview(path(trial)), ranked:studies.filter(standard).length,
  total:studies.length, all:studies.map(s=>s.id), bestAll:studies.reduce((a,b)=>a.levels[0].intervene>b.levels[0].intervene?a:b).id };

function offline() {
  assert.equal(pages.length,11);
  assert.equal(studies.length,104);
  assert.equal(from(template).n,120);
  assert.equal(custom.n,120);
  assert.equal(custom.layers[0].assay,'Olink, "Explore"');
  assert.deepEqual(custom.layers.map(x=>x.arms), [[1,2],[1,2],[2]]);
  assert.deepEqual(custom.design.arms,[{n:60,gives:[]},{n:60,gives:["A"]}]);
  assert.ok(score(custom,ref,con).intervene>0);
  for (const invalid of ["", template.split("\n")[0], template.replace("2900",""), template.replace("110","-1"),
    multi.replace("active,60","active,59"), multi.replace("clinical,Blood",'clinical,"Blood'), multi.replace("A,true","A,false"),
    multi.replace("arm_n","arm"), template.replace("0 56","0,56"), template.replace("daily 56","daily 999999")])
    assert.throws(()=>from(invalid));
  assert.equal(from("\uFEFF"+template.replaceAll(",","\t")).layers.length,4);
  assert.equal(from(template.replace("Blood tests",'"Blood\ntests"')).layers[2].assay,"Blood\ntests");
  for (const s of studies) {
    const result = score(s,ref,con);
    for (const k of ["width","depth","wxd","lambda2","bridge","coherence","coordinated_wxd"]) assert.ok(Math.abs(result[k]-s[k])<5.01e-8,s.id+" "+k);
    preview(s);
    assert.ok(selectCards(studies,{query:s.id}).includes(s),s.id);
    assert.ok(cardRows([s]).includes("explore.html?study="+s.id+"#plan"));
  }
  for (const status of ["completed","planned","hypothetical","ongoing","ranked"]) {
    const result = selectCards(studies,{status});
    assert.equal(result.length,studies.filter(s=>status==="ranked"?standard(s):s.status===status).length);
  }
  for (const s of ref.systems) assert.equal(selectCards(studies,{system:s.id}).length,studies.filter(x=>x.layers.some(l=>l.system===s.id)).length);
  const keys = {people:s=>s.n,wxd:s=>s.wxd,coordinated:s=>s.coordinated_wxd,observe:s=>s.levels[0].observe,intervene:s=>s.levels[0].intervene??-1};
  for (const [sort,key] of Object.entries(keys)) {
    const sorted = selectCards(studies,{sort}).map(key);
    assert.deepEqual(sorted,[...sorted].sort((a,b)=>b-a));
  }
  assert.equal(selectCards(studies,{query:"no-such-card-zzzz"}).length,0);
  for (const s of [trial,custom,from(template),first]) {
    const rows = options(s);
    assert.doesNotMatch(proposals(rows), /NaN|Infinity|undefined/);
    assert.ok(rows.length && rows[0].gain>0);
    for (const row of rows) {
      assert.deepEqual(check(row.study,ref),[]);
      assert.equal(score(row.study,ref,con).whole,row.whole);
    }
  }
  for (const name of pages) {
    const html=read(name);
    assert.doesNotMatch(html,/\{\{|\}\}|\*\*|\bNaN\b/);
    const ids=[...html.matchAll(/\sid="([^"]+)"/g)].map(m=>m[1]);
    assert.equal(new Set(ids).size,ids.length,name+" duplicate id");
    for (const [,link] of html.matchAll(/(?:href|src)="([^"]+)"/g)) {
      const url=new URL(link,"http://localhost/"+name);
      if (url.origin!=="http://localhost") continue;
      const file=url.pathname.slice(1)||"index.html";
      assert.ok(files.includes(file),link);
      if(url.hash) assert.ok(read(file).includes('id="'+url.hash.slice(1)+'"'),name+" "+link);
    }
  }
  for (const name of files.filter(f=>f.endsWith(".svg"))) assert.doesNotMatch(read(name),/NaN|undefined|Infinity/);
  console.log("Offline PASS: "+pages.length+" pages, "+files.length+" assets/pages, "+studies.length+" cards, filters, sorting, local targets, scores, template + parallel CSV and JSON.");
}
offline();

// Runs in the document's own JS context. Only local files are exercised.
export async function exercise(page, expected, template, multi, json) {
  const q = s => document.querySelector(s), all = s => [...document.querySelectorAll(s)];
  const test = (ok,msg) => { if(!ok) throw Error(page+" "+msg); };
  const click = s => { test(q(s),s); q(s).click(); };
  const change = (s,v,event="change") => {
    const t=q(s); test(t,s); t.value=v; test(t.value===String(v),s+" rejected "+v);
    t.dispatchEvent(new Event(event,{bubbles:true}));
  };
  const fields = box => all(box+" .indices dd").map(t=>t.textContent);
  const match = (box,values) => test(JSON.stringify(fields(box).slice(0,3))===JSON.stringify(values),box+" mismatch "+fields(box)+" vs "+values);
  const units = box => {
    click("#units summary");
    const before=fields(box);
    const input='#units input[data-unit="clinical"]';
    change(input+'[data-key="usd"]',1234);
    change(input+'[data-key="minutes"]',4321);
    test(before[7]!==fields(box)[7] && before[8]!==fields(box)[8],"unit edits");
    click("#units button"); test(before.join()===fields(box).join(),"unit restore");
  };
  if(page==="index.html"){
    match("#aout", expected.original);
    change("#astudy","pearl"); match("#aout",expected.json);
    change("#astudy",expected.first);
    change("#asize",300,"input"); test(+q("#an").value===1000,"slider");
    change("#an",500); test(q("#graph-study").textContent.includes("500"),"participant change");
    change("#an",1000);
    for(const v of ["0","0,28","0,90,180,270,365","keep"]) {
      change("#schedule",v);
      if(v==="0") test(fields("#aout")[1]==="1.00","snapshot");
    }
    match("#aout",expected.resized);
    click("#reset"); units("#aout");
    click("#aout [data-i]"); match("#aout",expected.one);
    click("#reset"); click("#aout [data-plan]"); click("#aout [data-road]"); match("#aout",expected.homePlan);
    click("#reset"); test(all("#field circle").length>1 && all("#field line").length>0,"graph");
  }
  if(page==="explore.html"){
    click("#open");
    test(all("#rows .row").length===expected.ranked,"eligible");
    click('[data-p="biohacking"]'); test(all("#rows .row").length>expected.ranked,"pilot filter");
    click('[data-p="standard"]'); click("#all");
    for(const b of all("#bench button")) b.click();
    click('[data-k="3"]'); click('[data-b="intervene"]');
    test(q("#shown").textContent.includes("Showing "+all("#rows .row").length+" "),"count");
    change("#min",4,"input"); change("#level",2); click('#rows .row');
    test(q("#rows .more table"),"open row");
    change('#duel select[data-k="0"]',"pearl"); change('#duel select[data-k="1"]',expected.first);
    match("#duel .versus",expected.json);
    change("#wstudy","pearl"); click('[data-n="1000"]'); test(q("#wout").textContent==="1,000","resize");
    for(const b of all("#wcomp button")) b.click();
    change("#wn",2,"input"); test(q("#wmap svg") && q("#wcurves svg"),"curves");
    click("#wplan"); click("#blank");
    const upload=async(name,text) => {
      const dt=new DataTransfer(); dt.items.add(new File([text],name));
      const t=q("#file"); t.files=dt.files; t.dispatchEvent(new Event("change",{bubbles:true}));
      for(let i=0;i<200 && t.files.length;i++) await new Promise(r=>setTimeout(r,20));
      test(!t.files.length,"upload timeout");
    };
    await upload("template.csv",template); match("#result",expected.template);
    await upload("custom.csv",multi); match("#result",expected.multi);
    test(q("#protocol").textContent.includes("Randomised"),"CSV arms");
    change('#form [name="n"]',240); change('#form [name="times"]',"once");
    test(fields("#result")[1]==="1.00","grid schedule override");
    change('#form [name="times"]',"quarter"); change('#form [name="groups"]',"two");
    test(+fields("#result")[1]>1,"quarterly schedule");
    change('#form [name="f-clinical"]',18);
    click('#form input[value="brain"]'); test(!q('#form [name="f-brain"]').disabled,"toggle");
    await upload("bad.csv", "system,features,people\nclinical,,10");
    test(q("#found .err"),"bad CSV accepted");
    await upload("pearl.json",json); match("#result",expected.json);
    test(!q("#found .err"),"JSON error"); units("#result");
    click("#result [data-plan]"); click("#result [data-road]"); match("#result",expected.plan);
    click("#result [data-i]"); click('#form [name="keep"]');
    test(q("#rows .own"),"saved draft");
  }
  if(page==="cards.html" || page==="search.html"){
    const count = () => all("#catalogue [data-card]").length;
    const set = (k,v) => change('#catalogue [name="'+k+'"]',v,"input");
    test(count()===expected.total,"total");
    const links = all("#catalogue [data-card]").map(x=>new URL(x.querySelector("a").href).searchParams.get("study"));
    test(new Set(links).size===expected.total && expected.all.every(id=>links.includes(id)),"card links");
    set("query","UK Biobank"); test(count()>0 && count()<expected.total,"search");
    set("query","no-such-card-zzzz"); test(count()===0,"no results");
    set("query",""); set("status","ranked"); test(count()===expected.ranked,"ranked");
    set("system","clinical"); test(count()>0 && count()<expected.ranked,"system");
    set("status","");set("system","");
    for(const v of ["people","observe","wxd","coordinated","intervene"]) set("sort",v);
    test(q("[data-card]").dataset.card===expected.bestAll,"sort");
    click('#catalogue [type="reset"]'); await Promise.resolve(); test(count()===expected.total,"reset");
  }
  // The method and validation prose discuss undefined rates and correlations.
  const rendered = document.body.innerText.replaceAll("is undefined","").replaceAll("an undefined rate","");
  test(!/\b(NaN|undefined|Infinity)\b/.test(rendered),"invalid value rendered");
  return page+" PASS";
}

const mime = { ".html":"text/html", ".mjs":"text/javascript", ".svg":"image/svg+xml", ".css":"text/css", ".json":"application/json", ".pdf":"application/pdf", ".csv":"text/csv" };
async function run() {
  const errors=[];
  const server=createServer((req,res)=>{
    const file=new URL(req.url,"http://localhost").pathname.slice(1)||"index.html";
    if (!files.includes(file)) { errors.push("404 "+file); res.writeHead(404).end(); return; }
    res.setHeader("Content-Type",mime[extname(file)]||"application/octet-stream");
    res.end(readFileSync("site/"+file));
  });
  let chrome, socket;
  try {
    server.listen(0,"127.0.0.1");
    await once(server,"listening");
    const origin="http://127.0.0.1:"+server.address().port+"/";
    const mac="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
    mkdirSync("build",{recursive:true});
    const profile=mkdtempSync(resolve("build","smoke-"));
    chrome=spawn(process.env.CHROME || (existsSync(mac)?mac:"google-chrome"),
      ["--headless","--disable-background-networking","--disable-gpu","--no-first-run","--remote-debugging-port=0","--user-data-dir="+profile,"about:blank"]);
    const port=await new Promise((ok,fail)=>{
      const timer=setTimeout(()=>fail(Error("Chrome startup timeout")),20000);
      let out="";
      chrome.stderr.on("data",d=>{
        out+=d;
        const match=out.match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)\//);
        if (match) { clearTimeout(timer);ok(match[1]); }
      });
      chrome.once("error",err=>{clearTimeout(timer);fail(err);});
      chrome.once("exit",(code,signal)=>{clearTimeout(timer);fail(Error("Chrome exited "+(signal||code)+" "+out));});
    });
    const targets=await fetch("http://127.0.0.1:"+port+"/json/list").then(r=>r.json());
    socket=new WebSocket(targets.find(t=>t.type==="page").webSocketDebuggerUrl);
    await once(socket,"open");
    let id=0;
    const queue=new Map();
    socket.onmessage=({data})=>{
      const msg=JSON.parse(data), p=msg.params;
      if (msg.id) {queue.get(msg.id)?.(msg);return;}
      if (msg.method==="Runtime.exceptionThrown") errors.push(p.exceptionDetails);
      if (msg.method==="Runtime.consoleAPICalled" && p.type==="error") errors.push(p.args);
      if (msg.method==="Log.entryAdded" && p.entry.level==="error") errors.push(p.entry);
      if (msg.method==="Network.responseReceived" && p.response.status>=400) errors.push(p.response.url+" "+p.response.status);
      if (msg.method==="Network.loadingFailed" && !p.canceled) errors.push(p.errorText);
    };
    const send=(method,params={})=>new Promise((ok,fail)=>{
      const i=++id, timer=setTimeout(()=>{queue.delete(i);fail(Error(method+" timeout"));},60000);
      queue.set(i,msg=>{queue.delete(i);clearTimeout(timer);msg.error?fail(Error(msg.error.message)):ok(msg.result);});
      socket.send(JSON.stringify({id:i,method,params}));
    });
    const evaluate=async expression=>{
      const r=await send("Runtime.evaluate",{expression,awaitPromise:true,returnByValue:true});
      if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
      return r.result.value;
    };
    for (const domain of ["Page","Runtime","Log","Network"]) await send(domain+".enable");
    const width=w=>send("Emulation.setDeviceMetricsOverride",{width:w,height:900,deviceScaleFactor:1,mobile:false});
    for (const page of pages) {
      await width(1440);
      const url=origin+page;
      await send("Page.navigate",{url});
      const ready=({"index.html":"#aout .indices","explore.html":"#result .indices","cards.html":"[data-card]","search.html":"[data-card]"})[page]||"main";
      for(let i=0;i<200;i++){
        if(await evaluate('location.href === '+JSON.stringify(url)+' && document.readyState==="complete" && !!document.querySelector("'+ready+'")').catch(()=>false)) break;
        if(i===199) throw Error(page+" load failure "+JSON.stringify(errors));
        await new Promise(r=>setTimeout(r,50));
      }
      const args=[page,expected,template,multi,json].map(x=>JSON.stringify(x)).join(",");
      console.log(await evaluate("("+exercise.toString()+")("+args+")"));
      for(const w of [1440,375,320]){
        await width(w);
        const overflow=await evaluate("document.documentElement.scrollWidth - innerWidth");
        assert.ok(overflow<=1,page+" overflow "+overflow+" at "+w);
        assert.ok(await evaluate("[...document.images].every(i=>i.complete && i.naturalWidth>0)"),page+" image");
      }
    }
    for (const file of files) {
      const r=await fetch(origin+file);assert.equal(r.status,200,file);
      assert.ok((await r.arrayBuffer()).byteLength,file);
    }
    assert.deepEqual(errors,[]);
    console.log("Chrome PASS: "+pages.length+" pages, 0 console errors, 0 page errors, 0 failed assets. Uploads, plans, comparison, cards and search PASS.");
  } finally {
    socket?.close(); chrome?.kill(); server.close();
  }
}
export const inputs = [expected,template,multi,json];
if(!process.argv.includes("--offline")) await run();
