// Post-reveal scoring. The evaluator verifies commitments and eligibility before calling this module.
const assert = (test, msg) => { if (!test) throw new Error(msg); };
const finite = x => Number.isFinite(x) && Math.abs(x)<=Number.MAX_SAFE_INTEGER;
const mean = xs => xs.reduce((a,b)=>a+b,0)/xs.length;
const unsupported = (reason,denominator) => ({status:"UNSUPPORTED",reason,denominator});
const quantile = (xs,q) => {
  const a=[...xs].sort((x,y)=>x-y), i=q*(a.length-1), j=Math.trunc(i);
  return a[j]+(a[Math.min(j+1,a.length-1)]-a[j])*(i-j);
};
const bounds = (point,boot) => ({point,lower_95:quantile(boot,.025),upper_95:quantile(boot,.975)});
function* resamples(n,draws,seed=1) {
  assert(Number.isInteger(draws)&&draws>0&&n>0,"Invalid bootstrap size");
  for (let d=0;d<draws;d++) {
    const sample=[];
    for(let i=0;i<n;i++) {
      seed=(Math.imul(1664525,seed)+1013904223)>>>0;
      sample.push(Math.floor(seed*n/4294967296));
    }
    yield sample;
  }
}

export function equilibrium([lo,hi],visits) {
  assert(lo<hi,"Invalid personal band");
  let side=0, streak=0, returned=null, overshoot=false, peak=0, below=false, above=false;
  visits.forEach(({time:t,value:y},i)=>{
    assert(finite(t)&&finite(y)&&(!i||visits[i-1].time<t),"Invalid visit order");
    const direction=Number(y>hi)-Number(y<lo);
    peak=Math.max(peak,lo-y,y-hi);
    below ||= direction<0; above ||= direction>0;
    if(direction) { side ||= direction; overshoot ||= direction!==side; streak=0; }
    else if(side && ++streak===2 && returned===null) returned=t;
  });
  return {below:+below,above:+above,peak,overshoot:+overshoot,return:+(returned!==null),return_time:returned};
}

export function observed(c,data) {
  const t=c.cutoff,end=t+c.horizon;
  if(!data) return null;
  if(c.family==="dynamic_equilibrium_allostasis") {
    const vs=data.visits??[],last=vs.at(-1);
    if(vs.length<2 || !vs.every(v=>finite(v.value)&&finite(v.time))) return null;
    assert(vs.every(v=>t<v.time&&v.time<=end),"Outside forecast window");
    if(!finite(last.function)||!finite(last.cost)) return null;
    return {...equilibrium(c.band,vs),function:last.function,cost:last.cost};
  }
  if(c.family==="coupled_nonmonotonicity") {
    const {source_change:a,receiver_change:b,source_time:x,receiver_time:y}=data;
    if(![a,b,x,y].every(finite)) return null;
    assert(t<x&&x<y&&y<=end&&Math.abs(y-x-c.lag)<1e-9,"Invalid receiving lag");
    return {source:+(a>0),receiver:+(b>0),joint:+(a>0&&b>0),reversal:+(a*b<0)};
  }
  if(!finite(data.value)||!finite(data.time)) return null;
  const arm=c.family==="intervention_arm_contrast";
  if(arm&&!["control","active"].includes(data.arm)) return null;
  if(arm) assert(Object.keys(data).length===3,"Only factual arm outcomes are allowed");
  assert((arm?c.assignment:t)<data.time&&data.time<=end,"Outside forecast window");
  return data;
}

export const intervalScore=(y,lo,hi)=>hi-lo+20*Math.max(lo-y,y-hi,0);
function loss(y,p,kind) {
  if(kind==="brier") {
    assert([0,1].includes(y)&&finite(p)&&p>=0&&p<=1,"Invalid event");
    return {brier:(p-y)*(p-y),bias:p-y};
  }
  const [lo,point,hi]=p;
  assert(p.length===3&&[y,lo,point,hi].every(finite)&&lo<=point&&point<=hi,"Invalid interval");
  return {mse:(point-y)*(point-y),bias:point-y,winkler:intervalScore(y,lo,hi),coverage:+(lo<=y&&y<=hi)};
}

export function scoreTrack(rows,kind,controls,draws=2000,indices=null) {
  assert(["mse","brier"].includes(kind)&&controls.length&&new Set(controls).size===controls.length,"Missing loss or controls");
  const by=new Map();
  for(const r of rows) {
    if(!by.has(r.person)) by.set(r.person,[]);
    by.get(r.person).push(r);
  }
  const n=by.size;
  if(n<2) return unsupported("Need at least two held-out people",n);
  const per=[],confidence=[],base=Object.fromEntries(controls.map(k=>[k,[]]));
  const average=xs=>Object.fromEntries(Object.keys(xs[0]).map(k=>[k,mean(xs.map(x=>x[k]))]));
  for(const person of [...by.keys()].sort()) {
    const group=by.get(person);
    per.push(average(group.map(r=>loss(r.y,r.forecast,kind))));
    confidence.push(mean(group.map(r=>r.confidence)));
    for(const k of controls) {
      if(group.some(r=>!Object.hasOwn(r.baselines,k))) return unsupported("Missing control "+k,n);
      base[k].push(mean(group.map(r=>loss(r.y,r.baselines[k],kind)[kind])));
    }
  }
  const count=Math.ceil(.8*n), selected=per.map((_,i)=>i).sort((a,b)=>confidence[b]-confidence[a]).slice(0,count);
  const delta=Object.fromEntries(controls.map(k=>[k,base[k].map((v,i)=>v-per[i][kind])]));
  const boot=Object.fromEntries(controls.map(k=>[k,[]]));
  for(const sample of indices??resamples(n,draws)) {
    assert(sample.length===n&&sample.every(i=>Number.isInteger(i)&&i>=0&&i<n),"Invalid bootstrap indices");
    for(const k of controls) boot[k].push(mean(sample.map(i=>delta[k][i])));
  }
  assert(boot[controls[0]].length,"Empty bootstrap");
  const ci=Object.fromEntries(controls.map(k=>[k,{loss:mean(base[k]),...bounds(mean(delta[k]),boot[k])}]));
  const failed_against=controls.filter(k=>ci[k].lower_95<=0);
  return {status:failed_against.length?"FAIL":"PASS",people:n,rows:rows.length,metrics:average(per),controls:ci,failed_against,
    selective_risk:mean(selected.map(i=>per[i][kind])),selective_coverage:count/n};
}

export function armContrast(rows,draws=2000) {
  const arms=["control","active"].map(a=>rows.filter(r=>r.arm===a)), controls=["no_effect","arm_mean","adjusted"];
  assert(new Set(rows.map(r=>r.person)).size===rows.length,"Duplicate assignment");
  if(arms.some(a=>a.length<2)) return unsupported("Need two people per arm",rows.length);
  function differences(groups) {
    const all=groups.flat(), observed=mean(groups[1].map(r=>r.y))-mean(groups[0].map(r=>r.y));
    const contrast=k=>mean(all.map(r=>k==="candidate"?r.forecast:r.baselines[k]).map(p=>p.active[1]-p.control[1]));
    const forecast=contrast("candidate"), error=forecast-observed;
    return {observed,forecast,error,...Object.fromEntries(controls.map(k=>[k,(contrast(k)-observed)*(contrast(k)-observed)-error*error]))};
  }
  const point=differences(arms), streams=arms.map((a,i)=>resamples(a.length,draws,i+1)), boot=[];
  for(let i=0;i<draws;i++) boot.push(differences(arms.map((a,j)=>streams[j].next().value.map(i=>a[i]))));
  const estimates=Object.fromEntries(Object.keys(point).map(k=>[k,bounds(point[k],boot.map(b=>b[k]))]));
  const failed_against=controls.filter(k=>estimates[k].lower_95<=0);
  return {status:failed_against.length?"FAIL":"PASS",arm_sizes:arms.map(a=>a.length),estimates,failed_against};
}

// Accept only the evaluator's prepared rows. Custody, schema and digest checks run in Python.
const verdict = results => {
  const states=Object.values(results).map(x=>x.status);
  return states.includes("FAIL")?"FAIL":states.length && states.every(x=>x==="PASS")?"PASS":"UNSUPPORTED";
};
export function gradePrepared(prepared,key,protocol,draws=2000) {
  const held=new Map(), families={}, arm="intervention_arm_contrast", sparse="sparse_mask_invariance";
  const original=c=>["original","subset"].includes(c.variant??"original");
  const expected=new Set(prepared.filter(r=>original(r.case)).map(r=>r.case.id));
  for(const row of key.rows) {
    assert(expected.has(row.id)&&!held.has(row.id),"Unknown or duplicate key row");
    held.set(row.id,row);
  }
  for(const f of protocol.families) {
    const rows=[], people=new Set(), controls=protocol.required_baselines[f];
    let reason=null;
    for(const r of prepared.filter(r=>r.case.family===f)) {
      const c=r.case;
      people.add(c.person);
      if(r.missing) { reason=r.missing; continue; }
      if(!original(c)) continue;
      const h=held.get(c.id), y=observed(c,h?.outcome);
      if(!y) { reason="Missing outcome, resource, timing or allocation"; continue; }
      if(!controls.every(k=>h.baselines&&Object.hasOwn(h.baselines,k))) { reason="Missing required baseline"; continue; }
      if(f===arm) assert(h.baselines.no_effect.active[1]===h.baselines.no_effect.control[1],"Invalid no-effect control");
      rows.push({person:c.person,case:c,y,forecast:r.prediction,confidence:r.confidence,baselines:h.baselines});
    }
    if(reason||!rows.length) { families[f]=unsupported(reason??"No eligible cases",people.size); continue; }
    const tracks={};
    for(const [target,kind] of Object.entries(protocol.targets[f])) for(const variant of (f===sparse?["original","subset"]:["original"])) {
      const group=rows.filter(r=>(r.case.variant??"original")===variant&&(f!==arm||r.y.arm===target));
      if(f===sparse) {
        const other=new Map(rows.filter(r=>r.case.variant!==variant).map(r=>[r.case.group,r.y]));
        assert(group.every(r=>["value","time"].every(k=>other.get(r.case.group)?.[k]===r.y[k])),"Subset targets differ");
      }
      const data=group.map(r=>({person:r.person,y:r.y[f===arm?"value":target],confidence:r.confidence,
        forecast:r.forecast[target],baselines:Object.fromEntries(controls.map(k=>[k,r.baselines[k][target]]))}));
      tracks[f===sparse?variant:target]=scoreTrack(data,kind,controls,draws);
    }
    if(f===arm) tracks.contrast=armContrast(rows.map(r=>({...r,arm:r.y.arm,y:r.y.value})),draws);
    families[f]={status:verdict(tracks),denominator:people.size,tracks};
  }
  return {status:verdict(families),families,draws,commitment:key.commitment};
}
