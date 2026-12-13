const fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),calc=require('./engine.js')
const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8')
const samples=JSON.parse(html.match(/const samples=(.*);/)[1])
const {review}=require('./review.js')
let i=0,total=0
for(const [raw,d,o] of samples){
 const [header,...r]=raw.replaceAll('"','').split('\n').map(s=>s.split(','))
 let P=[],N=[]
 for(const row of r)(row[header.indexOf(o)]==='1'?P:N).push(row.slice(0,d.length).join(''))
 const name=['case1','case2','ABE','AB','crossed'][i++],z=calc({P,N,d})
 const [cols,...rows]=fs.readFileSync(path.join(__dirname,'../replication/output/'+name+'.csv'),'utf8').trim().split(/\r?\n/).map(x=>x.split(','))
 assert.equal(rows.length,z.rows.length)
 for(let j=0;j<rows.length;j++){
  let a=z.rows[j];total++
  for(const [k,key] of cols.entries()){
   if(key==='pairs')continue
   const n=rows[j][k]
   if(['SE','S3'].includes(key)&&n!=='NA')assert.ok(Math.abs(Number(n)-Number(a[key]))<0.00000051)
   else assert.equal(String(a[key]),n)
  }
 }
 // Independent check against explicit differences of the selected admission sets.
 const choices=z.complex.flatMap(c=>z.parsimonious.map(s=>review({P,d},z,c,s)))
 assert.equal(BigInt(choices.length),z.K)
 for(const x of choices){
  const missed=Object.keys(x.admitted).reduce((a,r)=>a+choices.filter(y=>!(r in y.admitted)).length,0)
  assert.equal(x.omissions,BigInt(missed))
  assert.equal(x.L_sel,z.K===1n?'NA':Number((missed/(choices.length-1)).toFixed(6)))
 }
 for(const r of z.rows)assert.equal(BigInt(choices.filter(x=>r.row in x.admitted).length),r.E)
 if(name==='case1'){
  assert.equal(choices[0].L_sel,3.5)
  assert.equal(choices[0].admitted['1101011'],12n)
  assert.equal(choices[0].admitted['1101111'],12n)
 }
 if(name==='AB')assert.deepEqual(choices.map(x=>x.L_sel).sort(),[0,1])
 console.log(name,z.h,z.m,z.n,z.delta,z.num,z.T)
}
assert.throws(()=>calc({P:['00'],N:['00'],d:'11'}))
assert.equal(calc({P:['11'],N:[],d:'00'}).reachable,3)
assert.equal(calc({P:['00'],N:[],d:'--'}).reachable,0)
console.log(total,'rows matched')

