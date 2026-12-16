import fs from "node:fs";
import { spawn } from "node:child_process";
import { chromium } from "/projects/sandbox/_pw/node_modules/playwright/index.mjs";
const OUT="/projects/sandbox/_adp/out";
const srv=spawn("python3",["-m","http.server","4431","-d","/projects/sandbox/_adp/root"],{stdio:"ignore"});
await new Promise(r=>setTimeout(r,1200));
const B="http://localhost:4431/agentic-dev-pulse/";
const pages=["","updates/","updates/aidlc-release-v2.12.0/","updates/aidlc-metadata-only-v0.1.0/","updates/aidlc-tag-v2.1.1/","packages/aidlc/","packages/kiro/","about/","corrections/","privacy/","404.html"];
const vps=[360,1024];
const b=await chromium.launch({executablePath:"/usr/local/bin/chrome",args:["--no-sandbox"]});
const res=[];
for(const lang of ["en","ja"]) for(const w of vps) {
  const ctx=await b.newContext({viewport:{width:w,height:800},locale:lang==="ja"?"ja-JP":"en-US"});
  for(const p of pages){
    const url=B+(lang==="ja"&&p!=="404.html"?"ja/":"")+p;
    const pg=await ctx.newPage(); const errs=[];
    pg.on("pageerror",e=>errs.push(String(e)));
    const r=await pg.goto(url,{waitUntil:"load"});
    const m=await pg.evaluate(()=>{
      const vis=e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=="hidden"};
      const small=[...document.querySelectorAll("a,button,summary,input,select,[role=button]")].filter(vis).filter(e=>{const r=e.getBoundingClientRect();return r.height<43.5||r.width<43.5}).map(e=>{const r=e.getBoundingClientRect();return `${e.tagName}.${e.className}|${(e.textContent||e.getAttribute("aria-label")||"").trim().slice(0,30)}|${Math.round(r.width)}x${Math.round(r.height)}`});
      const txt=document.body.innerText;
      const md=[...txt.matchAll(/(\*\*[^*\n]+\*\*|^#{1,6}\s\S.*$|\[[^\]\n]+\]\([^)\n]+\)|```|^\s*[-*]\s\S.*$|`[^`\n]+`)/gm)].map(x=>x[0].slice(0,60));
      const ids=[...document.querySelectorAll("[id]")].map(e=>e.id);const dupIds=ids.filter((x,i)=>ids.indexOf(x)!==i);
      const pres=[...document.querySelectorAll("pre")].map(e=>({sw:e.scrollWidth,cw:e.clientWidth,ws:getComputedStyle(e).whiteSpace,ov:getComputedStyle(e).overflowX}));
      const banner=document.querySelector("[class*=consent],[id*=consent],[class*=cookie],[id*=cookie]");
      let bn=null; if(banner){const r=banner.getBoundingClientRect();bn={cls:banner.className||banner.id,top:Math.round(r.top),h:Math.round(r.height),pos:getComputedStyle(banner).position,vis:vis(banner),vh:innerHeight}}
      const toc=[...document.querySelectorAll("details")].map(d=>({cls:d.className,open:d.open,sum:(d.querySelector("summary")?.textContent||"").trim().slice(0,30)}));
      const ev=[...document.querySelectorAll("[class*=evidence]")].map(e=>e.className).slice(0,5);
      return {small,md,dupIds,pres,bn,toc,ev,overflow:document.documentElement.scrollWidth-innerWidth,title:document.title,h1:(document.querySelector("h1")?.textContent||"").trim(),len:txt.length};
    });
    const name=`${lang}-${w}-${p.replace(/\W+/g,"_")||"home"}`;
    await pg.screenshot({path:`${OUT}/${name}.png`,fullPage:false});
    res.push({lang,w,p,status:r.status(),errs,...m});
    await pg.close();
  }
  await ctx.close();
}
await b.close(); srv.kill();
fs.writeFileSync(OUT+"/probe.json",JSON.stringify(res,null,1));
for(const r of res) console.log(r.lang,r.w,r.p,r.status,"ovf",r.overflow,"small",r.small.length,"md",r.md.length,"dup",r.dupIds.length,"pre",r.pres.length,"bn",JSON.stringify(r.bn),"toc",JSON.stringify(r.toc),"errs",r.errs.length);
