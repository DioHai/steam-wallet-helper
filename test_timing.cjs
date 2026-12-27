const fs=require('fs'),vm=require('vm'),assert=require('assert/strict')
const ctx={Vue:{createApp:()=>({mount(){}})}}
vm.runInNewContext(fs.readFileSync('public/app.js','utf8'),ctx)
const now=1700000000
const sample={name:'test',steam:{updateTime:now},buy:{updateTime:now},cost:790,net:1000,ratio:79,vol:3,missRate:5,samples:90,soldAt:now,sold:80,avg:84,
 windows:[7,30,90].map(count=>({count,mid:900,midRatio:86,qPrice:850,qRatio:80,lag:1,steam:1150}))}
const signal=x=>ctx.timingSignal({...sample,...x},now)
assert.equal(signal({}).cap,800)
assert.equal(signal({cost:800,ratio:80}).label,'可考虑')
assert.equal(signal({cost:801,ratio:80.1}).label,'再观察')
assert.equal(signal({cost:950,ratio:95}).label,'等降价')
assert.equal(signal({buy:{updateTime:now-901}}).label,'待核价')
assert.equal(signal({steam:{updateTime:now-3601}}).cap,0)
assert.equal(signal({sold:19}).label,'谨慎')
assert.equal(signal({missRate:21}).label,'谨慎')
assert.equal(signal({windows:[]}).label,'数据不足')
assert.equal(signal({windows:sample.windows.map(w=>({...w,lag:3}))}).cap,0)
assert.equal(signal({net:2000,ratio:39.5}).cap,800)
assert.equal(signal({windows:sample.windows.map(w=>({...w,steam:w.count===7?990:1150}))}).label,'谨慎')
console.log('Timing thresholds and conservative sale cap passed')
