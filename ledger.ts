function tradeStats(t:any,now:number){
 const sold=t.sales.reduce((n:number,s:any)=>n+s.qty,0)
 const amount=t.sales.reduce((n:number,s:any)=>n+s.amount,0)
 const left=t.qty-sold,cost=sold*t.unit
 return {...t,sold,amount,left,cost,profit:amount-cost,open:left*t.unit,
  state:!left?'已售完':now<t.unlock?'锁定中':'待出售'}
}
function remainingText(end:number,now:number){
 const s=Math.max(0,Math.ceil(end-now))
 if(!s)return '预计已解锁'
 return (s>=86400?Math.floor(s/86400)+' 天 ':'')+[Math.floor(s/3600)%24,Math.floor(s/60)%60,s%60].map(v=>String(v).padStart(2,'0')).join(':')
}
function localMinute(sec:number){
 const d=new Date(sec*1000)
 return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16)
}
function useJournal(tab:any,raw:any,plat:any){
 const journal=ref({trades:[],alerts:[],events:[],desktop:false})
 const clock=ref(Date.now()/1000),pendingSave=ref(false),journalError=ref(''),note=ref(''),form=ref(null)
 const filterState=ref('全部'),itemQuery=ref('')
 const labels:any={cost:'买入单价 ≤',ratio:'挂刀比例 ≤',steam:'Steam 在售价 ≥'}
 let serial=0
 const index=computed(()=>new Map(raw.value.map((r:any)=>[r.name,r])))
 const title=(name:string)=>index.value.get(name)?.title||name
 const choices=computed(()=>{
  const keys=itemQuery.value.trim().toLowerCase().split(/\s+/)
  return raw.value.filter((r:any)=>keys.every((k:string)=>(r.name+' '+r.title+' '+(r.cn||'')).toLowerCase().includes(k))).slice(0,40)
 })
 const unread=computed(()=>journal.value.events.filter((e:any)=>!e.read))
 const batches=computed(()=>journal.value.trades.map((t:any)=>tradeStats(t,clock.value)).sort((a:any,b:any)=>Number(!a.left)-Number(!b.left)||a.unlock-b.unlock))
 const filteredTrades=computed(()=>batches.value.filter((t:any)=>filterState.value==='全部'||t.state===filterState.value))
 const totals=computed(()=>batches.value.reduce((a:any,t:any)=>{
  for(const k of ['open','amount','profit','cost','left'])a[k]+=t[k]
  if(t.state==='待出售')a.ready+=t.left
  return a
 },{open:0,amount:0,profit:0,cost:0,left:0,ready:0}))
 async function sync(cmd?:any){
  if(pendingSave.value)return false
  const id=++serial
  if(cmd)pendingSave.value=true
  try{
   const res=await fetch('/journal',cmd?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(cmd)}:{})
   const data=await res.json()
   if(!res.ok)throw Error(data.detail||'操作失败')
   if(id===serial){journal.value=data;journalError.value=''}
   return true
  }catch(e:any){if(id===serial)journalError.value=e.message||'本机记录读取失败';return false}
  finally{if(cmd)pendingSave.value=false}
 }
 function startEntry(op:string,row?:any,old?:any,count=1){
  const now=Date.now()/1000
  const r=row||index.value.get(old?.name)
  itemQuery.value='';journalError.value='';note.value=''
  form.value={op,id:old?.id,name:old?.name||r?.name||'',qty:op==='sell'?old.left:old?.qty||count,
   unit:old?.unit?old.unit/100:r?r.cost/100:'',platform:old?.platform||(r?plat(r.buy.platform):''),
   bought:localMinute(old?.bought||now),unlock:localMinute(old?.unlock||now+604800),
   time:localMinute(now),amount:'',metric:old?.metric||'ratio',value:old?old.value/100:80}
  tab.value=op==='alert'?3:4
  window.scrollTo(0,0)
 }
 function selectItem(r:any){
  form.value.name=r.name;itemQuery.value=''
  if(form.value.op==='trade'){form.value.unit=r.cost/100;form.value.platform=plat(r.buy.platform)}
 }
 const toSeconds=(s:string)=>Math.floor(new Date(s).getTime()/1000)
 function resetUnlock(){
  if(form.value?.bought)form.value.unlock=localMinute(toSeconds(form.value.bought)+604800)
 }
 async function saveEntry(){
  const f=form.value
  if(!f?.name){journalError.value='请先选择饰品';return}
  const cmd:any={op:f.op,name:f.name,id:f.id}
  if(f.op==='alert')Object.assign(cmd,{metric:f.metric,value:Math.round(f.value*100)})
  if(f.op==='trade')Object.assign(cmd,{qty:+f.qty,unit:Math.round(f.unit*100),bought:toSeconds(f.bought),unlock:toSeconds(f.unlock),platform:f.platform.trim()})
  if(f.op==='sell')Object.assign(cmd,{qty:+f.qty,amount:Math.round(f.amount*100),time:toSeconds(f.time)})
  if(await sync(cmd)){form.value=null;filterState.value='全部';note.value=f.op==='alert'?'提醒已保存，约 15 秒内检查一次。':'已保存到本机。'}
 }
 async function journalAction(op:string,item?:any){
  const cmd:any={op,id:item?.id}
  if(op==='read')cmd.ids=unread.value.map((e:any)=>e.id)
  if(op==='desktop')cmd.value=!journal.value.desktop
  if(op==='undoSale')cmd.sale=item.sales.at(-1)
  if(['deleteTrade','deleteAlert','undoSale'].includes(op)&&!confirm(op==='undoSale'?'确认撤销最后一笔卖出？':op==='deleteTrade'?'确认删除本批次及全部卖出记录？':'确认删除这条提醒？'))return
  if(await sync(cmd)){note.value='';if(item&&form.value?.id===item.id)form.value=null}
 }
 function liveValue(a:any){
  const r:any=index.value.get(a.name)
  if(!r)return '等待行情'
  const age=(v:any)=>clock.value-v.updateTime
  if(a.metric!=='cost'&&!(age(r.steam)>=0&&age(r.steam)<=3600))return '等待 Steam 新报价'
  if(a.metric!=='steam'&&!(age(r.buy)>=0&&age(r.buy)<=900))return '等待买入新报价'
  return a.metric==='ratio'?r.ratio.toFixed(2)+'%':a.metric==='cost'?money(r.cost):money(Math.round(r.steam.sellPrice*100))
 }
 watch(tab,()=>{if(form.value&&tab.value!==(form.value.op==='alert'?3:4))form.value=null;note.value=''})
 onMounted(()=>{sync();setInterval(()=>{clock.value=Date.now()/1000},1000);setInterval(()=>{if(!document.hidden)sync()},15000)
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)sync()})})
 return {journal,clock,pendingSave,journalError,note,form,filterState,itemQuery,labels,title,choices,unread,batches,filteredTrades,totals,startEntry,selectItem,resetUnlock,saveEntry,journalAction,liveValue,remainingText}
}
