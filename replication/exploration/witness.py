from pathlib import Path
import sys,itertools

import core
def witness(pos,neg):
 conv=lambda a:{tuple(map(int,x)) for x in a.split()}
 P,N=conv(pos),conv(neg)
 q=len(next(iter(P)));U=set(itertools.product((0,1),repeat=q));R=U-P-N
 d=[1]*q
 D=core.up_closure(P,U,d)&R
 assert not core.up_closure(P,U,d)&N
 rows=lambda s:' '.join(sorted(map(core.bitstr,s)))
 terms=lambda s:' '.join(sorted(map(core.term_to_pattern,s)))
 print('P',pos,'N',neg,'D',rows(D))
 for c in core.minimize_tied_covers(P,set(),U):
  for s in core.minimize_tied_covers(P,R,U):
   E=core.compute_E(c,s,P,R,U,d);B=core.gamma_cover(s,U)&D
   print('C',terms(c),'S',terms(s),'E',rows(E),'A',rows(B-E),'B',rows(D-B))
for neg in ('000','100'):witness('001 011 110',neg)
witness('01111 10001 10100 11001 11100','00001 00010 00011 00101 00110 00111 01001 01010 01110 10010 11010')
