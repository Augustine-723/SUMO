"""Compare one observation-based fixed schedule per scenario with Experiment 1."""
import json
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from fixed_observed import SRC, OUT, NS
from nchu_quality import QUALITY_FIELDS

raw=pd.read_csv(SRC/'test.csv')
records=[]
directions=[]
for scenario in NS:
    for seed in range(2001,2011):
        d=json.loads((OUT/f'{scenario}_{seed}'/'info.json').read_text())
        assert d['scenario']==scenario and d['traffic_seed']==seed
        assert d['seconds']==2700
        row={k:v for k,v in d.items() if isinstance(v,(str,int,float))}
        row['quality_errors']=' '.join(d['quality_errors']) or 'OK'
        for mode in ['motorcycle','car','pedestrian']:
            stats=d['roadside_pedestrian_wait'] if mode=='pedestrian' else d['effective_vehicle_wait_by_mode'][mode]
            for stat in ['p95_s','max_s']:
                row[mode+'_wait_'+stat]=stats[stat]
        for group,field in [('行人穿越道','roadside_pedestrian_wait_by_crossing'),('車輛起點','effective_vehicle_wait_by_origin')]:
            for arm,stats in d[field].items():
                directions.append(dict(scenario=scenario,traffic_seed=seed,group=group,arm=arm,**stats))
        records.append(row)
fixed=pd.DataFrame(records)
key=['scenario','traffic_seed']
full=pd.concat([fixed.reindex(columns=raw.columns),raw],ignore_index=True)
assert len(full)==160 and full.groupby(key).size().eq(8).all()
assert full.groupby(key).route_sha256.nunique().eq(1).all()
metrics=['average_delay_s','priority_wait_s','motorcycle_wait_s','pedestrian_wait_s','car_wait_s','mean_total_queue','phase_switches','composite_cost','traffic_cost','switch_cost','episode_reward','motorcycle_arrivals','pedestrian_arrivals','car_arrivals']
for df in (full,fixed):
    df['switch_cost']=df.phase_switches*0.05
    df['traffic_cost']=df.composite_cost-df.switch_cost
extras=['cycle_s','max_total_queue','motorcycle_wait_p95_s','pedestrian_wait_p95_s','car_wait_p95_s','motorcycle_wait_max_s','pedestrian_wait_max_s','car_wait_max_s','mean_vehicle_trip_s','emergency_braking','emergency_stops','safety_intervention_s']+[a+'_deviation_s' for a in 'EWNS']
fixed=fixed[key+metrics+extras+list(QUALITY_FIELDS)+['quality_errors','route_sha256']]
fixed.to_csv(OUT/'fixed.csv',index=False)
assert full[list(QUALITY_FIELDS)].eq(0).all().all()
for n,expected in [('morning',[240,80,100]),('noon',[100,220,100])]:
    assert full.loc[full.scenario==n,metrics[-3:]].eq(expected).all().all()
paired=full.groupby(key+['method'],sort=False)[metrics].mean().reset_index()
assert paired.shape[0]==80
group=paired.groupby(['scenario','method'],sort=False)[metrics]
avg=group.mean().reset_index()
sd=group.std().reset_index()
pairs=paired[paired.method!='fixed_observed'].copy()
ref=paired[paired.method=='fixed_observed'].set_index(key)
for k in metrics[:10]:
    pairs[k+'_delta']=pairs[k]-pairs.set_index(key).index.map(ref[k]).astype(float)
pairs=pairs[key+['method']+[k+'_delta' for k in metrics[:10]]]
gain=[]
for scene in NS:
    x=avg[avg.scenario==scene].set_index('method')[metrics[:10]]
    gain.append(((1-x.drop('fixed_observed')/x.loc['fixed_observed'])*100).reset_index().assign(scenario=scene))
gain=pd.concat(gain)[['scenario','method']+metrics[:10]]
notes=pd.DataFrame({'項目':['時段','上午 08:00','中午 12:00','起點','安全介入','行人假設','比較範圍','種子','統計','改善率','逐案差值','成本','時間指標','排隊','安全欄位','路線核對'],
'說明':['實地觀察車行秒數，交通流量仍為合成需求。','東西與南北各綠 30、黃 1、紅 31 秒，週期 62 秒。','東西綠 30、黃 1、紅 71 秒，南北綠 70、黃 1、紅 31 秒，週期 102 秒。','兩場從東西向綠燈開始，前 1800 秒注入，另 900 秒清空。','固定排程未另加全紅。保留衝突保護，deviation_s 為各進口直行實際與排定燈色不同的秒數。','沿用相容相位，車綠最後 5 秒停止放行新行人。','舊控制器採黃 3 秒與全紅 2 秒，固定組採觀測秒數。結果包含過渡時間差異。','2001–2010。固定與感應各跑一次，DQN 與 PPO 各三個訓練種子。','每個交通種子先平均同演算法模型，再算 10 個交通種子的平均與樣本標準差。','單位 %，100 × (固定平均 − 該法平均) / 固定平均。切換欄表示次數減少比例。','各法減固定，同交通種子。負值代表數值較低。','綜合成本 = 交通成本 + 0.05 × 切換次數。回合報酬 = 負綜合成本。','延滯按相對自由流速損失計算。優先等待為上午機車、中午行人，單位秒。','mean_total_queue 為車輛平均排隊數，max 為最大值，p95 為第 95 百分位。','六項品質指標均須為零。急煞與緊急停車另列。','20 個時段與種子組合均通過 route_sha256 一致性檢查。']})
labels='平均延滯秒 優先等待秒 機車等待秒 行人等待秒 汽車等待秒 平均排隊 切換次數 綜合成本 交通成本 切換成本 回合報酬 到達機車 到達行人 到達汽車'.split()
mapping=dict(zip(metrics,labels))
mapping.update({k+'_delta':v for k,v in list(mapping.items())})
mapping.update(scenario='時段',method='方法',traffic_seed='交通種子',model_seed='訓練種子')
with pd.ExcelWriter(OUT/'comparison.xlsx',engine='openpyxl') as writer:
    for name,f,tab in [('summary',avg,'四方法平均'),('gain_pct',gain,'相對固定改善率 %'),('sd',sd,'跨交通種子標準差'),('paired',paired,'各交通種子'),('delta',pairs,'逐案差值'),('fixed',fixed,'固定時序明細'),('directions',pd.DataFrame(directions),'固定組分方向等待'),('all',full,'全部原始案例'),('notes',notes,'實驗說明')]:
        f.to_csv(OUT/(name+'.csv'),index=False,encoding='utf-8-sig')
        a=f.rename(columns=mapping).replace({'morning':'上午','noon':'中午','fixed_observed':'固定時序','priority_actuated':'感應式'})
        a.to_excel(writer,sheet_name=tab,index=False)
        ws=writer.sheets[tab];ws.freeze_panes='C2' if name!='notes' else 'B2'
        ws.auto_filter.ref=ws.dimensions
        for i,col in enumerate(ws.columns,1):
            ws.column_dimensions[get_column_letter(i)].width=110 if name=='notes' and i==2 else max(17,len(str(col[0].value))+5)
            for c in col:
                h=c.row==1
                c.fill=PatternFill('solid',fgColor='123D59' if h else 'E5F4F2' if c.row%2==0 else 'F4F8FC')
                c.font=Font(name='Microsoft JhengHei',size=11,bold=h,color='FFFFFF' if h else '16334B')
                if isinstance(c.value,float):c.number_format='0.000'
        ws.row_dimensions[1].height=24
print(avg.round(3).to_string(index=False))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import MaxNLocator

font=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
fig,axes=plt.subplots(2,3,figsize=(16,9))
fig.subplots_adjust(top=.80,bottom=.13,wspace=.37,hspace=.54,left=.105,right=.96)
fig.patch.set_facecolor('#f6f9fc')
def title(x,y,txt,size,color='#16334b'):
    fig.text(x,y,txt,fontproperties=font,fontsize=size,color=color)
title(.04,.916,'中興大學校門口   /   固定時序與三種控制方法',24)
title(.04,.86,'相同合成車流，10 組配對交通種子。橫條為平均，細線為跨交通種子的 ±1 樣本標準差。三項指標越低越好。',13)
for i,(scene,period) in enumerate([('morning','上午'),('noon','中午')]):
    for j,(metric,heading) in enumerate([('average_delay_s','平均延滯（秒）'),('priority_wait_s',['機車等待（秒）','行人等待（秒）'][i]),('composite_cost','綜合成本')]):
        ax=axes[i,j]
        vals=avg.loc[avg.scenario==scene,metric].values
        errors=sd.loc[sd.scenario==scene,metric].values
        ax.set_facecolor('#f6f9fc')
        ax.barh(range(4),vals,xerr=errors,color=['#d98735','#6b8096','#138d83','#5d68b3'],height=.58,error_kw={'elinewidth':1.3,'capsize':3,'ecolor':'#122134'})
        ax.set_yticks(range(4),['固定時序','感應式','DQN','PPO'],fontproperties=font,fontsize=12)
        ax.set_title(period+'    '+heading,fontproperties=font,fontsize=15,loc='left',pad=11)
        ax.set_xlim(0,max(vals+errors)*1.27)
        ax.xaxis.set_major_locator(MaxNLocator(5))
        ax.invert_yaxis()
        ax.tick_params(length=0,colors='#334b62')
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='x',color='#dde5ec')
        for y,(v,e) in enumerate(zip(vals,errors)):
            ax.text(v+e+max(vals)*.025,y,f'{v:.2f}',va='center',fontsize=12,color='#16334b')
title(.04,.048,'固定組按觀察週期排程，黃燈 1 秒，保留衝突保護。原三法採黃燈 3 秒及全紅 2 秒。DQN 與 PPO 每組車流先平均三個模型。',12)
fig.savefig(OUT/'comparison.png',dpi=140)
