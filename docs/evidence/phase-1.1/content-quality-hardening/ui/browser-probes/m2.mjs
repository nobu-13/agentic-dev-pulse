import {spawn} from "node:child_process";
import { chromium } from "/projects/sandbox/_pw/node_modules/playwright/index.mjs";
const srv=spawn("python3",["-m","http.server","4434","-d","/projects/sandbox/_adp/root"],{stdio:"ignore"});
await new Promise(r=>setTimeout(r,1000));
const B="http://localhost:4434/agentic-dev-pulse/";
const b=await chromium.launch({executablePath:"/usr/local/bin/chrome",args:["--no-sandbox"]});
for(const [lang,pre] of [["en",""],["ja","ja/"]]) for(const w of [360,1024]){
 const pg=await b.newPage({viewport:{width:w,height:800}});
 // banner vs bottom of page
 await pg.goto(B+pre+"updates/aidlc-release-v2.12.0/");
 await pg.evaluate(()=>window.scrollTo(0,document.body.scrollHeight));
 const o=await pg.evaluate(()=>{const bn=document.querySelector(".consent-bar").getBoundingClientRect();const f=document.querySelector(".site-footer").getBoundingClientRect();const lastLink=[...document.querySelectorAll(".footer-links a")].pop().getBoundingClientRect();return{bannerTop:bn.top,footerBottom:f.bottom,lastLinkBottom:lastLink.bottom,bodyPadBottom:getComputedStyle(document.body).paddingBottom,vh:innerHeight}});
 console.log(lang,w,"bottom-scroll",JSON.stringify(o));
 await pg.screenshot({path:`/projects/sandbox/_adp/out/bottom-${lang}-${w}.png`});
 // TOC toggle
 await pg.evaluate(()=>window.scrollTo(0,0));
 const toc=await pg.evaluate(()=>{const d=document.querySelector("details.toc-mobile");const aside=document.querySelector("aside .toc, .toc");const vis=e=>e&&e.getBoundingClientRect().height>0&&getComputedStyle(e).display!=="none";return{mobileDetails:vis(d),aside:vis(aside)}});
 console.log(lang,w,"toc",JSON.stringify(toc));
 if(toc.mobileDetails){const s=pg.locator("details.toc-mobile > summary");await s.click();const open1=await pg.evaluate(()=>document.querySelector("details.toc-mobile").open);const h1=await pg.evaluate(()=>document.querySelector("details.toc-mobile").getBoundingClientRect().height);await s.click();const open2=await pg.evaluate(()=>document.querySelector("details.toc-mobile").open);const h2=await pg.evaluate(()=>document.querySelector("details.toc-mobile").getBoundingClientRect().height);console.log(" toc click open:",open1,Math.round(h1),"close:",open2,Math.round(h2));
  await s.click(); await pg.screenshot({path:`/projects/sandbox/_adp/out/toc-${lang}-${w}.png`}); await pg.locator("details.toc-mobile a").first().click(); await pg.waitForTimeout(300); console.log(" after toc link: open=",await pg.evaluate(()=>document.querySelector("details.toc-mobile").open),"scrollY",await pg.evaluate(()=>scrollY));}
 // evidence structure
 const ev=await pg.evaluate(()=>{const ce=[...document.querySelectorAll(".claim-evidence")];const first=ce[0];const ids=[...document.querySelectorAll(".evidence")].map(e=>e.id||e.dataset.evidenceId||"");const sum=ce.slice(0,2).map(e=>e.innerText.replace(/\s+/g," ").slice(0,200));return{n:ce.length,evBlocks:ids.length,dupIds:ids.filter((x,i)=>x&&ids.indexOf(x)!==i).length,sample:sum,html:first?first.outerHTML.slice(0,900):""}});
 console.log(lang,w,"evidence",JSON.stringify(ev));
 await pg.close();
}
await b.close();srv.kill();
