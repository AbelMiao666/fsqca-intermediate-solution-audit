'use strict';
// All computations use the order of the selected condition columns.
function calculate({P,N,d}){
 const fail=m=>{throw Error(m)},q=d.length;
 if(!/^[01-]{1,9}$/.test(d))fail('Use 1, 0 or - for each of 1–9 conditions.');
 if(!P.length||P.length>14)fail('This interface accepts 1–14 positive rows.');
 const obs=P.concat(N);
 if(obs.some(x=>x.length!==q||/[^01]/.test(x))||new Set(obs).size!==obs.length)fail('Check binary values and duplicate rows.');
 const U=Array.from({length:2**q},(_,i)=>i.toString(2).padStart(q,'0')),R=U.filter(r=>!obs.includes(r));
 const fits=(r,t)=>[...t].every((c,i)=>c==='-'||r[i]===c);
 const sources=r=>P.reduce((m,x,i)=>m|(+[...x].every((b,j)=>b===r[j]||r[j]===d[j])<<i),0);
 const D=R.filter(sources),up=D.map(sources),full=(1<<P.length)-1;
 function primes(forbid){
  const valid=new Map();
  for(let x of P)for(let a=0;a<2**q;a++){
   const t=[...x].map((b,j)=>a>>j&1?b:'-').join('');
   if(!valid.has(t))valid.set(t,!forbid.some(y=>fits(y,t)));
  }
  return [...valid].filter(([t,ok])=>ok&&[...t].every((b,i)=>b==='-'||!valid.get(t.slice(0,i)+'-'+t.slice(i+1)))).map(([t])=>({t,a:P.reduce((v,r,i)=>v|(+fits(r,t)<<i),0)}));
 }
 const J=primes(N.concat(R)),I=primes(N);
 // Enumerate only optimal complex covers via an exact cost-to-go recurrence.
 const memo=new Map(),C=[];
 function best(i,left){
  if(!left)return 0;if(i===J.length)return 999;
  const key=i*65536+left;
  if(!memo.has(key))memo.set(key,Math.min(best(i+1,left),1+best(i+1,left&~J[i].a)));
  return memo.get(key)
 }
 function walk(i,left,S){
  if(!left){C.push(S);if(C.length>512)fail('More than 512 complex covers. Use Python.');return}
  const v=best(i,left);
  if(best(i+1,left)===v)walk(i+1,left,S);
  if(best(i+1,left&~J[i].a)+1===v)walk(i+1,left&~J[i].a,[...S,J[i]])
 }
 walk(0,full,[]);
 const width=BigInt(I.length+1),lane=(1n<<width)-1n;
 let unit=0n;for(let r of D)unit=(unit<<width)|1n;
 const pack=fn=>{let v=0n;for(let i=D.length-1;i>=0;i--)v=(v<<width)|(fn(i)?lane:0n);return v};
 for(let s of I){s.hit=D.map(r=>fits(r,s.t));s.v=pack(j=>!s.hit[j])}
 const totals=D.map(()=>[0n,0n,0n]);let n,tau,vis=0;
 for(let c of C){
  let T=new Map([[0,[0,1n,unit,unit]]]);
  for(let s of I){
   const inside=c.reduce((v,t)=>v|((t.a&s.a)===t.a?t.a:0),0);
   const mask=pack(j=>!s.hit[j]||!(up[j]&inside)),next=new Map(T);
   vis+=T.size;
   if(vis>3000000||T.size*(D.length+1)*(I.length+1)>100000000)fail('Chart exceeds the browser budget. No partial output. Reduce the input or use Python.');
   for(let [u,[cost,k,x,y]] of T){
    const w=u|s.a;if(w===u)continue;
    const old=next.get(w);
    if(!old||old[0]>cost+1)next.set(w,[cost+1,k,x&mask,y&s.v]);
    else if(old[0]===cost+1)next.set(w,[cost+1,old[1]+k,old[2]+(x&mask),old[3]+(y&s.v)]);
   }
   T=next
  }
  let [t,k,x,y]=T.get(full);if(n!==undefined&&n!==k)fail('Inconsistent cover counts');
  n=k;tau=t;
  for(let a of totals){const i=x&lane,j=y&lane;a[0]+=k-i;a[1]+=i-j;a[2]+=j;x>>=width;y>>=width}
 }
 const K=BigInt(C.length)*n,T=K*(K-1n)/2n;
 const fmt=(x,t)=>t?(Number((x*1000000n+t/2n)/t)/1e6).toString():'NA';
 let num=0n,delta=0,always=0;
 const rows=R.map(row=>{
  const j=D.indexOf(row),[E,A,B]=j<0?[0n,0n,0n]:totals[j],a=E*(K-E),b=a+A*B;
  if(j>=0&&E+A+B!==K)fail('Partition failure');
  if(a)delta++;if(E===K)always++;num+=a;
  return {row,status:j<0?'Unreachable':E===K?'Always admitted':E?'Sensitive':A&&B?'Exclusion varies':'Always excluded',E,A,B,unreachable:j<0?K:0n,share:j<0?'NA':fmt(E,K),diffE:j<0?'NA':a,diff3:j<0?'NA':b,SE:j<0?'NA':fmt(a,T),S3:j<0?'NA':fmt(b,T)}
 });
 return {parsimonious:coverChoices(I,full,n),rows,conditions:q,positive:P.length,negative:N.length,reachable:D.length,always,delta,h:I.length,tau,m:C.length,n,K,T,num,distance:fmt(num,T),PIs:I.map(s=>s.t),complex:C.map(c=>c.map(s=>s.t).sort()).sort(coverOrder)}
}
if(typeof module!=='undefined'){var {coverChoices,coverOrder}=require('./review.js');module.exports=calculate;}
else self.onmessage=e=>{try{self.postMessage({result:calculate(e.data)})}catch(err){self.postMessage({error:err.message})}}

