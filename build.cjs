const fs=require('fs'),ts=require('typescript')
fs.copyFileSync('node_modules/vue/dist/vue.global.prod.js','public/vue.js')
fs.copyFileSync('node_modules/echarts/dist/echarts.min.js','public/echarts.js')
const out=ts.transpileModule(fs.readFileSync('app.ts','utf8')+'\n'+fs.readFileSync('ledger.ts','utf8')+'\n'+fs.readFileSync('timing.ts','utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2020},reportDiagnostics:true})
if(out.diagnostics.length)throw new Error('TypeScript syntax error')
fs.writeFileSync('public/app.js',out.outputText)
const vm=require('vm'),ctx={Vue:{createApp:()=>({mount(){}})}}
vm.runInNewContext(out.outputText,ctx)
for(let n=1;n<150;n++){
 const rows=[{name:'a',net:17,cost:13,buy:{sellCount:8}},{name:'b',net:24,cost:19,buy:{sellCount:8}}]
 let best=Infinity
 for(let a=0;a<=5;a++)for(let b=0;b<=5;b++)if(a*16+b*22>=n&&a*13+b*19<=n)best=Math.min(best,a*13+b*19)
 if((ctx.plan(rows,n,5,5)?.cost??Infinity)!==best)throw Error('plan '+n)
}
console.log('149 passed')
