// Price units are integer fen. Hold risk uses completed seven-day exits only.
function timingSignal(r:any, now:number){
 const result=(label:string,why:string,rank:number,cap=0,rate=0)=>({label,why,rank,cap,rate})
 const fresh=(v:any,seconds:number)=>v?.updateTime>0&&now>=v.updateTime&&now-v.updateTime<=seconds
 if(!fresh(r.steam,3600)||!fresh(r.buy,900))
  return result('待核价',!fresh(r.steam,3600)?'Steam 卖价超时，先核对在售价':'买入平台报价超时，先确认库存和单价',4)
 const w=r.windows
 if(!w||w.length!==3||w.some((v:any,i:number)=>v.count<[5,21,63][i]||v.lag>2)||r.samples<20||r.vol==null||r.missRate==null)
  return result('数据不足','有效配对不足或最近两天缺少行情',5)
 if(r.sold==null||!fresh({updateTime:r.soldAt},172800))return result('数据不足','缺少有效的 Steam 成交量',5)
 const [week,month,season]=w
 const rate=Math.min(85,week.midRatio,month.qRatio,season.midRatio)
 const normalNet=Math.min(r.net,proceeds(week.steam))
 const cap=Math.min(week.mid,month.qPrice,season.mid,Math.floor(normalNet*Math.round(rate*100)/10000))
 if(r.name.includes('Case Hardened'))return result('需复核','特殊图案溢价无法从统一报价判断',3)
 if(r.sold<20)return result('谨慎','24 小时成交不足 20 件，出售可能较慢',3)
 if(r.vol>8)return result('谨慎','日波动率超过 8%，持有期间价格风险较高',3)
 if(r.missRate>20||r.avg>=100)return result('谨慎','七天回测未省钱占比超过 20% 或均值不省钱',3)
 if(week.steam<month.steam*0.9)return result('谨慎','Steam 近 7 天中位价较 30 天低逾 10%',3)
 if(cap<1)return result('需复核','价格过低，请核对最低手续费',3)
 if(r.cost<=cap)return result('可考虑','买价和比例均在近期低位，按近 7 天常态卖价仍达标',0,cap,rate)
 if(r.cost>r.net||r.ratio>=100)return result('等降价','按当前报价无法节省现金',2,cap,rate)
 if(r.cost>month.mid||r.ratio>month.midRatio)return result('等降价','买价或挂刀比例高于近 30 天中位数',2,cap,rate)
 return result('再观察','已低于或持平月中位数，尚未达到参考买价',1,cap,rate)
}
