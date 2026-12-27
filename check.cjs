let fs=require('fs'),vm=require('vm'),c={}
const storage=new Map()
c.localStorage={getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)}
vm.runInNewContext(fs.readFileSync('public/vue.js','utf8'),c)
let t=fs.readFileSync('public/index.html','utf8').split('v-cloak>')[1].split('</main>')[0]
c.document={createElement:()=>({set innerHTML(v){this.textContent=v;this.children=[{getAttribute:()=>v.split('"')[1]}]}})}
try{
let render=c.Vue.compile(t)
c.Vue={...c.Vue,createApp:a=>({mount:()=>c.app=a.setup()}),onMounted:()=>{},watch:()=>{}}
vm.runInNewContext(fs.readFileSync('public/app.js','utf8'),c)
fetch('http://127.0.0.1:8765/data').then(r=>r.json()).then(d=>{
let a=c.Vue.proxyRefs(c.app);a.rows=d.rows
for(let i=0;i<3;i++){a.tab=i;console.log(i,render(a,[]).children.length)}
console.log(a.result?.items.map(v=>[v.r.title,v.num]))
const assert=require('assert')
for(const pct of [50,70,79.99,80,90,100]){
 for(const cost of [1,2,6,10,19,20,100,123,1000,7289]){
  const {cap,floor}=c.targetPrices(cost,11500,pct)
  assert.equal(cap,Math.round(100*pct))
  assert(c.proceeds(floor)*Math.round(pct*100)>=cost*10000)
  assert(c.proceeds(floor-1)*Math.round(pct*100)<cost*10000)
 }
}
a.all()
const first=d.rows[0]
a.star(first.name);a.favOnly=true
assert.equal(a.pool.length,1)
assert.equal(JSON.parse(storage.get('wallet.watch.v1'))[0],first.name)
a.star(first.name);assert.equal(a.pool.length,0)
a.favOnly=false;a.maxMiss=0
assert(a.pool.every(r=>r.missed===0))
a.defaults()
assert.equal(a.exitDay('2026-12-29'),'2027-01-05')
console.log('target, favorites, zero threshold, date passed')
a.tab=1
for(const [query,name] of [['红线 久经','AK-47 | Redline (Field-Tested)'],['AK47 表面淬火','AK-47 | Case Hardened (Field-Tested)'],['Recoil','Recoil Case'],['反冲','Recoil Case']]){
 a.query=query
 const item=a.matches.find(r=>r.name===name)
 assert(item,query)
 render(a,[])
 a.pick(item)
 assert.equal(a.active.name,name)
 assert.equal(a.query,'')
}
a.query='不存在的饰品xyz'
assert.equal(a.matches.length,0)
a.query=''
const now=Math.floor(Date.now()/1000)
const simulated={name:a.active.name,ask:27,bid:26,asks:10,bids:2,updateTime:now-60,fx:{rate:6.709,stamp:now-3600,checked:now-300}}
a.checks[simulated.name]=simulated
a.lastName=simulated.name
render(a,[])
a.costInput=70;a.saleInput=115
assert.equal(a.calc.net,10000)
assert.equal(a.calc.ratio,70)
a.saleInput=0.02;assert.equal(a.calc,null)
a.saleInput=115;a.tab=0;render(a,[])
const base={...a.active,cost:120,steam:{updateTime:now-500},buy:{...a.active.buy,sellCount:8}}
const checked=c.mergeQuote(base,simulated,now)
assert.equal(checked.ask.gross,181)
assert.equal(checked.bid.gross,174)
assert.equal(checked.used,true)
assert.equal(c.bidRow(checked).buy.sellCount,2)
assert.equal(c.mergeQuote(base,simulated,now+3601).used,false)
assert.equal(c.mergeQuote({...base,steam:{updateTime:now}},simulated,now).used,false)
assert.equal(c.mergeQuote(base,{...simulated,fx:null},now),base)
a.checks={}
a.tab=2
console.log('bilingual search and order book passed')
console.log('covered',a.coverage,'filtered',a.pool.length,'eligible',a.eligible.length)
assert.equal(new Set(d.rows.map(r=>r.name)).size,d.rows.length)
assert.equal(d.watched,1000)
assert.equal(d.guns,980)
assert.equal(a.pool.length,a.excluded.reduce((x,y)=>x+y,0)+a.eligible.length)
assert(a.visible.length<=40)
assert(a.eligible.every(r=>r.samples>=20&&r.avg<100&&r.sold>=20&&a.good(r)))
if(a.eligible.length){
 const r=a.eligible[0]
 assert.equal(a.reason({...r,steam:{...r.steam,updateTime:1}}),'Steam 超时')
 assert.equal(a.reason({...r,buy:{...r.buy,updateTime:1}}),'买入超时')
 assert.equal(a.reason({...r,soldAt:1}),'销量缺失或过期')
}
a.onlyReady=true
assert.equal(a.list.length,a.eligible.length)
a.onlyReady=false
assert(a.pool.every(r=>r.cost>=100&&r.vol<=8&&r.sold>=20))
if(a.result)assert(a.result.items.every(({r})=>a.good(r)&&r.sold>=20&&r.vol<=8&&r.cost>=100))
const sample={...d.rows[0],gun:true,soldAt:Date.now()/1000-60,sold:20,vol:8,cost:1000}
a.rows=[sample,{...sample,cost:1001},{...sample,cost:1002,sold:19},{...sample,cost:1003,vol:8.1},{...sample,cost:1004,sold:null},{...sample,cost:1005,soldAt:1},{...sample,cost:100},{...sample,cost:99}]
assert.deepEqual(a.pool.map(r=>r.cost),[1000,1001,100])
a.preset()
assert.deepEqual(a.pool.map(r=>r.cost),[1001])
a.all();assert.equal(a.list.length,8)
a.preset();assert.equal(a.pool.length,1)
assert(a.score(sample)>a.score({...sample,vol:9,sold:10}))
console.log('filters passed')
}).catch(e=>{console.log(e.stack.slice(0,300));process.exitCode=1})
}catch(e){console.log(e.stack.slice(0,300));process.exitCode=1}
