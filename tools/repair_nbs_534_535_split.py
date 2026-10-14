#!/usr/bin/env python3
"""Correct the 534 split / 535 Western Wei chronology with whole-map states."""
from __future__ import annotations
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; ASSETS=ROOT/'app/src/main/assets'; FRAME_DIR=ASSETS/'historical_territories_researched'
ALIASES={'beiwei':{'Northern Wei','北魏'},'dongwei':{'Eastern Wei','东魏'},'xiwei':{'Western Wei','西魏'},'nanliang':{'Liang Dynasty','南梁'},'tuyuhun':{'Tuyuhun','吐谷浑'}}
def main():
 def read(n): return json.loads((ASSETS/n).read_text(encoding='utf-8'))
 def write(n,v): (ASSETS/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 events=read('events_full.json'); by={e['id']:e for e in events}; pol={p['id']:p for p in read('polities_full.json')}; index=read('historical_territories_researched_index.json'); frames={f['id']:f for f in index['frames']}; bdoc=read('territory_polity_bindings.json'); binds=bdoc.setdefault('bindings',[]); bound={(b.get('frameId'),b.get('polityId')) for b in binds}; cache={}
 def geo(fid):
  if fid not in cache: cache[fid]=json.loads((FRAME_DIR/Path(frames[fid]['path']).name).read_text(encoding='utf-8'))
  return cache[fid]
 def bind(fid,pid):
  if (fid,pid) in bound:return
  hits=[f for f in geo(fid)['features'] if {str(f['properties'].get(k) or '') for k in ('nameZh','nameEn','sourceName','polityDisplayNameZh')} & ALIASES[pid]]
  if len(hits)!=1: raise ValueError(f'{fid}/{pid}:{[x["properties"].get("id") for x in hits]}')
  props=hits[0]['properties']; props['polityDisplayNameZh']=pol[pid]['nameZh']; binds.append({'frameId':fid,'featureId':props['id'],'polityId':pid}); bound.add((fid,pid))
 def view(event,key,fid,ids):
  for p in ids:bind(fid,p)
  y=frames[fid]['snapshotYear']; return {'id':f'{event["id"]}-{key}','label':f'{event["nameZh"]}{"之前" if key=="before" else "之后"}','year':y,'snapshotYear':y,'snapshotSequenceInYear':0,'frameId':fid,'focusPolityIds':ids,'representedPolityIds':ids}
 # 534: Eastern Wei is established; Western Wei is intentionally absent until 535.
 split=by['event_beiwei_015']; split['nameZh']='北魏分裂，东魏成立、关中集团形成'; split['shortDesc']='534年北魏分裂，东魏成立；关中集团形成，西魏正式建国在535年。'; split['detail']='534年孝武帝西奔关中后，北魏统治结构分裂。高欢在邺城立元善见为帝，东魏成立；宇文泰控制关中。元宝炬于535年正式即帝位，西魏自此成立，故不在534年后图提前显示西魏。'; split['participants']=[p for p in split['participants'] if p.get('polityId')!='xiwei']; split['relatedFigureIds']=[x for x in split['relatedFigureIds'] if x!='xiwei_yuwentai']; split['polityRelations']=[r for r in split['polityRelations'] if r.get('polityId')!='xiwei']; split['involvedPolityIds']=[r['polityId'] for r in split['polityRelations']]
 before=view(split,'before','researched-486-532-northern-wei-before-split',['beiwei','nanliang','tuyuhun']); after=view(split,'after','researched-485-534-eastern-wei-after-split',['dongwei','nanliang','tuyuhun']); split['territoryChange']={'mode':'requires-before-after','basisZh':'534年北魏分裂、东魏成立；西魏正式建国在535年，故前后图只在后图显示东魏，不提前绘入西魏。'}; split['mapViews']={'default':after,'before':before,'after':after}
 east=by['event_dongwei_001']; before=view(east,'before','researched-486-532-northern-wei-before-split',['beiwei','nanliang','tuyuhun']); after=view(east,'after','researched-485-534-eastern-wei-after-split',['dongwei','nanliang','tuyuhun']); east['territoryChange']={'mode':'requires-before-after','basisZh':'534年高欢立元善见，北魏东部政权转为东魏；前后图分别呈现分裂前北魏与东魏建立后的完整政局。'}; east['mapViews']={'default':after,'before':before,'after':after}
 west=by['event_xiwei_001']; before=view(west,'before','researched-485-534-eastern-wei-after-split',['dongwei','nanliang','tuyuhun']); after=view(west,'after','researched-121-535',['xiwei','dongwei','nanliang','tuyuhun']); west['territoryChange']={'mode':'requires-before-after','basisZh':'535年元宝炬即帝位，西魏正式建立；前图保留东魏与关中集团形成后的534年政局，后图才显示西魏。'}; west['mapViews']={'default':after,'before':before,'after':after}
 compact=read('territories_gpt_compact.json'); cat=compact.setdefault('featureCatalog',{}); cframes={x.get('id'):x for x in compact.get('frames',[])}; import map_fact_builder
 for fid,coll in cache.items():
  ids=[]
  for f in coll['features']: f['properties']['catalogId']=map_fact_builder.canonical_key(f);cat[f['properties']['catalogId']]=f;ids.append(f['properties']['catalogId'])
  if fid in cframes: cframes[fid]['catalogIds']=ids
  else: compact.setdefault('frames',[]).append({'id':fid,'eventYears':[frames[fid]['snapshotYear']],'catalogIds':ids})
  (FRAME_DIR/Path(frames[fid]['path']).name).write_text(json.dumps(coll,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 write('events_full.json',events);write('territory_polity_bindings.json',bdoc);(ASSETS/'territories_gpt_compact.json').write_text(json.dumps(compact,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8');print(json.dumps({'events':3,'bindings':len(binds)},ensure_ascii=False))
if __name__=='__main__':main()
