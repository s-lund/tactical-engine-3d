import json
from pathlib import Path
out=Path('C:/Users/big10/projects/tactical-engine/docs/adventures/blackmarsh/imports/undercastle-v3/run-03')
def t(s): return {'text_id':s if s.startswith('bm.') else 'bmu.'+s}
def ev(anchor,source='source.contracts',derivation='authored'): return [{'source':source,'anchor':anchor,'derivation':derivation}]
def ent(id,anchor,**kw): return dict(id=id,evidence=ev(anchor),**kw)
def loc(s): return 'loc.bmu.'+s
def aid(s): return 'action.bmu.'+s
def q(s,*states): return dict(op='quest_status',quest='quest.bmu.'+s,states=list(states))
def cf(s,value=True): return dict(op='campaign_fact',fact=s,value=value)
def light(n=0): return dict(op='carried_light',minimum_rounds=n,active=True)
def allc(*cs): return dict(op='all',conditions=list(cs))
def anyc(*cs): return dict(op='any',conditions=list(cs))
def enc(s,state='unresolved'): return dict(op='encounter_status',encounter='encounter.bmu.'+s,state=state)
def resolved(s): return anyc(enc(s,'combat'),enc(s,'departed'),enc(s,'peaceful'))
def count(fs,mi,ma): return dict(op='facts',facts=fs,minimum=mi,maximum=ma)
def source(state): return dict(op='source_state',source='source.bmu.papers',state=state)
def armed(tr,value=True): return dict(op='trap_armed',trap='trap.bmu.'+tr,value=value)
def found(tr,tier,value=True): return dict(op='trap_found',trap='trap.bmu.'+tr,tier=tier,value=value)
def opened(value=True): return dict(op='container_open',container='container.bmu.strongbox',value=value)
def effect(op,**kw): return dict(op=op,**kw)
def msg(s,when=None): return dict(when=when or always,text=t(s))
def transition(s,fr,to): return effect('transition_quest',quest='quest.bmu.'+s,from_states=[fr],to_state=to)
always={'op':'always'}
recommend=cf('fact.bm.temple_recommendation')
admitted=cf('fact.bmu.admitted')
rooms=['stair','ossuary','gallery','study','pens','chapel']
observations=['observation.bmu.'+r for r in rooms]
c=dict(format='adventure-candidate',schema_version=3,profile='authored-district-v3',id='blackmarsh_undercastle',campaign='blackmarsh',package_version=2,title=t('name.undercastle_site'),text_catalog='blackmarsh_undercastle',rules_pdf='rules/SRD_CC_v5.2.pdf',entry='loc.bm.harbor',party_size=4,entry_level=2,
reward_review='Intended quartet starts at level 2, about 350 XP each (325 without supplies); entry_level is advisory and admission has no level gate. Full chart with all encounters neutralized and papers yields 2700 party XP, or 675 each; at 325 this reaches 1000 XP. Peaceful loyalist departure earns the same 500 XP as combat. Full report 60 gp plus papers 25 gp, plus optional box collection 40 gp, totals 125 gp only when contents are collected. Partial stair/ossuary route grants 300 encounter XP plus 400 report XP and 20 gp. Abandonment awards nothing. Traps award no XP. Dax quality is a nonmagical, nonstacking +1 on weapon attacks and applicable tool checks, not armor or magic resistance bypass. Torches are bundled in fives for gp-only currency. Arena darkness is abstracted as party light; no arena obscurement simulation. No entry refill, respawn, forced advancement, cap change or countdown. Existing checkpoint recovery and shared event splitting apply.')
c['sources']=[{'id':'source.manuscript','path':'docs/adventures/blackmarsh/UNDERCASTLE.md','sha256_lf':'6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241'},{'id':'source.contracts','path':'docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md','sha256_lf':'989b56f1101ba5ec1a11d673caa87ba8d21ad5e57e80a8df06affb0f4a31969d'},{'id':'source.text','path':'content/text/blackmarsh_undercastle.yaml','sha256_lf':'95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404'}]
c['extends']=[dict(package='blackmarsh_opening',package_version=1,sites=['site.bm.castle'],locations=[dict(id='loc.bm.'+r,site='site.bm.castle',name=t('bm.name.'+r)) for r in ['harbor','temple']],actors=[dict(id='actor.bm.mara',location='loc.bm.temple')],quests=[dict(id='quest.bm.survey',states=['full','partial','refused','abandoned'])],campaign_facts=[])]
c['accept_defeat']=dict(label=t('choice.accept_defeat'),confirmation=t('warning.accept_defeat'),scope='campaign')
c['campaign_facts']=[ent(s,'Identity and ownership; Quest and fact transitions',type='boolean') for s in ['fact.bm.temple_recommendation','fact.bmu.admitted']]
c['flags']=[ent('flag.bmu.potions_greeted','Revision 2 clarifications: first conversation with Mara after admission',initial=False)]
c['facts']=[ent('observation.bmu.'+r,'Quest and fact transitions: observations and room chart rules',text=t('observation.'+r)) for r in rooms]
c['assets']=[ent('asset.bmu.undercastle_map','Location graph: public undercastle map shows entrance stair only',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle'],visibility='revealed_interior')]
c['sites']=[ent('site.bm.undercastle','Identity and ownership: establishment blackmarsh.town.01 within locale 0913',name=t('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.undercastle_map')]
c['locations']=[]
for r,lit,desc in [('gate','bright','gate.description'),('dax','bright','dax.description'),('stair','dim','stair.description'),('ossuary','dark','ossuary.guarded'),('gallery','dark','gallery.dark'),('study','dark','study.dark'),('pens','dark','pens.guarded'),('chapel','dim','chapel.occupied')]:
    d=dict(fallback=t(desc),variants=[])
    if r in ['gallery','study']: d['variants']=[dict(when=light(),text=t(r+'.lit'))]
    if r in ['ossuary','pens']: d['variants']=[dict(when=resolved(r),text=t(r+'.cleared'))]
    if r=='chapel': d['variants']=[dict(when=enc('loyalists','departed'),text=t('chapel.after_departed')),dict(when=enc('loyalists','combat'),text=t('chapel.after_combat'))]
    l=ent(loc(r),'Location graph; Scene and text selection: '+r,site='site.bm.castle' if r in ['gate','dax'] else 'site.bm.undercastle',name=t('name.'+r),description=d,lighting=lit,map_layer='exterior' if r in ['gate','dax'] else 'interior',initially_known=r in ['gate','dax'],map_reveal='on_visit')
    if r=='stair': l['rest']=dict(profile='existing_srd52_hub_rest',short_rest=True,long_rest_gp=None)
    c['locations'].append(l)
c['routes']=[]
for start,end,req in [('harbor','gate',always),('harbor','dax',always),('gate','stair',admitted),('stair','ossuary',always),('ossuary','gallery',resolved('ossuary')),('ossuary','pens',resolved('ossuary')),('ossuary','chapel',resolved('ossuary')),('gallery','study',always)]:
    c['routes'].append(ent('route.bmu.'+start+'_'+end,'Location graph: '+start+' to '+end,start='loc.bm.harbor' if start=='harbor' else loc(start),end=loc(end),outbound_label=t('choice.descend' if end=='stair' else 'name.'+end),return_label=t('bm.name.harbor' if start=='harbor' else 'name.'+start),kind='passage' if start=='gate' else 'local',duration_rounds=10,bidirectional=True,requires=req))
c['actors']=[ent('actor.bmu.'+s,'Identity and ownership: actors',location=loc(r),name=t('name.'+s)) for s,r in [('ilvaren','gate'),('wenna','dax'),('sefton','chapel')]]
for s,n,r in [('skeleton',4,'ossuary'),('zombie',2,'ossuary'),('ghoul',2,'pens'),('loyalist',2,'chapel')]:
    for i in range(1,n+1):
        a=ent('actor.bmu.'+s+'_'+str(i),'Encounters and exact rules: '+s,location=loc(r))
        if s=='loyalist': a['name']=t('name.loyalist')
        c['actors'].append(a)
c['quests']=[ent('quest.bmu.chart','Quest and fact transitions: chart commission',title=t('quest.chart'),objective=t('objective.chart'),giver='actor.bmu.ilvaren',states=['unavailable','offered','active','full','partial','abandoned'],initial='unavailable',terminal=['full','partial','abandoned'],required_success=['full']),ent('quest.bmu.papers','Quest and fact transitions: papers request independent of chart',title=t('quest.papers'),objective=t('objective.papers'),giver='actor.bmu.ilvaren',states=['unavailable','active','delivered'],initial='unavailable',terminal=['delivered'],required_success=['delivered'])]
c['rewards']=[ent('reward.bmu.chart','Quest and fact transitions: report rewards',quest='quest.bmu.chart',variants=[dict(id='full',gp=60,party_xp=1200,quest_status='full'),dict(id='partial',gp=20,party_xp=400,quest_status='partial')]),ent('reward.bmu.papers','Quest and fact transitions: papers reward',quest='quest.bmu.papers',consumes_source='source.bmu.papers',variants=[dict(id='delivered',gp=25,party_xp=300,quest_status='delivered')])]
for r,xp in [('ossuary',300),('pens',400),('loyalists',500)]: c['rewards'].append(ent('reward.bmu.'+r,'Encounters and exact rules: '+r+' neutralization XP',variants=[dict(id='resolved',gp=0,party_xp=xp)]))
c['encounters']=[]
for r,place,positions in [('ossuary','ossuary',[('skeleton_1','Skeleton',4,3,['shortbow','shortsword']),('skeleton_2','Skeleton',6,3,['shortbow','shortsword']),('skeleton_3','Skeleton',8,3,['shortbow','shortsword']),('skeleton_4','Skeleton',10,3,['shortbow','shortsword']),('zombie_1','Zombie',5,6,[]),('zombie_2','Zombie',9,6,[])]),('pens','pens',[('ghoul_1','Ghoul',5,4,[]),('ghoul_2','Ghoul',9,4,[])]),('loyalists','chapel',[('sefton','Cultist Fanatic',7,2,['leather','holy_symbol']),('loyalist_1','Cultist',5,4,['leather','sickle']),('loyalist_2','Cultist',9,4,['leather','sickle'])])]:
    c['encounters'].append(ent('encounter.bmu.'+r,'Encounters and exact rules: '+r+'; Recovery and acceptance',location=loc(place),width=15,height=15,deployment='attacking',approach='S',combatants=[dict(actor='actor.bmu.'+s,creature=dict(kind='srd',srd_ref=ref),x=x,y=y,facing='S',recoverable_gear=gear) for s,ref,x,y,gear in positions],noise_locations=[loc('study')] if r=='pens' else [],trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+r,reward_variant='resolved',recovery='explicit_precombat_campaign_and_party_checkpoint'))
c['items']=[ent('item.bmu.papers','Traps and the strongbox: item.bmu.papers',name=t('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0)]
c['item_sources']=[ent('source.bmu.papers','Revision 2 clarifications: working papers visible on lit study desk from first visit',location=loc('study'),item='item.bmu.papers',initially_revealed=True,quantity=1,transferable=True,leave_policy='return_to_source',visible_when=light())]
c['documents']=[ent('document.bmu.recommendation','Revision 2 clarifications: acquired portable recommendation; manuscript section 1',location=loc('gate'),text=t('document.recommendation'),available_when=recommend,portable=True)]
c['caches']=[ent('cache.bmu.pens','Traps and the strongbox: cache.bmu.pens; revision 2 charting after settlement',location=loc('pens'),perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='At most one missing useful item, or none; once on first lit charting after encounter resolution, including after partial settlement or abandonment. No retry.')]
c['traps']=[ent('trap.bmu.statue','Traps and the strongbox: Fire-Casting Statue; revision 2 continuing-light disarming',srd_trap='Fire-Casting Statue',name=t('name.statue'),location=loc('gallery'),trigger=dict(kind='route',route='route.bmu.gallery_study'),targets='all_living_heroes',save=dict(ability='dexterity',dc=15),damage=dict(dice=2,die=10,damage_type='fire'),on_success='half_damage',reset='rearm',adaptation='Exploration crossing of the gallery-study edge in either direction puts every living hero together in the 15-foot Cone. An armed statue fires on each crossing and rearms between crossings instead of each tactical turn. Search, defacing and wedging each take one minute and require carried light throughout; defacing or wedging permanently disarms.',discovery=dict(skill='perception',policy='each_eligible_living_hero_best_total_repeatable',requires_light=True,tiers=[dict(id='glyph',minimum_total=10),dict(id='plate',minimum_total=15)]),disarm=[dict(id='deface',method='carried_item_class',requires_tier='glyph',classes=['slashing_weapon','piercing_weapon','thieves_tools']),dict(id='wedge',method='consume_item',requires_tier='plate',item='iron_spikes',quantity=1)],trigger_message=t('statue.fires'),warning=dict(tier='plate',text=t('warning.statue_cross'))),ent('trap.bmu.needle','Traps and the strongbox: Poisoned Needle; revision 2 continuing-light disarm',srd_trap='Poisoned Needle',location=loc('study'),trigger=dict(kind='lock',container='container.bmu.strongbox'),targets='triggering_hero',save=dict(ability='constitution',dc=11),damage=dict(dice=1,die=10,damage_type='poison'),condition=dict(condition='poisoned',duration_rounds=600),on_success='half_damage',reset='inert_after_trigger',adaptation='The strongbox lock needle affects the selected tool user on failed disarming, or triggers before the pick-lock check while armed regardless of its result. It becomes inert after one trigger. Searches and tool actions are one-minute exploration intents with continuing carried light. Forcing takes ten minutes without triggering this needle; the failure condition lasts one hour.',discovery=dict(skill='perception',policy='each_eligible_living_hero_best_total_repeatable',requires_light=True,tiers=[dict(id='needle',minimum_total=15)]),disarm=[dict(id='tools',method='tool_check',requires_tier='needle',tool='thieves_tools',ability='dexterity',skill='sleight_of_hand',dc=15,failure='trigger_on_hero')],trigger_message=t('box.needle_triggered'))]
c['containers']=[ent('container.bmu.strongbox','Traps and the strongbox; Revision 2: opening and optional atomic collection are separate',location=loc('study'),name=t('name.strongbox'),lock=dict(tool='thieves_tools',ability='dexterity',skill='sleight_of_hand',dc=15),requires_light=True,trap='trap.bmu.needle',force=dict(method='no_roll',adaptation='Ten minutes of forcing abstracts SRD Breaking Objects for an iron Small resilient box (AC 19, 10 HP); no weapon attacks or needle trigger. Noise starts the unresolved pens encounter here; checkpoint precedes the forcing commit.',noise=dict(encounter='encounter.bmu.pens',warning=t('warning.force_box'))),contents=dict(gp=40,items=['potion_of_healing']),contents_policy='take_action')]
c['services']=[ent('service.bmu.potions','Services: Temple potions',location='loc.bm.temple',item='potion_of_healing',price_gp=40,stock_policy='unlimited')]
stock=['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']
c['shops']=[ent('shop.bmu.dax','Services: Dax Brothers stock and resale; revision 2 stock-only policy',location=loc('dax'),keeper='actor.bmu.wenna',markup_percent=120,rounding='ceil_whole_gp',quality='dax',stock_policy='unlimited',buys='srd_half_cost_floor_whole_gp',buys_scope='stock',stock=[dict(item=i) for i in stock]+[dict(item='iron_spikes_10',name=t('name.iron_spikes')),dict(item='torches_5',name=t('name.torch_pack'))])]
c['actions']=[]
c['scenes']=[]
def action(s,place,label,requires=always,duration=0,effects=None,messages=None,speaker=None,**kw):
    a=ent(aid(s),'Scene and text selection; Quest and fact transitions; Traps and the strongbox: '+s,location=place if place.startswith('loc.') else loc(place),label=t(label),requires=requires,duration_rounds=duration,resolution=dict(kind='fixed',result=dict(effects=effects or [],messages=messages or [])),**kw)
    if speaker: a['speaker']=speaker if speaker.startswith('actor.') else 'actor.bmu.'+speaker
    c['actions'].append(a)
    return aid(s)
def scene(s,place,requires=always,actions=None,paragraphs=None,speaker=None,**kw):
    x=ent('scene.bmu.'+s,'Scene and text selection; Revision 2 clarifications: '+s,location=place if place.startswith('loc.') else loc(place),requires=requires,actions=actions or [],paragraphs=[t(v) for v in (paragraphs or [])],**kw)
    if speaker: x['speaker']=speaker if speaker.startswith('actor.') else 'actor.bmu.'+speaker
    c['scenes'].append(x)
    return x
for place in ['gate','dax','stair','gallery','study','ossuary','pens','chapel']:
    action('leave_'+place,place,'choice.withdraw' if place in ['ossuary','pens','chapel'] else 'choice.leave',navigation=dict(kind='dismiss'))
req=allc(dict(op='quest_status',quest='quest.bm.survey',states=['full','partial']),cf('fact.bm.temple_recommendation',False))
action('request_recommendation','loc.bm.temple','choice.request_recommendation',req,effects=[effect('set_campaign_fact',fact='fact.bm.temple_recommendation')],messages=[msg('mara.recommendation')],speaker='actor.bm.mara',once=True)
scene('recommendation','loc.bm.temple',req,[aid('request_recommendation')],speaker='actor.bm.mara')
req=dict(op='quest_status',quest='quest.bm.survey',states=['refused','abandoned'])
action('ask_further_work','loc.bm.temple','choice.ask_further_work',req,messages=[msg('mara.no_recommendation')],speaker='actor.bm.mara')
scene('no_recommendation','loc.bm.temple',req,[aid('ask_further_work')],speaker='actor.bm.mara')
action('buy_potion','loc.bm.temple','choice.buy_potion',admitted,effects=[effect('use_service',service='service.bmu.potions')],speaker='actor.bm.mara')
scene('potions','loc.bm.temple',admitted,[aid('buy_potion')],speaker='actor.bm.mara',greeting=dict(seen_flag='flag.bmu.potions_greeted',text=t('mara.potions')))
for place in ['gate','loc.bm.temple']:
    key='read_recommendation_'+('temple' if place.startswith('loc.') else place)
    action(key,place,'choice.read_recommendation',recommend,navigation=dict(kind='document',document='document.bmu.recommendation'))
    scene(key,place,recommend,[aid(key)],speaker='actor.bm.mara' if place.startswith('loc.') else 'ilvaren')
scene('gate_no_letter','gate',cf('fact.bm.temple_recommendation',False),[aid('leave_gate')],['ilvaren.no_letter'],'ilvaren')
scene('gate_first_offer','gate',allc(recommend,q('chart','unavailable')),[aid('leave_gate')],['ilvaren.offer'],'ilvaren',on_talk=[transition('chart','unavailable','offered')])
action('accept_commission','gate','choice.accept_commission',allc(recommend,q('chart','offered')),effects=[transition('chart','offered','active'),transition('papers','unavailable','active'),effect('set_campaign_fact',fact='fact.bmu.admitted')],messages=[msg('ilvaren.warning_novice',dict(op='party_level_below',level=2)),msg('ilvaren.accepted')],speaker='ilvaren',once=True)
scene('gate_offered','gate',allc(recommend,q('chart','offered')),[aid('accept_commission'),aid('leave_gate')],['ilvaren.offer'],'ilvaren')
for status,mi,ma,gp in [('full',6,6,60),('partial',1,5,20),('abandoned',0,0,0)]:
    key='abandon' if status=='abandoned' else 'report_'+status
    effects=[transition('chart','active',status)]
    if status!='abandoned': effects.append(effect('claim_reward',event='reward.bmu.chart',variant=status))
    kw={'confirmation':t('warning.abandon' if status=='abandoned' else 'warning.partial')} if status!='full' else {}
    action(key,'gate','choice.'+key,allc(q('chart','active'),count(observations,mi,ma)),effects=effects,messages=[msg('ilvaren.'+status),msg('ilvaren.breach',count(['observation.bmu.chapel'],1,1)),msg('ending.'+status)],speaker='ilvaren',once=True,**kw)
action('deliver_papers','gate','choice.deliver_papers',allc(q('papers','active'),source('carried')),effects=[effect('consume_source',source='source.bmu.papers'),transition('papers','active','delivered'),effect('claim_reward',event='reward.bmu.papers',variant='delivered')],messages=[msg('ilvaren.papers')],speaker='ilvaren',once=True)
scene('gate_active','gate',q('chart','active'),[aid(s) for s in ['report_full','report_partial','abandon','deliver_papers','leave_gate']],speaker='ilvaren')
scene('gate_settled','gate',q('chart','full','partial','abandoned'),[aid('deliver_papers'),aid('leave_gate')],['ilvaren.repeat'],'ilvaren')
for which in ['quality','buyback']:
    action('ask_'+which,'dax','choice.ask_'+which,messages=[msg('wenna.'+which)],speaker='wenna')
scene('dax','dax',actions=[aid('ask_quality'),aid('ask_buyback'),aid('leave_dax')],paragraphs=['wenna.welcome'],speaker='wenna')
for r in rooms:
    reqs=[count(['observation.bmu.'+r],0,0)]
    if r in ['ossuary','pens']: reqs.append(resolved(r))
    if r=='chapel': reqs.append(resolved('loyalists'))
    if r in ['ossuary','gallery','study','pens']: reqs.append(light(10))
    effects=[effect('learn',fact='observation.bmu.'+r)]
    messages=[msg('observation.'+r)]
    if r=='pens':
        effects.append(effect('inspect_cache',cache='cache.bmu.pens'))
        messages.append(msg('cache.found',dict(op='cache_revealed',cache='cache.bmu.pens',value=True)))
    action('chart_'+r,r,'choice.chart',allc(*reqs),duration=10,effects=effects,messages=messages,once=True)
    scene('chart_'+r,r,allc(*reqs),[aid('chart_'+r)])
for r,place in [('ossuary','ossuary'),('pens','pens'),('loyalists','chapel')]:
    action('attack_'+r,place,'choice.attack_'+r,enc(r),effects=[effect('start_encounter',encounter='encounter.bmu.'+r)],confirmation=t('warning.attack_'+r))
    action('resolved_'+r,place,'choice.attack_'+r,enc(r),effects=[effect('resolve_encounter',encounter='encounter.bmu.'+r,method='combat')],trigger='combat_resolved',encounter='encounter.bmu.'+r,once=True)
    choices=[aid('attack_'+r),aid('leave_'+place)]
    if r=='loyalists':
        action('let_leave','chapel','choice.let_leave',enc(r),effects=[effect('resolve_encounter',encounter='encounter.bmu.loyalists',method='departed')],messages=[msg('sefton.departing')],speaker='sefton',once=True)
        choices.insert(0,aid('let_leave'))
    scene('encounter_'+r,place,enc(r),choices,['sefton.first'] if r=='loyalists' else [],'sefton' if r=='loyalists' else None)
action('search_gallery','gallery','choice.search_gallery',light(10),10,[effect('search_trap',trap='trap.bmu.statue')],[msg('search.nothing',found('statue','glyph',False)),msg('search.glyph',found('statue','glyph')),msg('search.plate',found('statue','plate'))])
for key,tier in [('deface','glyph'),('wedge','plate')]:
    action(key,'gallery','choice.'+key,allc(light(10),armed('statue'),found('statue',tier)),10,[effect('disarm_trap',trap='trap.bmu.statue',method=key)],[msg('statue.'+('defaced' if key=='deface' else 'wedged'),dict(op='trap_status',trap='trap.bmu.statue',state='disarmed'))])
scene('gallery_devices','gallery',light(),[aid(s) for s in ['search_gallery','deface','wedge','leave_gallery']])
action('search_box','study','choice.search_box',light(10),10,[effect('search_trap',trap='trap.bmu.needle')],[msg('box.search_nothing',found('needle','needle',False)),msg('box.needle_found',found('needle','needle'))])
action('disarm_needle','study','choice.disarm_needle',allc(light(10),armed('needle'),found('needle','needle')),10,[effect('disarm_trap',trap='trap.bmu.needle',method='tools')],[msg('box.needle_disarmed',dict(op='trap_status',trap='trap.bmu.needle',state='disarmed'))])
action('pick_lock','study','choice.pick_lock',allc(light(10),opened(False)),10,[effect('pick_lock',container='container.bmu.strongbox')],[msg('box.picked',opened()),msg('box.pick_failed',opened(False)),msg('box.contents',opened())])
action('force_box','study','choice.force_box',allc(light(100),opened(False)),100,[effect('force_container',container='container.bmu.strongbox')],[msg('box.forced',opened()),msg('box.contents',opened())])
scene('study_devices','study',light(),[aid(s) for s in ['search_box','disarm_needle','pick_lock','force_box','leave_study']])
action('take_papers','study','choice.take_papers',allc(light(),q('papers','active'),source('available')),effects=[effect('take_source',source='source.bmu.papers')])
scene('papers_available','study',allc(light(),source('available')),[aid('take_papers')],['papers.found'])
c['obstacles']=[]
notice='This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
# JSON is a YAML 1.2 serialization; no repository modules or validators are imported.
(out/'candidate.yaml').write_text('# '+notice+'\n'+json.dumps(c,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
report='''# BM13 revision-3 generator run 03

Raw blind generation only. No validator, evaluator, repository implementation, tests, development fixture, prior candidates or evaluations were read. No feedback-driven repair, further agents, model override, commit or push was performed. Shared filesystem scope is not OS isolation.

Model/settings: system context identifies GPT-6/Codex; exact model deployment identifier, sampling settings, reasoning setting and service tier are unavailable to this generator. No alternate model was requested or selected.

Read scope: run-03/prompt.md and packet/manifest.json; exactly the eleven packet files below, fully. Large catalog and schema reads were split, and compact lossless schema-object reads covered every definition and the root. One oversized output was truncated; the missing span was reread in bounded chunks. Packet directory listing was used only to locate these files. Linked documents were not followed.

1. docs/adventures/blackmarsh/UNDERCASTLE.md
2. docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md
3. content/text/blackmarsh_undercastle.yaml
4. docs/adventure-candidates/v3.schema.json
5. docs/adventure-candidates-v3.md
6. docs/adventure-candidates/authoring-guide-v2.md
7. docs/adventure-candidates/authoring-guide-v3.md
8. docs/adventure-candidates/authoring-guide-v4.md
9. docs/adventure-candidates/authoring-guide-v5.md
10. docs/adventures/blackmarsh/opening-extension-surface.json
11. docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V3.md

Only the first three are declared content sources, using manifest original paths and LF hashes. The helper serializes authored objects using isolated bundled Python and standard-library json/pathlib only; it performs no validation. candidate.yaml uses JSON-compatible YAML 1.2 plus a notice comment, UTF-8, LF. The helper is reproducibility metadata, not an additional content source.

Assumptions and mappings:

- Version-2 contracts supersede manuscript/catalog context; guides 4/5 supersede old first-purchase greeting and automatic-loot patterns. Entry is imported harbor. Entry-level 2 and party-size 4 describe intended entry, not a newly invented admission guard. The living novice warning is advisory.
- SRD creature references use the supplied stat-block names Skeleton, Zombie, Ghoul, Cultist and Cultist Fanatic. No statistics are fabricated. Device numbers are the explicit supplied contract numbers. Ten rounds represent one minute, 100 ten minutes, and 600 one hour.
- All eight movement edges cost ten rounds both ways. The stair edge retains admission after terminal reporting. Physical withdrawal uses the return route at its normal cost; menu dismissal itself changes no location or state.
- Documents are acquired through the recommendation fact and globally portable. The own gate location is only their provenance anchor. Local gate/temple rereads use typed document navigation. Acquisition prints only the recommendation dialogue.
- Mara's dedicated greeting flag is initially false and appears only in the greeting consumer. First talk after admission emits the service introduction once without requiring purchase.
- Every room chart action has its observation, room, encounter and continuing-light constraints with no active-quest requirement. Pens cache inspection is attached to the first successful lit chart, including after terminal chart settlement. No retries or extra payouts are authored.
- Searches remain repeatable after all discovery tiers and after trap disarm/trigger. Separate nonempty trap adaptations describe each exploration mapping. All three disarm actions require ten remaining rounds of carried light. Needle success uses the direct disarmed-status message predicate.
- Strongbox opening does not collect contents. Generic backend collection supplies atomic optional 40 gp plus potion to the selected eligible hero, once, at zero time. Papers source visibility and its found paragraph both require light; carried ownership persists independently.
- Dax resale is explicitly stock-only, with engine-owned price/quality exclusions. Campaign-scoped Accept defeat covers the joined opening combats without changing the opening package or legacy campaigns.
- Combat completion callbacks are separate from confirmed attack actions; peaceful departure uses the explicit departed resolution and only its departure message. Encounter reward and salvage are owned by the encounter. Chart and papers use separate terminal states and reward events; abandonment pays nothing.

Unrepresentable or consumer-dependent requirements:

- Literal single-click physical withdrawal cannot be encoded by dismiss/return_root/document navigation. The candidate dismisses the encounter menu and exposes the ordinary paid return route; integrated UI movement remains required.
- The schema has no general living-party predicate, explicit item-capacity predicate or tool-carry condition. Charting's living-party eligibility, device tool checks, delivery capacity, cancellation/staleness atomicity and optional combat decisions depend on the typed backend consumers; no fake flags or unsupported predicates are added.
- Precise art, map geometry, entrance-only public map masking, dark-room picture masking and final UI presentation are not executable through an asset request. The site map is pending visual review. The candidate does not certify art, UI registration, rest controls, save/restart, normal player journeys or deployed runtime support.
- The force-noise encounter declaration requests precommit campaign-and-party checkpoint recovery; clock/RNG restoration, moving the pens encounter to the study, exact SRD creature resolvers, enemy spellcasting and actor outcomes require the existing consumers. This generation does not inspect or certify their execution.
- Intended Fighter/Sorcerer/Cleric/Rogue composition and campaign progression beyond level four have no detailed enforcement field here. No class restriction, assigned level, admission minimum or cap is invented. Existing opening inn/temple rest policy stays dependency-owned.
- Buy/sell UI labels and Dax-quality property labeling have no authored shop text slot. The reviewed catalog assets remain available to their presentation consumer; no invented actions or fields are added to imply a UI operation.

No execution, solvability, source-fidelity validator, runtime, balance or visual acceptance claim is made. These are the raw outputs for independent evaluation.

'''+notice+'\n'
(out/'generation-report.md').write_text(report,encoding='utf-8',newline='\n')
