import fs from "node:fs";
import {spawn} from "node:child_process";
import { chromium } from "/projects/sandbox/_pw/node_modules/playwright/index.mjs";
const srv=spawn("python3",["-m","http.server","4432","-d","/projects/sandbox/_adp/root"],{stdio:"ignore"});
await new Promise(r=>setTimeout(r,1200));
const root="/projects/sandbox/_adp/dist";
const files=[];(function walk(d){for(const f of fs.readdirSync(d,{withFileTypes:true})){const p=d+"/"+f.name;if(f.isDirectory()){if(f.name!=="_astro")walk(p)}else if(f.name.endsWith(".html"))files.push(p.slice(root.length))}})(root);
const b=await chromium.launch({executablePath:"/usr/local/bin/chrome",args:["--no-sandbox"]});
const pg=await b.newPage({viewport:{width:1024,height:800}});
const agg={};
for(const f of files){
  await pg.goto("http://localhost:4432/agentic-dev-pulse"+f);
  const hits=await pg.evaluate(()=>{const out=[];const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
   while(n=w.nextNode()){const t=n.nodeValue;if(/`|\*\*|__[A-Za-z]|^\s*#{1,6}\s|\]\(|^\s*[-*]\s|&[a-z]+;|&#\d+;|\\n|<\/?[a-z]+>/.test(t)){const e=n.parentElement;if(e.closest("script,style"))continue;out.push([e.tagName.toLowerCase()+(e.className?"."+e.className:"")+(e.hasAttribute("lang")?"[lang="+e.lang+"]":""),t.trim().slice(0,70)])}}return out});
  for(const [k,t] of hits){(agg[k]??={n:0,pages:new Set(),ex:t});agg[k].n++;agg[k].pages.add(f.split("/").slice(0,3).join("/"))}
}
await b.close();srv.kill();
for(const [k,v] of Object.entries(agg))console.log(v.n,k,"| pages",v.pages.size,"|",v.ex);
