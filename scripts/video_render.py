from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg as ff, csv, math, gzip,json,subprocess,sys
from xml.etree import ElementTree as ET
from functools import lru_cache
root=Path(__file__).resolve().parents[1]
out=root/'results/video'
src=next(root.parent.glob('SUMO_P9*'))/'results/formal_compact'
ink='#f4f8fc';muted='#acc1d6';cyan='#59e4cd';pink='#ff877b';gold='#ffd069'
@lru_cache(None)
def font(sz):
 return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',sz,index=3)
def label(d,x,y,s,size,color=ink,anchor='lm'):
 d.text((x,y),s,font=font(size),fill=color,anchor=anchor)
def xy(x,y):return round(226+(float(x)-110)*5.35),round(215+(43-float(y))*5.35)
def shape(e):return [xy(*a.split(',')) for a in e.get('shape').split()]
def mapbase(net):
 im=Image.new('RGB',(452,430),'#183734');d=ImageDraw.Draw(im)
 for x in range(0,452,24):
  for y in range(0,430,24):d.point((x,y),'#32584c')
 lanes=[e for e in net.findall('edge/lane') if not e.get('id').startswith(':')]
 for pad in (3,0):
  for e in lanes:
   pts=shape(e);w=round(float(e.get('width','3.2'))*5.35)
   d.line(pts,'#677b83' if pad else '#506369' if e.get('allow')=='pedestrian' else '#303d4c',w+pad,joint='curve')
 d.polygon(shape(net.find("junction[@id='gate']")),'#303d4c')
 for e in net.findall("edge[@function='crossing']/lane"):
  a=shape(e)
  for (x,y),(u,v) in zip(a,a[1:]):
   n=max(1,round(math.hypot(u-x,v-y)/6))
   for i in range(n):
    t=(i+.5)/n;cx=x+(u-x)*t;cy=y+(v-y)*t
    dx=(v-y)/n;dy=(x-u)/n
    d.line((cx-dx,cy-dy,cx+dx,cy+dy),'#93a4ac',3)
 label(d,17,23,'N ↑',16);label(d,16,397,'P  停車場',14,muted)
 return im
def read(path):
 info=json.loads((path/'info.json').read_text())
 assert info['match'] and not info['errors']
 signals=[r['actual_tls'] for r in csv.DictReader(open(path/'signal_trace.csv'))]
 frames=[]
 for _,e in ET.iterparse(gzip.open(path/'trace.xml.gz')):
  if e.tag!='timestep':continue
  pts=[]
  for v in e:
   x,y=xy(v.get('x'),v.get('y'))
   if -30<x<482 and -30<y<460:
    pts.append((x,y,v.get('type'),math.radians(float(v.get('angle')))))
  frames.append(pts);e.clear()
 assert len(frames)==len(signals)==13500
 return info,signals,frames
def render(scene,seed,clip=False):
 morning=scene=='morning'
 names=['priority_actuated','DQN-'+seed[:2],'PPO-'+seed[-2:]]
 paths=[out/(scene+'_'+n) for n in names]
 data=[read(p) for p in paths]
 net=ET.parse(paths[0]/'gate.net.xml')
 lights=[]
 for c in net.findall("connection[@tl='gate']"):
  if c.get('from') in ('N_in','S_in','E_in','W_in') and c.get('to')[0]==dict(N='S',S='N',E='W',W='E')[c.get('from')[0]] and c.get('fromLane')=='2':
   lights.append((int(c.get('linkIndex')),shape(net.find("edge/lane[@id='"+c.get('from')+"_2']"))[-1]))
 assert len(lights)==4
 base=mapbase(net)
 screen=Image.new('RGB',(1440,810),'#0c1522');d=ImageDraw.Draw(screen)
 label(d,28,30,'NCHU    /    SUMO  1.29      •      興大路 × 學府路      /      合成交通需求      /      測試種子 2001',17,muted)
 label(d,28,78,'上午  ·  機車優先' if morning else '中午  ·  行人優先',36)
 for i,(s,c) in enumerate([('汽車','#82caff'),('機車',gold),('行人',pink)]):
  x=476+108*i;d.ellipse((x,72,x+13,85),c);label(d,x+22,78,s,19)
 label(d,830,78,'路口圓燈為直行主車道',16,muted)
 for j,(name,(info,_,_)) in enumerate(zip(names,data)):
  x=24+470*j;col=[muted,cyan,'#c6abff'][j]
  d.rounded_rectangle((x,120,x+452,748),13,'#192638')
  label(d,x+14,149,'感應式基準' if j==0 else name,25,col)
  if j:
   ep=json.loads((src/'models'/name/'selection.json').read_text())['episode']
   label(d,x+437,150,'最佳驗證模型   EP '+str(ep),16,muted,'rm')
  label(d,x+14,628,'本回合結果   /   45 分鐘',15,muted)
  for i,(title,key) in enumerate([('延滯  s','average_delay_s'),('機車等待  s' if morning else '行人等待  s','priority_wait_s'),('切換次數','phase_switches'),('綜合成本','composite_cost')]):
   xx=x+14+110*i;label(d,xx,664,title,16,muted)
   label(d,xx,706,format(info[key],'.0f' if i==2 else '.2f'),26,col if i==3 else ink)
 label(d,25,780,'SUMO 軌跡重播    /    路口局部視野    •    路網資料 © OpenStreetMap contributors',16,muted)
 if clip:
  counts=[sum(len(f[i]) for _,_,f in data) for i in range(9000)]
  start=max(range(300,8400,25),key=lambda i:sum(counts[i:i+450]))
  times=range(start,start+450);fps=15;speed='3×  精華'
 else:
  times=range(0,13500,5);fps=20;speed='20×  全程'
 label(d,1412,779,speed,19,cyan,'rm')
 stem=scene+('_highlight' if clip else '_'+seed)
 proc=subprocess.Popen([ff.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1440x810','-r',str(fps),'-i','-','-c:v','libx264','-threads','2','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out/(stem+'.mp4'))],stdin=subprocess.PIPE)
 for tick in times:
  im=screen.copy();d=ImageDraw.Draw(im)
  minute,sec=divmod(tick//5,60)
  label(d,1412,76,('%02d:%02d:%02d'%(8 if morning else 12,minute,sec)),36,ink,'rm')
  d.rectangle((25,112,25+1389*tick/13500,115),cyan)
  for j,(_,signals,frames) in enumerate(data):
   m=base.copy();p=ImageDraw.Draw(m)
   for x,y,t,a in frames[tick]:
    if t=='DEFAULT_PEDTYPE':
     p.ellipse((x-4,y-4,x+4,y+4),pink,'#501f2c');continue
    car=t=='car';l,b=(25,5) if car else (12,3)
    si,co=math.sin(a),math.cos(a)
    def body(lo,hi,w,col):
     p.polygon([(x-u*si+v*co,y+u*co+v*si) for u,v in [(lo,w),(hi,w),(hi,-w),(lo,-w)]],col)
    body(-1,l+1,b+1,'#101827');body(0,l,b,'#82caff' if car else gold)
    if car:body(6,10,4,'#235578');body(16,20,4,'#235578')
   for k,(x,y) in lights:
    c=signals[tick][k].lower()
    p.ellipse((x-7,y-7,x+7,y+7),'#0b1523')
    p.ellipse((x-5,y-5,x+5,y+5),{'g':'#3eff86','y':gold}.get(c,'#ff4354'))
   im.paste(m,(24+j*470,177))
  if tick==times[100]:im.save(out/(stem+'.png'))
  proc.stdin.write(im.tobytes())
 proc.stdin.close();assert proc.wait()==0
if __name__=='__main__':render(*sys.argv[1:])
