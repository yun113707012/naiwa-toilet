# pip install firebase-admin
import argparse, csv, json
from datetime import datetime, timezone
from pathlib import Path
import firebase_admin
from firebase_admin import credentials, firestore
p=argparse.ArgumentParser();p.add_argument('key',help='Local service account JSON (never upload)');a=p.parse_args()
app=firebase_admin.initialize_app(credentials.Certificate(a.key),{'projectId':'naiwa-toilet'})
if app.credential.project_id!='naiwa-toilet': raise SystemExit('Wrong project key')
db=firestore.client(); agg={}; people=set(); floors={}; fb={k:[0]*5 for k in ('after_rating','after_tarot')}; raw={}
for name in ('ratings','feedback'):
    raw[name]=[d.to_dict() for d in db.collection(name).stream(timeout=120)]
for d in raw['ratings']:
    uid,t,k,n=(d.get(x) for x in ('uid','toilet','dimension','score'))
    if not isinstance(uid,str) or t not in [f'b{i:02}' for i in range(1,13)] or k not in ('clean','smell','space','facility') or type(n)!=int or not 1<=n<=5: continue
    people.add(uid); floors.setdefault(t,set()).add(uid); v=agg.setdefault(t,{}).setdefault(k,{'sum':0,'count':0});v['sum']+=n;v['count']+=1
for t in agg: agg[t]['n']=len(floors[t])
for d in raw['feedback']:
    k,n=d.get('source'),d.get('score')
    if k in fb and type(n)==int and 1<=n<=5: fb[k][n-1]+=1
out=Path.cwd(); private=out/'private_backup';private.mkdir(exist_ok=True)
for name,rows in raw.items():
    fields=['uid','toilet','dimension','score','updatedAt'] if name=='ratings' else ['uid','source','score','updatedAt']
    with (private/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
x={'version':1,'updatedAt':datetime.now(timezone.utc).isoformat(),'agg':agg,'voters':len(people),'feedback':fb}
(out/'stats.json').write_text(json.dumps(x,ensure_ascii=False),encoding='utf-8');print('stats.json ready; private_backup contains CSV. Upload only stats.json.')
