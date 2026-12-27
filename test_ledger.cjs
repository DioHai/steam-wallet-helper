// Offline template and ledger checks using in-memory sample data.
const fs=require('fs'), vm=require('vm'), assert=require('node:assert/strict')
const ctx={window:{scrollTo(){}},localStorage:{getItem:()=>null}}
vm.createContext(ctx)
vm.runInContext(fs.readFileSync('public/vue.js','utf8'),ctx)
ctx.document={createElement:()=>({set innerHTML(v){this.textContent=v;this.children=[{getAttribute:()=>v.split('"')[1]}]}})}
const template=fs.readFileSync('public/index.html','utf8').split('v-cloak>')[1].split('</main>')[0]
const render=ctx.Vue.compile(template)
ctx.Vue={...ctx.Vue,createApp:x=>({mount(){ctx.app=x.setup()}}),onMounted:()=>{},watch:()=>{}}
vm.runInContext(fs.readFileSync('public/app.js','utf8'),ctx)
const app=ctx.Vue.proxyRefs(ctx.app)
const now=Math.floor(Date.now()/1000)
const r={name:'sample',title:'Example',cost:750,buy:{platform:'BUFF',updateTime:now}}
app.rows=[r]
app.journal={events:[{id:'1',name:'sample',text:'match',time:now,kind:'price',read:false}],
 alerts:[{id:'a',name:'sample',metric:'cost',value:750,enabled:true}],
 trades:[{id:'t',name:'sample',qty:5,unit:750,bought:now-605000,unlock:now-10,sales:[{qty:2,amount:2000,time:now}]}]}
for(const op of ['alert','trade','sell']){
 app.startEntry(op,r,op==='sell'?app.batches[0]:null)
 assert(render(app,[]))
}
assert.equal(app.unread.length,1)
assert.equal(app.totals.open,2250)
assert.equal(app.totals.profit,500)
assert.equal(app.totals.ready,3)
assert.equal(app.form.qty,3)
assert.equal(app.remainingText(now+90061,now),'1 天 01:01:01')
assert.equal(ctx.tradeStats({...app.batches[0],unlock:now+1},now).state,'锁定中')
console.log('Ledger views, clock, cost and partial sales passed')
