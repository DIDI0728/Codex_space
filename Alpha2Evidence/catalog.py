from pathlib import Path
import json
src=Path('.ai_godot/runs/1797840984757039400_assets')
rows=json.loads((src/'visual.json').read_text())
actions="前移下劈 回旋横扫 原地横扫 前移二连 原地二连 原地下劈 蹲伏 蹲起全程 蹲斩 半蹲过渡 蹲行 前冲 后仰倒地 原地倒地 下落 受击 待机 上升 腾空过渡 前滚 奔跑 滑铲 滑铲全程 滑铲结束 滑铲起始 转向 攀升 原地攀爬 悬挂 贴墙下滑".split()
for i,a in enumerate(rows):
    a.update(asset_id='fk1_'+a['sha256'][:16],semantic_status='VISUALLY_REVIEWED',confidence='high',runtime=False)
    if i>=240:
        a.update(suggested_role=['四外观对照图','六动作宣传动图'][i-240])
        continue
    k=i%30
    if i in (37,38,97,98):k=15-k
    assert len(a['order'])==len(rows[k]['order'])
    a.update(suggested_role=actions[k],style=['暗金','银蓝'][i//120]+['无外描边','深描边'][i//60%2],direction='转身，起止朝向待定' if k==25 else '右侧墙面推定' if k>=26 else '右向为主',cell=[120,80],layout='horizontal' if a['format']=='PNG' else 'time',confidence='medium' if k in [9,11,14,15,17,18,23,24,25,29] else 'high')
    if a['format']=='PNG':assert a['width']==120*len(a['order']) and a['height']==80
print(len(rows),len(set(a['asset_id'] for a in rows)))
for a in rows:a['asset_id']='fk1_'+a['id']
Path('docs/assets/asset_catalog.json').write_text(json.dumps(dict(pack='Fantasy Knight v1 / aamatniekss',style='横版奇幻像素剑士',license='AI creations excluded. See docs/THIRD_PARTY.md',evidence=str(src),assets=rows),ensure_ascii=False,indent=1),encoding='utf8')
