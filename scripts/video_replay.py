from time_aware_study import make,priority_action,quality_errors,ROOT
from pathlib import Path
import torch,zipfile,io,json,csv,shutil,concurrent.futures as cf
from torch.nn.functional import linear
src=next(ROOT.parent.glob('SUMO_P9*'))/'results/formal_compact'
out=ROOT/'results/video'
cfg=json.loads((src/'protocol.json').read_text())['config']
def run(row):
 n=row['scenario']; seed=int(row['traffic_seed']); name=row['method']
 if row['model_seed']:
  name+='-'+row['model_seed']
  z=zipfile.ZipFile(src/'models'/name/'best.zip')
  w=torch.load(io.BytesIO(z.read('policy.pth')),map_location='cpu',weights_only=True)
  def act(obs):
   x=torch.tensor(obs).reshape(1,-1)
   for i in (0,2,4):
    d=name.startswith('DQN')
    p='q_net.q_net.'+str(i) if d else ('mlp_extractor.policy_net.'+str(i) if i<4 else 'action_net')
    x=linear(x,w[p+'.weight'],w[p+'.bias'])
    if i<4:x=x.relu() if d else x.tanh()
   return x.argmax().item()
 target=out/(n+'_'+name);target.mkdir(exist_ok=True)
 e=make(src,cfg,n);e.record_trace=True
 try:
  obs,_=e.reset(seed=seed)
  for i in range(540):
   obs,_,done,trunc,info=e.step(act(obs) if row['model_seed'] else priority_action(e))
  for f in ['trace.xml.gz','gate.net.xml','signal_trace.csv','gate.rou.xml']:
   shutil.copy(e.directory/f,target/f)
  diff={k:[row[k],info[k]] for k in row if k in info and k!='route_sha256' and isinstance(info[k],(float,int)) and abs(float(row[k])-info[k])>1e-6}
  report=dict(info,match=not diff and row['route_sha256']==info['route_sha256'],diff=diff,errors=quality_errors(info))
  (target/'info.json').write_text(json.dumps(report,indent=2))
  print(n,name,report['match'],diff,report['errors'],flush=True)
 finally:e.close()
if __name__=='__main__':
 rows=[r for r in csv.DictReader(open(src/'test.csv')) if r['traffic_seed']=='2001']
 torch.set_num_threads(1)
 with cf.ProcessPoolExecutor(5) as pool:list(pool.map(run,rows))
