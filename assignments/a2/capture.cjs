// Run with Node, Playwright and Chrome after starting improved/app.py.
const {chromium}=require('playwright');
const fs=require('node:fs'), path=require('node:path'), crypto=require('node:crypto');
const root=process.argv[2]||'runs/browser-'+Date.now();
const url=process.argv[3]||'http://127.0.0.1:7861/';
if(new URL(url).hostname!=='127.0.0.1')throw Error('Use a local audit instance');
const rows=fs.readFileSync('logs/improved.jsonl','utf8').trim().split('\n').map(JSON.parse);
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try {
  fs.mkdirSync(path.join(root,'screenshots'),{recursive:true});
  const out=path.join(root,'browser.jsonl');
  fs.writeFileSync(out,'',{flag:'wx'});
  for(const row of rows){
   const id=row.id+row.arm;
   const p=await browser.newPage({viewport:{width:1190,height:1160},deviceScaleFactor:1.25});
   await p.goto(url,{waitUntil:'domcontentloaded'});
   await p.getByText(/Improved · Qwen/).first().waitFor();
   await p.getByText('How the agent reached this answer',{exact:true}).click();
   const trace=p.locator('#mm-trace textarea');
   await trace.waitFor();
   const input=p.getByLabel('Your request',{exact:true});
   await input.fill(row.input);
   await p.getByRole('button',{name:'Find a recipe',exact:true}).click();
   await p.waitForFunction(()=>document.querySelector('#mm-answer textarea')?.value && document.querySelector('#mm-trace textarea')?.value,null,{timeout:120000});
   await p.waitForTimeout(650);
   const answer=await p.locator('#mm-answer textarea').inputValue(), log=await trace.inputValue();
   const screenshot='screenshots/'+id+'.png';
   const png=await p.screenshot({path:path.join(root,screenshot),fullPage:true});
   const observed={id,input:await input.inputValue(),answer,log,screenshot,sha256:crypto.createHash('sha256').update(png).digest('hex'),utc:new Date().toISOString()};
   fs.appendFileSync(out,JSON.stringify(observed)+'\n');
   console.log(id,answer.slice(0,62),log.split('\n')[0]);
   await p.close();
  }
 } finally {await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
