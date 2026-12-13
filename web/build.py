from pathlib import Path
import json
root=Path(__file__).resolve().parent
rep=root.parent/'replication'
samples=[[(rep/'inputs'/f'case{i}_true_table.csv').read_text(encoding='utf-8-sig').strip(),d,y] for i,d,y in [(1,'111111-','Y'),(2,'11111','SURV')]]
for P,N in [('100 111','001 110'),('000 001 010 011 110','101'),('0000 0010 0011 0100 1100 1111','0110 0111 1001 1101')]:
 q=len(P.split()[0])
 samples.append([','.join('ABCD'[:q])+',Y\n'+'\n'.join(','.join(x)+','+v for a,v in [(P,'1'),(N,'0')] for x in a.split()),'1'*q,'Y'])
review=(root/'review.js').read_text(encoding='utf8')
s=(root/'interface.html').read_text(encoding='utf-8-sig').replace('SAMPLES_DATA',json.dumps(samples)).replace('REVIEW_TEXT',review).replace('ENGINE_TEXT',review+'\n'+(root/'engine.js').read_text(encoding='utf-8-sig'))
(root.parent/'index.html').write_text(s,encoding='utf8')
