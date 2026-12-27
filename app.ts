declare const Vue:any, echarts:any
const {createApp,ref,computed,onMounted,nextTick,watch}=Vue
const money=(fen:number)=>'¥'+(fen/100).toFixed(2)
function proceeds(total:number){
 if(!Number.isSafeInteger(total)||total<3)return 0
 let lo=0,hi=total
 while(lo<hi){
  const n=Math.floor((lo+hi+1)/2)
  if(n+Math.max(1,Math.floor(n/20))+Math.max(1,Math.floor(n/10))<=total)lo=n
  else hi=n-1
 }
 return lo
}
function estimate(cost:number,gross:number){
 const net=proceeds(gross)
 if(!Number.isSafeInteger(cost)||cost<=0||!net)return null
 return {gross,net,fee:gross-net,ratio:Math.round(cost*10000/net)/100,saving:net-cost}
}
function targetPrices(cost:number,sale:number,percent:number){
 const bp=Math.round(percent*100)
 if(!Number.isFinite(bp)||bp<1||bp>10000)return null
 const need=Math.ceil(cost*10000/bp)
 return {cap:Math.floor(proceeds(sale)*bp/10000),floor:need+Math.max(1,Math.floor(need/20))+Math.max(1,Math.floor(need/10))}
}
function mergeQuote(r:any,b:any,now:number){
 if(!b?.fx?.rate)return r
 const convert=(v:number)=>v?estimate(r.cost,Math.round(v*b.fx.rate+1e-8)):null
 const ask=convert(b.ask),bid=convert(b.bid)
 const ok=now>=b.updateTime&&now-b.updateTime<=3600&&now-b.fx.checked<86400&&now-b.fx.stamp<=345600&&!(b.ask&&b.bid&&b.bid>b.ask)
 const use=ok&&ask&&b.updateTime>(r.steam.updateTime||0)
 return {...r,rawSteam:r.steam,checked:b,ask,bid,ok,used:!!use,
  ...(use?{steam:{platform:'STEAM',sellPrice:ask.gross/100,updateTime:b.updateTime,source:'SkinPricer',sellCount:b.asks},net:ask.net,ratio:ask.ratio}:{})}
}
function bidRow(r:any){
 if(!r.ok||!r.bid||!r.checked.bids)return null
 return {...r,steam:{platform:'STEAM',sellPrice:r.bid.gross/100,updateTime:r.checked.updateTime,source:'SkinPricer'},net:r.bid.net,ratio:r.bid.ratio,
 buy:{...r.buy,sellCount:Math.min(r.buy.sellCount||0,r.checked.bids)}}
}
function plan(rows:any[],target:number,limit:number,drop:number){
 if(!Number.isFinite(target)||target<=0||target>200000||limit<1||limit>50||!Number.isInteger(limit)||drop<0||drop>30)return null
 const dp:any[]=Array(target+1);dp[0]={cost:0,sum:0,weight:0}
 const sorted=rows.map(r=>({r,ratio:(r.cost+(r.penalty||0))/r.net})).sort((a,b)=>a.ratio-b.ratio)
 for(const {r} of sorted){
  const amount=Math.floor(r.net*(100-drop)/100)
  if(amount<=r.cost||r.cost<1||r.cost>target)continue
  const price=r.cost,adjusted=price+(r.penalty||0)
  let left=Math.min(limit,r.buy.sellCount||0,Math.ceil(target/amount))
  for(let n=1;left>0;n*=2){
   const k=Math.min(left,n);left-=k
   const add=amount*k,payment=price*k,risk=adjusted*k
   for(let j=target-1;j>=0;j--){
    const prev=dp[j];if(!prev)continue
    const sum=j+add,i=Math.min(target,sum),cost=prev.cost+payment
    if(cost>target)continue
    const weight=prev.weight+risk
    if(!dp[i]||weight<dp[i].weight||(weight===dp[i].weight&&cost<dp[i].cost))dp[i]={cost,sum,prev,r,k,weight}
   }
  }
 }
 if(!dp[target])return null
 const items:any={}
 for(let a=dp[target];a.prev;a=a.prev){
  if(!items[a.r.name])items[a.r.name]={r:a.r,num:0}
  items[a.r.name].num+=a.k
 }
 return {...dp[target],items:Object.values(items)}
}
createApp({setup(){
 const raw=ref([]),status=ref('正在读取'),updated=ref(0),now=ref(Date.now()/1000),start=ref(0)
 const checks=ref({}),lastName=ref(''),err=ref(''),mode=ref('ask'),costInput=ref(''),saleInput=ref('')
 const rows=computed({get:()=>raw.value.map((r:any)=>checks.value[r.name]?mergeQuote(r,checks.value[r.name],now.value):r),set:(a:any)=>raw.value=a})
 const last=computed(()=>rows.value.find((r:any)=>r.name===lastName.value))
 const calc=computed(()=>estimate(Math.round(Number(costInput.value)*100),Math.round(Number(saleInput.value)*100)))
 const ratioLabel=(r:any)=>r?r.ratio.toFixed(2)+'%':'—'
 const usd=(v:number)=>v?'$'+(v/100).toFixed(2):'—'
 const targetPct=ref(80),favOnly=ref(false),maxMiss=ref(''),saved=ref([]),storageWarning=ref(''),badOnly=ref(false)
 const favoritesKey='wallet.watch.v1'
 try{
  const ids=JSON.parse(localStorage.getItem(favoritesKey)||'[]')
  if(Array.isArray(ids))saved.value=ids.filter((id:any)=>typeof id==='string')
 }catch{storageWarning.value='本地存储不可用，自选仅在当前页面有效'}
 function star(name:string){
  saved.value=saved.value.includes(name)?saved.value.filter((id:string)=>id!==name):[...saved.value,name]
  try{localStorage.setItem(favoritesKey,JSON.stringify(saved.value));storageWarning.value=''}
  catch{storageWarning.value='保存失败，自选仅在当前页面有效'}
 }
 const target=computed(()=>targetPrices(Math.round(+costInput.value*100),Math.round(+saleInput.value*100),+targetPct.value))
 const pct=(v:any)=>v==null?'—':v.toFixed(1)+'%'
 function fillCalc(r:any){
  costInput.value=(r.cost/100).toFixed(2)
  saleInput.value=r.steam.sellPrice.toFixed(2)
  tab.value=0;window.scrollTo({top:0,behavior:'smooth'})
 }
 const exitDay=(d:string)=>new Date(Date.parse(d+'T00:00:00Z')+7*86400000).toISOString().slice(0,10)
 const tab=ref(0),search=ref(''),kind=ref('全部'),fresh=ref(false),selected=ref(''),game=ref(298),wallet=ref(0),limit=ref(30),drop=ref(5),sort=ref('score')
 const strict=ref(false),meta=ref({}),page=ref(1),gunOnly=ref(false),curve=ref([]),loading=ref(false)
 const minPrice=ref(1),maxPrice=ref(''),minSold=ref(20),maxVol=ref(8),auto=ref(true),balanced=ref(true)
 const plat=(p:string)=>({YOUPIN:'悠悠有品',HALOSKINS:'HALOSKINS',BUFF:'BUFF',C5:'C5'}[p]||p)
 const age=(v:any)=>Math.floor(now.value-(v.updateTime||0))
 const ago=(v:any)=>age(v)<0||!v.updateTime?'未知':age(v)<60?age(v)+' 秒':age(v)<3600?Math.floor(age(v)/60)+' 分':(age(v)/3600).toFixed(1)+' 小时'
 const good=(r:any)=>age(r.steam)>=0&&age(r.steam)<=3600&&age(r.buy)>=0&&age(r.buy)<=900
 const known=(r:any)=>r.sold!=null&&now.value>=r.soldAt&&now.value-r.soldAt<48*3600
 const score=(r:any)=>!known(r)||r.vol==null?null:Math.round(100*(.50*Math.max(0,Math.min(1,(100-r.ratio)/30))+.25*Math.min(1,Math.log10(1+r.sold)/4)+.25*Math.max(0,1-r.vol/10)))
 const pool=computed(()=>rows.value.filter((r:any)=>(!favOnly.value||saved.value.includes(r.name))&&(maxMiss.value===''||(r.missRate!=null&&r.missRate<=+maxMiss.value))&&(!gunOnly.value||r.gun)&&r.cost>=Math.round(+minPrice.value*100)+(strict.value?1:0)&&(!maxPrice.value||r.cost<=Math.round(+maxPrice.value*100))&&(!+minSold.value||(known(r)&&r.sold>=+minSold.value))&&(maxVol.value===''||(r.vol!=null&&r.vol<=+maxVol.value))))
 const onlyReady=ref(false)
 function reason(r:any){
  if(!known(r))return '销量缺失或过期'
  if(!r.sold)return '暂无成交'
  if(age(r.steam)<0||age(r.steam)>3600)return 'Steam 超时'
  if(!good(r))return '买入超时'
  if(r.vol==null||r.samples<20)return '日线不足'
  if(r.avg>=100)return '回测均值过高'
  if(r.name.includes('Case Hardened'))return '特殊图案'
  if(r.ratio>=100)return '无折扣'
  return ''
 }
 const adviceFilter=ref('')
 const signals=computed(()=>{
  const map=new Map()
  for(const r of rows.value)map.set(r.name,timingSignal(r,now.value))
  return map
 })
 const advice=(r:any)=>signals.value.get(r.name)||timingSignal(r,now.value)
 const signalTotal=computed(()=>pool.value.filter((r:any)=>advice(r).rank===0).length)
 const changePct=(v:number,base:number)=>base?((v>base?'+':'')+((v/base-1)*100).toFixed(1)+'%'):'—'
 const list=computed(()=>pool.value.filter((r:any)=> (!adviceFilter.value||advice(r).label===adviceFilter.value)&&(!onlyReady.value||!reason(r))&&(!fresh.value||good(r))&&(kind.value=='全部'||(kind.value=='武器箱'?r.case:r.gun))&&(r.name+r.title+(r.cn||'')+plat(r.buy.platform)).toLowerCase().includes(search.value.trim().toLowerCase())).sort((a:any,b:any)=>{
   if(sort.value==='gap'){
    const ca=advice(a).cap,cb=advice(b).cap
    if(!ca||!cb)return Number(!ca)-Number(!cb)||a.ratio-b.ratio
    return (a.cost-ca)-(b.cost-cb)||a.ratio-b.ratio
   }
   if(sort.value==='timing')return advice(a).rank-advice(b).rank||a.ratio-b.ratio
   if(sort.value==='score')return Number(!reason(b))-Number(!reason(a))||Number(good(b))-Number(good(a))||(score(b)??-1)-(score(a)??-1)||a.ratio-b.ratio
   if(sort.value==='sold')return (b.sold??-1)-(a.sold??-1)
   return (a[sort.value]??Infinity)-(b[sort.value]??Infinity)
 }))
 const stamp=(t:number)=>t?new Date(t*1000).toLocaleString('zh-CN',{hour12:false}):'未知'
 const steamLink=(n:string)=>'https://steamcommunity.com/market/listings/730/'+encodeURIComponent(n)
 const viewer=ref(null),previewName=ref(''),broken=ref({})
 const itemsByName=computed(()=>new Map(rows.value.map((r:any)=>[r.name,r])))
 const product=(n:string)=>itemsByName.value.get(n)
 const preview=computed(()=>product(previewName.value))
 const buyLink=(r:any,p:string)=>p==='STEAM'?steamLink(r.name):r?.links?.[p]||''
 const hasPic=(r:any)=>r?.icon&&!broken.value[r.icon]
 function enlarge(r:any){
  if(!r)return
  previewName.value=r.name
  nextTick(()=>{if(viewer.value&&!viewer.value.open)viewer.value.showModal()})
 }
 function unavailable(r:any){if(r?.icon)broken.value[r.icon]=true}

 const health=computed(()=>{
  let sell=0,buy=0,both=0,history=0
  for(const r of rows.value){
    if(age(r.steam)>=0&&age(r.steam)<=3600)sell++
    if(age(r.buy)>=0&&age(r.buy)<=900)buy++
    if(good(r))both++
    if(r.samples>=20)history++
  }
  return {buy,sell,both,history}
 })
 const valid=computed(()=>list.value.filter(good))
 const eligible=computed(()=>(mode.value==="bid"&&tab.value===2?pool.value.map(bidRow).filter(Boolean):pool.value).filter((r:any)=>!reason(r)).map((r:any)=>({...r,penalty:balanced.value?Math.round(r.net*(.005*r.vol+.05*(1-Math.min(1,Math.log10(1+r.sold)/4)))):0})))
 const all=()=>{adviceFilter.value='';favOnly.value=false;maxMiss.value='';onlyReady.value=false;strict.value=false;gunOnly.value=false;minPrice.value=0;maxPrice.value='';minSold.value=0;maxVol.value='';fresh.value=false;kind.value='全部';search.value=''}
 const preset=()=>{all();strict.value=true;gunOnly.value=true;minPrice.value=10;minSold.value=20;maxVol.value=8;sort.value='score'}
 const defaults=()=>{all();minPrice.value=1;minSold.value=20;maxVol.value=8;sort.value='score'}
 const pages=computed(()=>Math.max(1,Math.ceil(list.value.length/40)))
 const visible=computed(()=>list.value.slice((page.value-1)*40,page.value*40))
 watch([adviceFilter,favOnly,maxMiss,minPrice,maxPrice,minSold,maxVol,strict,gunOnly,onlyReady,kind,search,sort,fresh],()=>page.value=1)
 watch(pages,()=>page.value=Math.min(page.value,pages.value))
 const excluded=computed(()=>{
   const count=[0,0,0,0]
   for(const r of pool.value){
    if(!known(r)||!r.sold)count[0]++
    else if(age(r.steam)<0||age(r.steam)>3600)count[1]++
    else if(!good(r))count[2]++
    else if(reason(r))count[3]++
   }
   return count
 })
 const query=ref(''),position=ref(0),pending=ref(false)
 const norm=(t:string)=>t.normalize('NFKC').toLowerCase().replace(/[^a-z0-9一-龥]/g,'')
 function aliases(r:any){
  const type=r.name.startsWith('StatTrak')?'暗金 计数器':r.name.startsWith('Souvenir')?'纪念品':'普通'
  return norm([r.name,r.title,r.cn||'',type].join(' '))
 }
 const matches=computed(()=>{
   const terms=query.value.trim().split(/\s+/).map(norm).filter(Boolean)
   if(!terms.length)return rows.value
   return rows.value.filter((r:any)=>{const key=aliases(r);return terms.every((t:string)=>key.includes(t))})
 })
 const historyRows=computed(()=>curve.value.filter((h:any)=>!badOnly.value||h[1]>=100).slice().reverse())
 const suggestions=computed(()=>matches.value.slice(0,8))
 function pick(r:any){if(!r)return;selected.value=r.name;query.value='';position.value=0}
 function move(delta:number){const n=suggestions.value.length;if(n)position.value=(position.value+delta+n)%n}
 watch(query,()=>position.value=0)
 const active=computed(()=>rows.value.find((r:any)=>r.name==selected.value)||valid.value[0]||rows.value[0])
 const need=computed(()=>Math.round(Number(game.value)*100)-Math.round(Number(wallet.value)*100))
 let cached='',lastPlan:any
 const result=computed(()=>{
  if(tab.value!==2||+wallet.value<0||+game.value<0)return null
  const key=JSON.stringify([mode.value,need.value,limit.value,drop.value,eligible.value.map((r:any)=>[r.name,r.cost,r.net,r.buy.sellCount,r.buy.platform,r.penalty,r.steam.updateTime])])
  if(key!==cached){lastPlan=plan(eligible.value,need.value,+limit.value,+drop.value);cached=key}
  return lastPlan
 })
 const countdown=computed(()=>Math.max(0,Math.ceil(start.value+65-now.value)))
 const busy=computed(()=>/同步日线|更新多/.test(status.value))
 const best=computed(()=>[...valid.value].sort((a:any,b:any)=>a.ratio-b.ratio)[0])
 const coverage=computed(()=>rows.value.filter(known).length)
 const next=computed(()=>Math.max(0,Math.ceil(start.value+65-now.value)))
 async function toggle(){try{auto.value=(await (await fetch('/auto/'+(!auto.value),{method:'POST'})).json()).auto}catch{status.value='设置失败'}}
 async function load(){
  try{const d=await (await fetch('/data')).json();auto.value=d.auto;rows.value=d.rows;delete d.rows;meta.value=d;updated.value=d.updated;status.value=d.status;start.value=d.start}
  catch{status.value='本地服务未连接'}
 }
 async function refresh(){status.value='更新多平台报价';try{await fetch('/refresh',{method:'POST'});setTimeout(load,4200)}catch{status.value='更新失败'}}
 watch(()=>active.value?.name,()=>badOnly.value=false)
 const book=computed(()=>checks.value[active.value?.name])
 async function verify(row:any=active.value){
  if(pending.value||!row?.name)return
  const name=row.name
  pending.value=true;lastName.value=name;err.value=''
  try{
   const res=await fetch('/book?'+new URLSearchParams({name}),{method:'POST'})
   const data=await res.json()
   if(data.error||data.name!==name){err.value=data.error||'返回品种不一致';return}
   now.value=Date.now()/1000
   if(!data.fx)err.value='钱包汇率不可用，保留原人民币报价'
   checks.value[name]=data
  }catch{err.value='核价失败，已保留上次报价'}
  finally{pending.value=false}
 }
 const complete=computed(()=>rows.value.filter((r:any)=>r.samples>=90).length)

 function detail(r:any){pick(r);tab.value=1;window.scrollTo(0,0)}
 let chart:any
 function plot(){
  chart?.dispose();chart=null
  const el=document.querySelector('#chart'),r=active.value
  if(!el||!r||!curve.value.length)return
  const today=Math.floor((Date.now()+28800000)/86400000)
  const byDate=new Map(curve.value.map((point:any)=>[point[0],point]))
  const points=Array.from({length:90},(_,i)=>{
   const day=new Date((today-97+i)*86400000).toISOString().slice(0,10)
   return byDate.get(day)||[day,null]
  })
  chart=echarts.init(el)
  chart.setOption({grid:{left:52,right:22,top:25,bottom:34},tooltip:{trigger:'axis',formatter:(a:any)=>{if(!a.length)return ''
   const [d,x,b,s]=points[a[0].dataIndex];if(x==null)return d+' 无配对报价';return d+' 买入 ¥'+b+'<br>七天后卖价 ¥'+s+'<br>挂刀比例 '+x+'%'}},
  xAxis:{type:'category',data:points.map((a:any)=>a[0].slice(5)),axisLabel:{color:'#81919e'},axisLine:{show:false},axisTick:{show:false}},
  yAxis:{type:'value',scale:true,axisLabel:{formatter:'{value}%',color:'#81919e'},splitLine:{lineStyle:{color:'#283745'}}},
  series:[{type:'line',showSymbol:false,lineStyle:{width:2},color:'#53e0bf',data:points.map((a:any)=>a[1]),areaStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'#39d9ac55'},{offset:1,color:'#39d9ac00'}])}}]})
 }
 let sequence=0
 watch([tab,()=>active.value?.name,()=>active.value?.buy.platform,()=>active.value?.samples,()=>active.value?.avg],async()=>{
  const id=++sequence,r=active.value
  if(tab.value!==1||!r){chart?.dispose();chart=null;return}
  loading.value=true;curve.value=[]
  try{
   const h=await(await fetch('/history?'+new URLSearchParams({name:r.name,platform:r.buy.platform}))).json()
   if(id===sequence)curve.value=h
  }finally{if(id===sequence){loading.value=false;nextTick(plot)}}
 })
 onMounted(()=>{load();window.addEventListener('resize',()=>chart?.resize());setInterval(()=>{now.value=Date.now()/1000;if(busy.value)load()},3000);setInterval(()=>{if(!busy.value&&!document.hidden)load()},30000)})
 const ledger=useJournal(tab,raw,plat)
 function alertAtTarget(r:any){
  const target=advice(r).cap
  if(!target)return
  ledger.startEntry('alert',r)
  ledger.form.value.metric='cost'
  ledger.form.value.value=target/100
 }
 return {viewer,previewName,preview,product,hasPic,enlarge,unavailable,buyLink,...ledger,adviceFilter,advice,signalTotal,changePct,alertAtTarget,proceeds,targetPct,target,pct,maxMiss,saved,star,favOnly,fillCalc,storageWarning,badOnly,historyRows,exitDay,checks,lastName,last,err,mode,costInput,saleInput,calc,ratioLabel,usd,query,position,matches,suggestions,pick,move,verify,book,pending,complete,age,health,stamp,steamLink,onlyReady,reason,strict,meta,page,pages,visible,defaults,curve,loading,excluded,gunOnly,minPrice,maxPrice,minSold,maxVol,auto,balanced,score,known,pool,eligible,coverage,next,toggle,all,preset,
 tab,rows,active,selected,list,kind,search,sort,detail,status,updated,start,valid,fresh,best,refresh,countdown,busy,good,ago,plat,money,game,wallet,limit,drop,need,result}
}}).mount('#app')
