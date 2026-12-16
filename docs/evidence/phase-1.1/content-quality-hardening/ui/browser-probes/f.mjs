import {spawn} from "node:child_process";
import { chromium } from "/projects/sandbox/_pw/node_modules/playwright/index.mjs";
const srv=spawn("python3",["-m","http.server","4435","-d","/projects/sandbox/_adp/root"],{stdio:"ignore"});
await new Promise(r=>setTimeout(r,1000));
const b=await chromium.launch({executablePath:"/usr/local/bin/chrome",args:["--no-sandbox"]});
for(const [l,pre] of [["en",""],["ja","ja/"]]) for(const w of [360,1024]){
 const pg=await b.newPage({viewport:{width:w,height:800}});
 await pg.goto("http://localhost:4435/agentic-dev-pulse/"+pre);
 await pg.evaluate(()=>{localStorage.setItem("adp-analytics-consent",JSON.stringify({v:1,state:"rejected"}))});
 const f=pg.locator(".featured").first();
 const bb=await f.boundingBox();
 const words=await f.evaluate(e=>e.innerText.replace(/\s+/g," ").length);
 const pageH=await pg.evaluate(()=>document.documentElement.scrollHeight);
 console.log(l,w,"featured h",Math.round(bb.height),"chars",words,"page h",pageH);
 await f.screenshot({path:`out/featured-${l}-${w}.png`});
 await pg.close();
}
await b.close();srv.kill();
