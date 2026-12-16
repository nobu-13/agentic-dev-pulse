import {spawn} from "node:child_process";
import { chromium } from "/projects/sandbox/_pw/node_modules/playwright/index.mjs";
const srv=spawn("python3",["-m","http.server","4436","-d","/projects/sandbox/_adp/root"],{stdio:"ignore"});
await new Promise(r=>setTimeout(r,1000));
const b=await chromium.launch({executablePath:"/usr/local/bin/chrome",args:["--no-sandbox"]});
for(const w of [360,1024,1440]){const pg=await b.newPage({viewport:{width:w,height:800}});await pg.goto("http://localhost:4436/agentic-dev-pulse/updates/aidlc-release-v2.12.0/");
console.log(w,await pg.evaluate(()=>({h:document.documentElement.scrollHeight,details:[...document.querySelectorAll("details.group")].filter(d=>d.open).length,tocDesktop:getComputedStyle(document.querySelector(".toc-desktop")).display,tocMobile:getComputedStyle(document.querySelector(".toc-mobile")).display,toTop:!!document.querySelector("[data-back-to-top],a[href='#top'],a[href='#main']"),sticky:getComputedStyle(document.querySelector(".toc-desktop")).position})));await pg.close()}
await b.close();srv.kill();
