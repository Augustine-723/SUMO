"""Export four paired traffic-demand comparison panels from completed cases."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd

results = Path(__file__).resolve().parents[1] / 'results'
output = results / 'demand_comparison'
output.mkdir(exist_ok=True)
original = pd.read_csv(results / 'fixed_observed/all.csv')
high = pd.DataFrame([json.loads(path.read_text()) for path in
                     sorted((results / 'demand_3x').glob('*/*/*/info.json'))])
high['method'] = high.controller.str.split('-').str[0]
methods = ['fixed_observed', 'priority_actuated', 'DQN', 'PPO']
labels = ['固定時序', '感應式', 'DQN', 'PPO']
colors = ['#ce782a', '#667b93', '#12877e', '#655ec0']
metrics = {
    'average_delay_s': '平均延滯（秒）',
    'motorcycle_wait_s': '機車平均等待（秒）',
    'car_wait_s': '汽車平均等待（秒）',
    'pedestrian_wait_s': '行人平均等待（秒）',
    'mean_total_queue': '平均排隊（輛）',
    'phase_switches': '切換次數',
    'composite_cost': '綜合成本',
    'unfinished_vehicles': '未完成車輛（輛）',
    'unfinished_pedestrians': '未完成行人（人）',
}
panels = {}
tables = []
paired_tables = []
for demand, frame in [('1x', original), ('3x', high)]:
    for scene in ('morning', 'noon'):
        subset = frame.loc[frame.scenario == scene]
        paired = {}
        for seed, group in subset.groupby('traffic_seed'):
            if group.method.value_counts().to_dict() != dict(zip(methods, [1,1,3,3])):
                continue
            assert group.route_sha256.nunique() == 1, (demand, scene, seed)
            paired[seed] = group.groupby('method')[list(metrics)].mean().reindex(methods)
        if not paired:
            continue
        values = pd.concat(paired, names=['traffic_seed', 'method'])
        grouped = values.groupby('method')
        mean = grouped.mean().reindex(methods)
        sd = grouped.std().reindex(methods)
        panels[demand, scene] = (mean, sd, sorted(paired))
        tables.append(mean.add_suffix('_mean').join(sd.add_suffix('_sd')).assign(
            demand=demand, scenario=scene, n=len(paired)).reset_index())
        paired_tables.append(values.assign(demand=demand, scenario=scene).reset_index())
pd.concat(tables).to_csv(output/'summary.csv', index=False, encoding='utf-8-sig')
pd.concat(paired_tables).to_csv(output/'paired.csv', index=False, encoding='utf-8-sig')

font = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
font_manager.fontManager.addfont(font)
plt.rcParams['font.family'] = font_manager.FontProperties(fname=font).get_name()
with PdfPages(output/'comparison.pdf') as pdf:
    for (demand, scene), (mean, sd, seeds) in panels.items():
        fig, axes = plt.subplots(3, 3, figsize=(15,10), facecolor='#f5f8fb')
        fig.subplots_adjust(left=.105,right=.97,top=.85,bottom=.075,wspace=.48,hspace=.60)
        period = '上午機車優先' if scene == 'morning' else '中午行人優先'
        level = '原需求' if demand == '1x' else '三倍需求'
        fig.text(.055,.944,f'{period}   /   {level}',fontsize=25,color='#16334b')
        seed_text =  '、'.join(map(str,seeds))
        fig.text(.055,.892,f'{len(seeds)} 組完整配對交通種子（{seed_text}）   ｜   45 分鐘模擬',fontsize=12,color='#415a70')
        for ax,(metric,title) in zip(axes.flat,metrics.items()):
            values = mean[metric]
            spread = sd[metric].fillna(0)
            bars = ax.barh(labels,values,color=colors,height=.62,xerr=spread if len(seeds)>1 else None,
                           error_kw={'elinewidth':1,'capsize':3,'ecolor':'#243244'})
            ax.set_title(title,loc='left',fontsize=12,pad=7)
            ax.set_xlim(0,max(1,(values+spread).max()*1.3))
            if not values.any():
                ax.set_xticks([0])
            for i,(value,error) in enumerate(zip(values,spread)):
                ax.text(value+error+ax.get_xlim()[1]*.018,i,f'{value:.2f}',va='center',fontsize=9)
            ax.invert_yaxis()
            ax.set_facecolor('#f5f8fb')
            ax.spines[:].set_visible(False)
            ax.tick_params(labelsize=9,length=0)
            ax.set_axisbelow(True)
            ax.grid(axis='x',color='#dce5ed')
        fig.text(.055,.025,'DQN 與 PPO 每組車流先平均三個訓練種子。細線為跨交通種子標準差。各圖依需求另設刻度。',fontsize=10,color='#415a70')
        fig.savefig(output/f'{scene}_{demand}.png',dpi=180)
        pdf.savefig(fig)
        plt.close(fig)
        print(scene, demand, seeds)
