// Keep paths on each chart separately. Never form the Cartesian product.
function coverOrder(a,b){
 const length=c=>c.join('').replaceAll('-','').length;
 return length(a)-length(b)||a.join().localeCompare(b.join(),'en');
}
function coverChoices(I,full,n){
 // Prefix states store minimum size, fewest literals and linked take branches.
 const many=n>512n;
 let states=new Map([[0,[0,0,null]]]);
 for(const {a,t} of I){
  const next=new Map(states), cost=t.replaceAll('-','').length;
  for(const [mask,[size,lits,parent]] of states){
   const key=mask|a, old=next.get(key);
   if(key===mask||old&&old[0]<size+1)continue;
   const tie=old&&old[0]===size+1;
   if(many&&tie&&old[1]<=lits+cost)continue;
   next.set(key,[size+1,tie?Math.min(old[1],lits+cost):lits+cost,
                 {t,parent,other:tie&&!many?old[2]:null}]);
  }
  states=next;
 }
 const covers=[];
 function visit(node,path){
  if(!node){covers.push(path.slice().sort());return}
  for(let link=node;link;link=link.other)visit(link.parent,[...path,link.t]);
 }
 visit(states.get(full)[2],[]);
 if(!many&&BigInt(covers.length)!==n)throw Error('Cover count mismatch');
 return covers.sort(coverOrder);
}
function review(config,result,C,S){
 const fits=(x,t)=>[...t].every((b,i)=>b==='-'||b===x[i]);
 if(S.length!==result.tau||new Set(S).size!==S.length||
    !S.every(t=>result.PIs.includes(t))||!config.P.every(p=>S.some(t=>fits(p,t))))
  throw Error('Choose a minimum cover of '+result.tau+' distinct PIs covering all positive rows.');
 // A target needs an absorbing PI and a reachable source in the same complex term.
 const sources=C.map(c=>[config.P.filter(p=>fits(p,c)),S.filter(s=>fits(c,s))]);
 const admitted={}, alternatives=result.K-1n;
 let omissions=0n;
 for(const r of result.rows){
  if(!r.unreachable&&sources.some(([ps,ss])=>ss.some(s=>fits(r.row,s))&&
   ps.some(p=>[...p].every((b,i)=>b===r.row[i]||config.d[i]===r.row[i])))){
   admitted[r.row]=result.K-r.E;
   omissions+=admitted[r.row];
  }
 }
 return {complex:C,parsimonious:S,admitted,omissions,alternatives,
  L_sel:alternatives?Number((omissions*1000000n+alternatives/2n)/alternatives)/1e6:'NA'};
}
if(typeof module!=='undefined')module.exports={review,coverChoices,coverOrder};
