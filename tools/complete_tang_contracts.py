#!/usr/bin/env python3
"""Complete Tang/Wu Zhou event authority, polity and map contracts."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import map_fact_builder as map_builder

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"

def load(name: str) -> Any: return json.loads((ASSETS / name).read_text(encoding="utf-8"))
def save(name: str, value: Any) -> None: (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
def unique(values: list[str]) -> list[str]: return list(dict.fromkeys(x for x in values if isinstance(x,str) and x))
def upsert(rows: list[dict[str,Any]], value: dict[str,Any]) -> None:
    for i,row in enumerate(rows):
        if row.get("id")==value["id"]: rows[i]=value; return
    rows.append(value)
def rel(pid: str, kind: str, role: str) -> dict[str,str]: return {"polityId":pid,"relationType":kind,"role":role}

def main() -> int:
    events=[e for e in load("events_full.json") if e.get("id") not in {"event_tang_047","event_tang_014","event_tang_051"}]
    figures=load("figures_full.json"); polities=load("polities_full.json"); rulers=load("rulerships_full.json")
    bindings_doc=load("territory_polity_bindings.json"); presence=load("territorial_presence_periods.json"); index=load("historical_territories_researched_index.json")
    by_event={e["id"]:e for e in events}; by_ruler={r["id"]:r for r in rulers}; by_polity={p["id"]:p for p in polities}; frames={f["id"]:f for f in index["frames"]}

    for p in [
        {"id":"li_yuan_rebel","nameZh":"李渊起兵集团","nameEn":"Li Yuan rebel coalition","startYear":617,"endYear":618,"capital":"太原","capitalCoords":[112.55,37.87],"dynastyId":"tang","color":"#876A53","note":"李渊于617年太原起兵时的军政集团；618年建立唐朝后由唐政权接续。"},
        {"id":"anshi_yan","nameZh":"安史燕政权","nameEn":"Yan regime of the An-Shi rebellion","startYear":756,"endYear":763,"capital":"洛阳、范阳等","capitalCoords":[112.45,34.62],"dynastyId":"tang","color":"#875C58","note":"安禄山756年称帝建燕，后由史思明、史朝义延续；763年覆亡。其战争阶段的控制范围变化很快，不能伪造为单一稳定国界。"},
    ]: upsert(polities,p)
    by_polity={p["id"]:p for p in polities}

    # Every imperial term is a ruler term.  Fill absent figure links with an
    # objective biography record so ruler cards never degrade to anonymous text.
    figure_ids={f["id"] for f in figures}
    for r in rulers:
        if r.get("polityId") not in {"tang","wuzhou"} or r.get("figureId"): continue
        fid=f"figure_{r['id']}"
        if fid not in figure_ids:
            figures.append({"id":fid,"dynastyId":"wuzhou" if r["polityId"]=="wuzhou" else "tang","nameZh":r["nameZh"],"nameEn":r["nameZh"],"birthYear":None,"deathYear":None,"domain":"ruler","tags":[r["titleZh"]],"shortBio":f"{r['titleZh']}；在位时间为{r['startYear']}—{r['endYear']}年。","achievements":[],"relatedEventIds":[]})
            figure_ids.add(fid)
        r["figureId"]=fid
    for f in [
        {"id":"figure_turkic_illig","dynastyId":"tang","nameZh":"颉利可汗","nameEn":"Illig Qaghan","birthYear":None,"deathYear":634,"domain":"ruler","tags":["东突厥"],"shortBio":"东突厥可汗；630年为唐军所俘。","achievements":[],"relatedEventIds":[]},
        {"id":"figure_turkic_ashina_helu","dynastyId":"tang","nameZh":"阿史那贺鲁","nameEn":"Ashina Helu","birthYear":None,"deathYear":658,"domain":"ruler","tags":["西突厥"],"shortBio":"西突厥可汗；657年败于苏定方。","achievements":[],"relatedEventIds":[]},
        {"id":"figure_tibet_songtsen","dynastyId":"tang","nameZh":"松赞干布","nameEn":"Songtsen Gampo","birthYear":617,"deathYear":650,"domain":"ruler","tags":["吐蕃"],"shortBio":"吐蕃赞普；文成公主入藏时的吐蕃统治者。","achievements":[],"relatedEventIds":[]},
        {"id":"figure_tibet_ralpachen","dynastyId":"tang","nameZh":"赤祖德赞","nameEn":"Ralpacan","birthYear":806,"deathYear":841,"domain":"ruler","tags":["吐蕃","唐蕃会盟"],"shortBio":"吐蕃赞普；821—822年唐蕃会盟时期在位。","achievements":[],"relatedEventIds":[]},
        {"id":"figure_uyghur_moyanchur","dynastyId":"tang","nameZh":"磨延啜","nameEn":"Moyanchur","birthYear":None,"deathYear":779,"domain":"ruler","tags":["回鹘"],"shortBio":"回鹘可汗；安史之乱后期援唐。","achievements":[],"relatedEventIds":[]},
    ]:
        if f["id"] not in figure_ids: figures.append(f); figure_ids.add(f["id"])
    for r in [
        {"id":"ruler_li_yuan_rebel","figureId":"figure_emperor_tang_001","polityId":"li_yuan_rebel","authorityType":"leader","nameZh":"李渊","titleZh":"太原起兵领袖","startYear":617,"endYear":618,"eraNames":[],"tags":["太原起兵"],"shortDesc":"617年发动太原起兵，618年建立唐朝。","achievements":[],"note":""},
        {"id":"ruler_eastern_turkic_illig","figureId":"figure_turkic_illig","polityId":"eastern_turkic","authorityType":"sovereign","nameZh":"颉利可汗","titleZh":"东突厥可汗","startYear":620,"endYear":630,"eraNames":[],"tags":[],"shortDesc":"630年东突厥败亡时的可汗。","achievements":[],"note":""},
        {"id":"ruler_western_turkic_helu","figureId":"figure_turkic_ashina_helu","polityId":"western_turkic","authorityType":"sovereign","nameZh":"阿史那贺鲁","titleZh":"西突厥可汗","startYear":651,"endYear":657,"eraNames":[],"tags":[],"shortDesc":"657年西突厥败亡时的可汗。","achievements":[],"note":""},
        {"id":"ruler_tibet_songtsen","figureId":"figure_tibet_songtsen","polityId":"tibetan_empire","authorityType":"sovereign","nameZh":"松赞干布","titleZh":"吐蕃赞普","startYear":618,"endYear":650,"eraNames":[],"tags":[],"shortDesc":"文成公主入藏时的吐蕃赞普。","achievements":[],"note":""},
        {"id":"ruler_tibet_ralpachen","figureId":"figure_tibet_ralpachen","polityId":"tibetan_empire","authorityType":"sovereign","nameZh":"赤祖德赞","titleZh":"吐蕃赞普","startYear":815,"endYear":841,"eraNames":[],"tags":[],"shortDesc":"唐蕃会盟时期的吐蕃赞普。","achievements":[],"note":""},
        {"id":"ruler_abbasid_al_saffah","figureId":"abbasid_al_saffah","polityId":"abbasid_caliphate","authorityType":"sovereign","nameZh":"阿布·阿拔斯","titleZh":"阿拔斯哈里发","startYear":750,"endYear":754,"eraNames":[],"tags":[],"shortDesc":"怛罗斯之战时的阿拔斯哈里发。","achievements":[],"note":""},
        {"id":"ruler_uyghur_moyanchur","figureId":"figure_uyghur_moyanchur","polityId":"uyghur_khaganate","authorityType":"sovereign","nameZh":"磨延啜","titleZh":"回鹘可汗","startYear":759,"endYear":779,"eraNames":[],"tags":[],"shortDesc":"安史之乱后期援唐的回鹘可汗。","achievements":[],"note":""},
    ]: upsert(rulers,r)
    by_ruler={r["id"]:r for r in rulers}

    def rp(ids: list[str], roles: list[str]) -> list[dict[str,str]]:
        out=[]
        for rid,role in zip(ids,roles):
            r=by_ruler[rid]; x={"polityId":r["polityId"],"rulerTermId":rid,"role":role}
            if r.get("figureId"): x["figureId"]=r["figureId"]
            out.append(x)
        return out
    def person(fid: str, role: str, pid: str|None=None) -> dict[str,str]:
        x={"figureId":fid,"role":role}
        if pid:x["polityId"]=pid
        return x
    def V(label:str,y:int,s:int,frame:str,focus:list[str]):return (label,y,s,frame,focus)

    # id: year/end/sequence/timeline/primary/relations/participants/change/basis/default or before+after
    specs={
      "event_tang_001":(617,None,0,"sui","sui",[rel("sui","primary","太原起兵时的隋朝"),rel("li_yuan_rebel","context","617年太原起兵的李渊军政集团")],rp(["emperor_sui_003","ruler_li_yuan_rebel"],["关中隋朝名义君主杨侑","发动太原起兵的李渊"]),"no-territorial-change","617年李渊起兵是夺取政权的开端；唐朝尚未建立，不把后来的唐朝疆域倒灌到起兵时点.",V("太原起兵（617）",617,0,"researched-148-617",["sui"])),
      "event_tang_002":(618,None,0,"tang","tang",[rel("tang","primary","618年建立的唐朝"),rel("sui","target","618年被唐取代的隋朝中央政权")],rp(["emperor_tang_001","emperor_sui_003"],["称帝建唐的李渊","被取代的隋恭帝杨侑"]),"requires-before-after","618年李渊称帝建唐，隋朝中央政权被取代；前后图保留当时仍存在的其他并行政治实体。",V("建唐之前",617,0,"researched-148-617",["sui"]),V("建唐之后",618,0,"researched-149-618",["tang","sui"])),
      "event_tang_003":(626,None,0,"tang","tang",[rel("tang","primary","玄武门之变中的唐朝")],rp(["emperor_tang_002"],["发动政变后即位的李世民"])+[person("tang_lijiancheng","在政变中被杀的太子李建成","tang"),person("tang_liyuanji","在政变中被杀的齐王李元吉","tang")],"no-territorial-change","玄武门之变是唐朝皇室继承政变，不构成626年疆域转移。",V("玄武门之变（626）",626,0,"researched-150-626",["tang"])),
      "event_tang_004":(627,649,0,"tang","tang",[rel("tang","primary","贞观时期的唐朝")],rp(["emperor_tang_002"],["贞观时期的唐太宗"])+[person("tang_weizheng","参与谏诤与政务的魏征","tang")],"no-territorial-change","贞观之治是长期政治经济发展阶段，不是627年的单次疆域交接。",V("贞观之治（627）",627,0,"researched-151-627",["tang"])),
      "event_tang_005":(629,645,0,"tang","tang",[rel("tang","primary","玄奘西行起点的唐朝")],rp(["emperor_tang_002"],["玄奘西行时期的唐太宗"])+[person("tang_xuanzang","西行求法的僧人玄奘","tang")],"no-territorial-change","玄奘西行是宗教文化交流，不构成629年的政权疆域变动。",V("玄奘西行（629）",629,0,"researched-152-629",["tang"])),
      "event_tang_007":(630,None,0,"tang","tang",[rel("tang","primary","击败东突厥的唐朝"),rel("eastern_turkic","target","630年汗国统治终结的东突厥")],rp(["emperor_tang_002","ruler_eastern_turkic_illig"],["发动北伐的唐太宗","被俘的颉利可汗"])+[person("tang_lijing","统兵北伐的李靖","tang")],"requires-before-after","630年唐军击溃颉利可汗，东突厥汗国统治终结；后图从同年完整政局移除东突厥，不虚构唐对草原的固定直接边界。",V("唐灭东突厥之前",629,0,"researched-152-629",["tang","eastern_turkic"]),V("唐灭东突厥之后",630,0,"researched-450-630-after-eastern-turks",["tang"])),
      "event_tang_006":(641,None,0,"tang","tang",[rel("tang","primary","派遣和亲使团的唐朝"),rel("tibetan_empire","ally","接受文成公主的吐蕃")],rp(["emperor_tang_002","ruler_tibet_songtsen"],["派遣文成公主的唐太宗","吐蕃赞普松赞干布"])+[person("tang_wenchenggongzhu","入藏和亲的文成公主","tang")],"no-territorial-change","文成公主入藏是唐蕃和亲与外交事件，不代表641年发生领土转移。",V("文成公主入藏（641）",641,0,"researched-154-641",["tang","tibetan_empire"])),
      "event_tang_goguryeo_campaign":(645,None,10,"tang","tang",[rel("tang","primary","东征高句丽的唐朝"),rel("goguryeo","opponent","645年抵抗唐军的高句丽")],rp(["emperor_tang_002","ruler_goguryeo_bojang"],["亲征的唐太宗","高句丽宝藏王"])+[person("tang_liji","参与东征的李勣","tang")],"no-territorial-change","645年征高句丽未立即造成稳定政权疆域转移，不能把668年灭国结果提前显示。",V("唐太宗征高句丽（645）",645,10,"researched-403-645-tang-goguryeo",["tang","goguryeo"])),
      "event_tang_009":(650,655,0,"tang","tang",[rel("tang","primary","永徽时期的唐朝")],rp(["emperor_tang_003"],["永徽时期的唐高宗"])+[person("tang_zhangsunwuji","辅政大臣长孙无忌","tang"),person("tang_chusuiliang","辅政大臣褚遂良","tang")],"no-territorial-change","永徽之治是唐高宗初年的政治阶段，不构成650年疆域变更。",V("永徽之治（650）",650,0,"researched-155-650",["tang"])),
      "event_tang_010":(657,None,0,"tang","tang",[rel("tang","primary","平定西突厥的唐朝"),rel("western_turkic","target","657年汗国统治终结的西突厥")],rp(["emperor_tang_003","ruler_western_turkic_helu"],["下令西征的唐高宗","败亡的阿史那贺鲁"])+[person("tang_sudingfang","统兵西征的苏定方","tang")],"requires-before-after","657年阿史那贺鲁败降，西突厥汗国统治终结；后图仅移除覆亡汗国，不将其全部地域武断并入唐朝。",V("唐平西突厥之前",650,0,"researched-155-650",["tang","western_turkic"]),V("唐平西突厥之后",657,0,"researched-451-657-after-western-turks",["tang"])),
      "event_wuzhou_001":(690,None,0,"tang","wuzhou",[rel("wuzhou","primary","武则天称帝建立的武周"),rel("tang","target","690年被改国号的唐朝")],rp(["emperor_wuzhou_001","emperor_tang_005"],["称帝建周的武则天","被降为皇嗣的唐睿宗"]),"requires-before-after","690年武则天称帝，唐朝国号暂时改为武周；前图为689年唐，后图为同年完整武周政局。",V("武周建立之前",689,0,"researched-452-689-wuzhou-before",["tang"]),V("武周建立之后",690,0,"researched-157-690",["wuzhou"])),
      "event_wuzhou_002":(690,705,10,"tang","wuzhou",[rel("wuzhou","primary","武周时期的科举与吏治")],rp(["emperor_wuzhou_001"],["推动武周用人制度的武则天"]),"no-territorial-change","科举与吏治扩张是武周时期制度过程，不构成690年另一场疆域变动。",V("武周科举与吏治扩张（690）",690,10,"researched-157-690",["wuzhou"])),
      "event_wuzhou_003":(705,None,0,"tang","tang",[rel("tang","primary","神龙政变后复国的唐朝"),rel("wuzhou","target","705年终结的武周")],rp(["emperor_tang_006","emperor_wuzhou_001"],["复位的唐中宗","退位的武则天"])+[person("tang_zhangjianzhi","发动神龙政变的张柬之","tang")],"requires-before-after","705年神龙政变后李显复位、唐朝复国；前图为704年武周，后图为705年唐。",V("唐复国之前",704,0,"researched-453-704-wuzhou-before-restoration",["wuzhou"]),V("唐复国之后",705,0,"researched-158-705",["tang"])),
    }
    # Uniform contracts for remaining Tang events whose political subject is
    # the contemporaneous Tang court; direct foreign/rebel actors are added
    # only where the event itself makes them a stable polity subject.
    simple=[
      ("event_tang_015",705,710,10,"emperor_tang_006",[person("tang_weihou","干预朝政的韦后","tang")],"韦后乱政是唐朝内部权力斗争。","researched-158-705"),("event_tang_016",710,None,0,"emperor_tang_008",[person("tang_taipinggongzhu","唐隆政变中的太平公主","tang")],"唐隆政变不构成稳定疆域转移。","researched-159-710"),("event_tang_017",713,741,0,"emperor_tang_009",[person("tang_yaochong","开元初年宰相姚崇","tang"),person("tang_songjing","开元初年宰相宋璟","tang")],"开元盛世是长期治理阶段。","researched-160-713"),("event_tang_020",743,754,0,"emperor_tang_009",[person("tang_jianzhen","东渡传法的鉴真","tang")],"鉴真东渡属于文化交流。","researched-161-743"),("event_tang_024",755,763,0,"emperor_tang_009",[person("tang_anlushan","755年起兵的安禄山","anshi_yan")],"755年安禄山起兵时尚未建立稳定、可严谨绘制的燕国边界；756年称燕后的战时控制区快速变动，不能伪造为固定国界。","researched-162-755"),("event_tang_025",756,None,0,"emperor_tang_010",[person("tang_yangyuhuan","马嵬之变中被迫自尽的杨贵妃","tang"),person("tang_yangguozhong","马嵬兵变中被杀的杨国忠","tang")],"马嵬之变为唐廷危机与继承转折。","researched-163-756"),("event_tang_027",762,763,0,"emperor_tang_011",[person("tang_guoziyi","参与平乱的郭子仪","tang")],"安史余部的覆灭是持续战争结束，来源未提供可确认的单次燕国稳定边界，不能绘制虚假战后割让。","researched-164-762"),("event_tang_029",763,820,10,"emperor_tang_011",[],"藩镇割据形成是长期军政结构变化。","researched-165-763"),("event_tang_two_tax_law",780,None,10,"emperor_tang_012",[person("tang_yang_yan","主持两税法的杨炎","tang")],"两税法为财政制度改革。","researched-407-780-two-tax"),("event_tang_031",805,805,0,"emperor_tang_013",[person("tang_wangshuwen","主导永贞革新的王叔文","tang"),person("tang_liuyuxi","参与革新的刘禹锡","tang")],"永贞革新不形成疆域变动。","researched-166-805"),("event_tang_032",806,820,0,"emperor_tang_014",[],"元和中兴是唐宪宗时期的治理与军事阶段。","researched-167-806"),("event_tang_035",820,904,0,"emperor_tang_015",[person("tang_qiushiliang","代表宦官势力的仇士良","tang")],"宦官专权是唐廷内部权力结构。","researched-168-820"),("event_tang_034",821,850,10,"emperor_tang_015",[person("tang_niusengru","牛党代表牛僧孺","tang"),person("tang_lideyu","李党代表李德裕","tang")],"牛李党争是朝廷内部党争。","researched-169-821"),("event_tang_036",835,None,0,"emperor_tang_017",[person("tang_lixun","策划甘露之变的李训","tang"),person("tang_zhengzhu","参与甘露之变的郑注","tang")],"甘露之变是宫廷政变，未形成稳定疆域转移。","researched-170-835"),("event_tang_037",845,None,0,"emperor_tang_018",[],"会昌灭佛为宗教政策，不构成疆域变动。","researched-454-845-post-tibetan-empire"),("event_tang_038",847,859,0,"emperor_tang_019",[],"大中之治是长期政治阶段。","researched-455-847-post-tibetan-empire"),("event_tang_040",868,869,0,"emperor_tang_020",[person("tang_pangxun","发动起事的庞勋","tang")],"庞勋起义未形成稳定独立政权边界。","researched-173-868"),("event_tang_041",875,884,0,"emperor_tang_021",[person("tang_huangchao","起义领袖黄巢","tang"),person("tang_wangxianzhi","起义领袖王仙芝","tang")],"875年黄巢起义为多阶段军事运动，不将其后短期政权范围倒灌为起义当年的稳定国界。","researched-174-875"),("event_tang_043",883,None,0,"emperor_tang_021",[person("tang_likeyong","勤王将领李克用","tang")],"李克用勤王是战争行动，不构成883年稳定疆域转移。","researched-175-883"),("event_tang_044",905,None,0,"emperor_tang_023",[person("tang_peishu","白马驿遇害的裴枢","tang")],"白马驿之祸是唐廷政治清洗。","researched-456-905-dachanghe")]
    for eid,y,end,seq,term,people,basis,frame in simple:
        specs[eid]=(y,end,seq,"tang","tang",[rel("tang","primary","事件时期的唐朝")],rp([term],[f"事件时期的{by_ruler[term]['titleZh']}"])+people,"no-territorial-change",basis,V(f"{by_event[eid]['nameZh']}（{y}）",y,seq,frame,["tang"]))
    specs["event_tang_talas"]=(751,None,10,"tang","tang",[rel("tang","primary","怛罗斯之战中的唐朝"),rel("abbasid_caliphate","opponent","怛罗斯之战中的阿拔斯哈里发国")],rp(["emperor_tang_009","ruler_abbasid_al_saffah"],["怛罗斯之战时期的唐玄宗","阿拔斯哈里发阿布·阿拔斯"])+[person("tang_gaoxianzhi","唐军主将高仙芝","tang"),person("abbasid_ziyad_ibn_salih","阿拔斯军主将齐亚德·本·萨利赫","abbasid_caliphate")],"no-territorial-change","751年怛罗斯之战未形成唐与阿拔斯之间可确认的单次稳定疆域交接。",V("怛罗斯之战（751）",751,10,"researched-405-751-talas",["tang","abbasid_caliphate"]))
    specs["event_tang_030"]=(821,822,0,"tang","tang",[rel("tang","primary","唐蕃会盟中的唐朝"),rel("tibetan_empire","ally","会盟另一方吐蕃")],rp(["emperor_tang_015","ruler_tibet_ralpachen"],["唐穆宗","吐蕃赞普赤祖德赞"]),"no-territorial-change","821—822年唐蕃会盟确认既有和平关系，不把盟约年份误作可证明的疆域转移。",V("唐蕃会盟（821）",821,0,"researched-169-821",["tang","tibetan_empire"]))
    specs["event_tang_045"]=(907,None,0,"five_dynasties_ten_kingdoms","houliang",[rel("houliang","primary","朱温受禅建立的后梁"),rel("tang","target","907年覆亡的唐朝")],rp(["emperor_houliang_001","emperor_tang_023"],["受禅建立后梁的朱温","禅位的唐哀帝"]),"requires-before-after","907年朱温受唐哀帝禅让，唐亡、后梁建立；前图为唐末，后图为同年五代十国初局的完整政局。",V("朱温代唐之前",905,0,"researched-456-905-dachanghe",["tang","dachanghe"]),V("朱温代唐之后",907,0,"researched-457-907-dachanghe",["houliang","dachanghe"]))

    aliases={
      "sui":{"隋","Sui Dynasty"},"tang":{"唐","Tang Dynasty"},"wuzhou":{"武周","Wu Zhou"},"houliang":{"后梁","Later Liang"},"tuyuhun":{"吐谷浑","Tuyuhun"},"tibetan_empire":{"吐蕃帝国","Tibetan Empire"},"tibetan_regional_polities":{"吐蕃诸部","Tibetan regional polities","吐蕃","Tibetans"},"nanzhao":{"南诏","Nanzhao"},"dachanghe":{"大长和","Dachanghe"},"eastern_turkic":{"东突厥汗国","Eastern Göktürks"},"western_turkic":{"西突厥汗国","Western Göktürks"},"goguryeo":{"高句丽","Goguryeo"},"abbasid_caliphate":{"阿拔斯哈里发国","Abbasid Caliphate"},"uyghur_khaganate":{"回鹘汗国","Uyghur Khaganate"}}
    # These two frames intentionally replace the defunct imperial label with
    # regional Tibetan polities.  Remove an earlier source-name fallback
    # binding before rebuilding the canonical visible-name association.
    bindings_doc["bindings"]=[b for b in bindings_doc.setdefault("bindings",[]) if not (b.get("frameId") in {"researched-454-845-post-tibetan-empire","researched-455-847-post-tibetan-empire"} and b.get("polityId")=="tibetan_empire")]
    bindings=bindings_doc["bindings"]; bound={(b.get("frameId"),b.get("polityId")) for b in bindings if isinstance(b,dict)}; docs={}
    def features(fid):
        if fid not in docs: docs[fid]=json.loads((FRAME_DIR/Path(frames[fid]["path"]).name).read_text(encoding="utf-8"))
        return docs[fid]["features"]
    def bind(fid,pid):
        if (fid,pid) in bound:return
        found=[]
        for f in features(fid):
            p=f.get("properties",{}); names={str(p.get(k)or"") for k in ("id","nameZh","nameEn","sourceName")}
            if names & aliases[pid]:found.append(p)
        if len(found)!=1:raise ValueError(f"{fid}/{pid}: { [x.get('id') for x in found] }")
        found[0]["polityDisplayNameZh"]=by_polity[pid]["nameZh"];bindings.append({"frameId":fid,"featureId":found[0]["id"],"polityId":pid});bound.add((fid,pid))
    def active(event,y,s):
        out=[]; point=(y,s)
        for p in presence.get("periods",[]):
            if event.get("timelinePeriodId") not in p.get("timelinePeriodIds",[]):continue
            a=(p.get("startYear"),p.get("startSequenceInYear",0));b=(p.get("endYear"),p.get("endSequenceInYear",0))
            if all(isinstance(x,int) for x in (*a,*b)) and a<=point and (point<=b if p.get("endInclusive") else point<b):out.append(p["polityId"])
        return unique(out)
    def view(event,vid,data):
        label,y,s,fid,focus=data; reps=active(event,y,s)
        for pid in unique(reps+focus):
            # Periods are only declared for source-supported map phases; make
            # their geometry binding explicit rather than relying on a prior
            # registry pass to have happened to visit this frame.
            if pid in aliases: bind(fid,pid)
        reps.extend(focus)
        reps=unique(reps);return {"id":vid,"label":label,"year":y,"snapshotYear":y,"snapshotSequenceInYear":s,"frameId":fid,"focusPolityIds":focus,"representedPolityIds":[p for p in reps if (fid,p) in bound]}

    # Periods begin only where this app has an event-year whole map with the
    # polity actually represented; no absent source geometry is silently assumed.
    wanted=[("tang-618-690","tang",["tang"],618,0,690,0,"唐","event_tang_002"),("wuzhou-690-705","wuzhou",["tang"],690,0,705,0,"武周","event_wuzhou_001"),("tang-restored-705-907","tang",["tang"],705,0,907,0,"唐","event_wuzhou_003"),("tuyuhun-tang-617-658","tuyuhun",["sui","tang"],617,0,658,0,"吐谷浑","event_tang_001"),("tibet-tang-626-842","tibetan_empire",["tang"],626,0,843,0,"吐蕃帝国","event_tang_003"),("nanzhao-tang-743-903","nanzhao",["tang"],743,0,903,0,"南诏","event_tang_020"),("tibetan-regions-tang-845-907","tibetan_regional_polities",["tang","five_dynasties_ten_kingdoms"],845,0,907,0,"吐蕃诸部","event_tang_037"),("dachanghe-905-928","dachanghe",["tang","five_dynasties_ten_kingdoms"],905,0,928,0,"大长和","event_tang_044")]
    for pid,pol,tls,sy,ss,ey,es,label,eid in wanted:
        row={"id":pid,"polityId":pol,"timelinePeriodIds":tls,"startYear":sy,"startSequenceInYear":ss,"endYear":ey,"endSequenceInYear":es,"endInclusive":False,"presenceMode":"continuous-regional-control","representationLabelZh":label,"transitionEventId":eid,"historicalBasis":f"{label}在此阶段的相关事件全图中持续呈现；其开始、名称更替与终止均按事件时点处理。"}
        upsert(presence.setdefault("periods",[]),row)

    for eid,s in specs.items():
        e=by_event[eid]; y,end,seq,timeline,primary,relations,people,mode,basis,*maps=s
        e.update({"year":y,"endYear":end,"sequenceInYear":seq,"timelinePeriodId":timeline,"primaryPolityId":primary,"polityRelations":relations,"involvedPolityIds":[x["polityId"] for x in relations],"participants":people,"territoryChange":{"mode":mode,"basisZh":basis}})
        e["relatedFigureIds"]=unique([f for f in e.get("relatedFigureIds",[]) if f in figure_ids]+[x["figureId"] for x in people if x.get("figureId")])
        if mode=="requires-before-after":
            before=view(e,eid+"-before",maps[0]);after=view(e,eid+"-after",maps[1]);e["mapViews"]={"default":after,"before":before,"after":after}
        else:e["mapViews"]={"default":view(e,eid+"-map",maps[0])}
    back={}
    for eid in specs:
        for p in by_event[eid].get("participants",[]):
            if p.get("figureId"):back.setdefault(p["figureId"],[]).append(eid)
    for f in figures:
        if f.get("id") in back:f["relatedEventIds"]=unique(list(f.get("relatedEventIds",[]))+back[f["id"]])
    compact=load("territories_gpt_compact.json");catalogue=compact.setdefault("featureCatalog",{}); compact_frames={r.get("id"):r for r in compact.get("frames",[]) if isinstance(r,dict)}
    for fid,d in docs.items():
        ids=[]
        for f in d["features"]:f["properties"]["catalogId"]=map_builder.canonical_key(f);catalogue[f["properties"]["catalogId"]]=f;ids.append(f["properties"]["catalogId"])
        if fid in compact_frames:compact_frames[fid]["catalogIds"]=ids
        (FRAME_DIR/Path(frames[fid]["path"]).name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    save("events_full.json",events);save("figures_full.json",figures);save("polities_full.json",polities);save("rulerships_full.json",rulers);save("territory_polity_bindings.json",bindings_doc);save("territorial_presence_periods.json",presence)
    (ASSETS/"territories_gpt_compact.json").write_text(json.dumps(compact,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print(json.dumps({"events":len(specs),"bindings":len(bindings)},ensure_ascii=False));return 0
if __name__=="__main__":raise SystemExit(main())
