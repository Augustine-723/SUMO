"""Summarize and render synchronized threefold-demand replays."""
import csv
import gzip
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from xml.etree import ElementTree as ET

import pandas as pd
from demand_3x import CONFIG, MODELS, NS, OUT
from nchu_signal_plan import is_through

METRICS = ['average_delay_s','priority_wait_s','car_wait_s','motorcycle_wait_s',
           'pedestrian_wait_s','mean_total_queue','max_total_queue','phase_switches',
           'composite_cost','episode_reward','car_arrivals','motorcycle_arrivals',
           'pedestrian_arrivals','unfinished_vehicles','unfinished_pedestrians',
           'collisions','jammed_pedestrians','vehicle_teleports','pedestrian_teleports',
           'emergency_braking','emergency_stops','safety_intervention_s']


def trajectory(path):
    with (path/'signal_trace.csv').open() as source:
        signals = [row['actual_tls'] for row in csv.DictReader(source)][::5]
    frames = []
    with gzip.open(path/'trace.xml.gz') as source:
        iterator = ET.iterparse(source,events=('start','end'))
        _,root = next(iterator)
        for event,tick in iterator:
            if event!='end' or tick.tag!='timestep':
                continue
            second=float(tick.get('time'))
            if second.is_integer():
                points=[]
                for obj in tick:
                    x,y=xy(obj.get('x'),obj.get('y'))
                    if -25<x<477 and -25<y<455:
                        points.append((x,y,obj.tag,obj.get('type'),math.radians(float(obj.get('angle')))))
                frames.append(points)
            root.clear()
    assert len(signals)==len(frames)==2700
    return signals,frames


def render(group):
    import imageio_ffmpeg as ff
    from PIL import Image, ImageDraw
    from video_render import mapbase, label, shape, xy, ink, muted, gold, pink
    scene,seed=group
    folder=OUT/scene/str(seed)
    paths=[folder/m for m in MODELS]
    while not all((p/'info.json').exists() for p in paths):
        time.sleep(5)
    info=[json.loads((p/'info.json').read_text()) for p in paths]
    assert len({i['route_sha256'] for i in info})==1
    pd.DataFrame(info)[['scenario','traffic_seed','controller',*METRICS,'quality_errors','route_sha256']].to_csv(folder/'metrics.csv',index=False,encoding='utf-8-sig')
    net=ET.parse(paths[0]/'gate.net.xml')
    base=mapbase(net)
    lights=[(int(c.get('linkIndex')),shape(net.find("edge/lane[@id='"+c.get('from')+"_2']"))[-1])
            for c in net.findall("connection[@tl='gate']") if c.get('from') in ('N_in','S_in','E_in','W_in')
            and c.get('fromLane')=='2' and is_through(c)]
    data=[trajectory(p) for p in paths]
    for train_seed in CONFIG['training_seeds']:
        indices=[0,1,MODELS.index(f'DQN-{train_seed}'),MODELS.index(f'PPO-{train_seed}')]
        target=folder/f'compare_train_{train_seed}.mp4'
        if target.exists():
            continue
        tmp=target.with_suffix('.tmp.mp4')
        canvas=Image.new('RGB',(1920,640),'#0c1522')
        draw=ImageDraw.Draw(canvas)
        period='上午機車優先' if scene=='morning' else '中午行人優先'
        label(draw,24,32,f'交通需求 3 倍    /    {period}    /    交通種子 {seed}    /    20 倍速',25)
        label(draw,24,604,'汽車：藍    機車：黃    行人：紅    ｜    路網資料 © OpenStreetMap contributors',21,muted)
        for col,index in enumerate(indices):
            x=19+475*col
            stats=info[index]
            name=['固定時序','感應式',f'DQN-{train_seed}',f'PPO-{train_seed}'][col]
            unfinished=stats['unfinished_vehicles']+stats['unfinished_pedestrians']
            label(draw,x+8,79,name,24)
            label(draw,x+8,550,f"延滯 {stats['average_delay_s']:.1f}s   優先等待 {stats['priority_wait_s']:.1f}s   未完成 {unfinished}",18)
            label(draw,x+8,575,f"切換 {stats['phase_switches']:.0f}   綜合成本 {stats['composite_cost']:.2f}   品質異常 {len(stats['quality_errors'])} 項",18,muted)
        encoder=subprocess.Popen([ff.get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                                   '-s','1920x640','-r','20','-i','-','-c:v','libx264','-threads','2',
                                   '-preset','ultrafast','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE)
        for second in range(2700):
            frame=canvas.copy()
            draw=ImageDraw.Draw(frame)
            minute,sec=divmod(second,60)
            label(draw,1898,32,f'{8 if scene=="morning" else 12:02d}:{minute:02d}:{sec:02d}',25,ink,'rm')
            for col,index in enumerate(indices):
                signals,frames=data[index]
                road=base.copy()
                draw=ImageDraw.Draw(road)
                for x,y,tag,kind,angle in frames[second]:
                    if tag=='person':
                        draw.ellipse((x-4,y-4,x+4,y+4),pink)
                    else:
                        length,width,color=(24,5,'#82caff') if kind=='car' else (10,3,gold)
                        s,c=math.sin(angle),math.cos(angle)
                        draw.polygon([(x-u*s+v*c,y+u*c+v*s) for u,v in [(0,width),(length,width),(length,-width),(0,-width)]],color)
                for key,(x,y) in lights:
                    color={'g':'#3eff86','y':gold}.get(signals[second][key].lower(),'#ff4354')
                    draw.ellipse((x-6,y-6,x+6,y+6),color,'#111822')
                frame.paste(road,(19+475*col,103))
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        assert encoder.wait()==0
        assert ff.count_frames_and_secs(str(tmp))[0]==2700
        tmp.replace(target)
    print('videos',scene,seed,flush=True)


def summary():
    groups=[(n,s) for s in CONFIG['test_traffic_seeds'] for n in NS]
    cases=[]
    for n,s in groups:
        for m in MODELS:
            path=OUT/n/str(s)/m/'info.json'
            if path.exists():
                cases.append(json.loads(path.read_text()))
    if not cases:
        return
    df=pd.DataFrame(cases)
    df['method']=df.controller.str.split('-').str[0]
    columns=['scenario','traffic_seed','method','controller',*METRICS,'quality_errors','route_sha256']
    df[columns].to_csv(OUT/'cases.csv',index=False,encoding='utf-8-sig')
    hashes=df.groupby(['scenario','traffic_seed']).route_sha256
    assert hashes.nunique().eq(1).all()
    complete=hashes.size().loc[lambda n:n==len(MODELS)].index
    matched=df.set_index(['scenario','traffic_seed']).loc[complete].reset_index()
    paired=matched.groupby(['scenario','traffic_seed','method'])[METRICS].mean()
    paired.to_csv(OUT/'paired.csv',encoding='utf-8-sig')
    paired.groupby(['scenario','method']).mean().to_csv(OUT/'summary.csv',encoding='utf-8-sig')
    matched['quality_failed']=matched.quality_errors.map(bool)
    matched.groupby(['scenario','method']).quality_failed.agg(['sum','count']).to_csv(
        OUT/'quality.csv',encoding='utf-8-sig')
    original_path=OUT.parent/'fixed_observed'/'all.csv'
    if original_path.exists():
        original=pd.read_csv(original_path).groupby(['scenario','traffic_seed','method']).mean(numeric_only=True)
        comparison=paired.join(original,how='left',rsuffix='_1x')
        for metric in METRICS:
            if metric in original:
                comparison[metric+'_change']=comparison[metric]-comparison[metric+'_1x']
        comparison.to_csv(OUT/'change_vs_1x.csv',encoding='utf-8-sig')
    print('cases',len(df),'complete groups',len(complete),flush=True)


if __name__=='__main__':
    if '--summary' not in sys.argv:
        groups=[(n,s) for s in CONFIG['test_traffic_seeds'] for n in NS]
        with ProcessPoolExecutor(2) as pool:
            list(pool.map(render,groups))
    summary()
