import json
from pathlib import Path
out=Path('docs/adventures/blackmarsh/imports/undercastle/run-05')
def T(x): return {'text_id':x if x.startswith('bm.') else 'bmu.'+x}
def E(anchor,source='source.bmu.contracts',derivation='authored'): return [{'source':source,'anchor':anchor,'derivation':derivation}]
def ent(id,anchor,**kw): return dict(id=id,evidence=E(anchor),**kw)
def C(op,**kw): return dict(op=op,**kw)
def allc(*cs): return C('all',conditions=list(cs))
def anyc(*cs): return C('any',conditions=list(cs))
A=C('always')
def cf(id,value=True): return C('campaign_fact',fact=id,value=value)
def qs(q,*states): return C('quest_status',quest='quest.bmu.'+q,states=list(states))
def es(e,state='unresolved'): return C('encounter_status',encounter='encounter.bmu.'+e,state=state)
def lit(n=0): return C('carried_light',minimum_rounds=n,active=True)
def obs(r,n=1): return C('facts',facts=['observation.bmu.'+r],minimum=n,maximum=n)
def src(state): return C('source_state',source='source.bmu.papers',state=state)
def tf(t,tier,value=True): return C('trap_found',trap='trap.bmu.'+t,tier=tier,value=value)
def ta(t,value=True): return C('trap_armed',trap='trap.bmu.'+t,value=value)
def co(value=True): return C('container_open',container='container.bmu.strongbox',value=value)
def msg(text,when=A): return dict(when=when,text=T(text))
def trans(q,old,new): return C('transition_quest',quest='quest.bmu.'+q,from_states=old,to_state=new)
p=dict(format='adventure-candidate',schema_version=2,profile='authored-district-v2',id='blackmarsh_undercastle',campaign='blackmarsh',package_version=1,title=T('name.undercastle_site'),text_catalog='blackmarsh_undercastle',rules_pdf='rules/SRD_CC_v5.2.pdf',entry='loc.bmu.gate',party_size=4,entry_level=2,reward_review='UNDERCASTLE_CONTRACTS.md: full chart plus three neutralized encounters and papers awards 2700 party XP; from 325 each the quartet reaches 1000 each. Full route including strongbox grants 125 gp; partial stair/ossuary route grants 700 party XP and 20 gp. Traps grant no XP. Creature XP is awarded only through encounter events. Level-1 recommended parties remain admitted with a warning; entry_level describes the intended quartet, not an admission gate. Dax quality, torch packs, shared-party trap crossing, forcing and arena lighting are declared adaptations in the frozen contracts; no entry refill.')
p['sources']=[dict(id='source.bmu.'+id,path=path,sha256_lf=sha) for id,path,sha in [('manuscript','docs/adventures/blackmarsh/UNDERCASTLE.md','6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241'),('contracts','docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md','d888762ca8fef0a62c95fa94fea664501241129f437d8ca0bc3d219d012189d9'),('text','content/text/blackmarsh_undercastle.yaml','95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404')]]
p['extends']=[dict(package='blackmarsh_opening',package_version=1,sites=['site.bm.castle'],locations=[dict(id='loc.bm.'+r,site='site.bm.castle',name=T('bm.name.'+r)) for r in ['harbor','temple']],actors=[dict(id='actor.bm.mara',location='loc.bm.temple')],quests=[dict(id='quest.bm.survey',states=['full','partial','refused','abandoned'])],campaign_facts=[])]
p['campaign_facts']=[ent(id,'Quest and fact transitions',type='boolean') for id in ['fact.bm.temple_recommendation','fact.bmu.admitted']]
p['flags']=[ent('flag.bmu.potion_bought','Scene and text selection / Temple, admitted',initial=False)]
p['assets']=[ent('asset.bmu.map','Location graph',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle'],visibility='revealed_interior')]
p['sites']=[ent('site.bm.undercastle','Identity and ownership',name=T('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.map')]
p['locations']=[]
for room,light,desc in [('gate','bright','gate.description'),('dax','bright','dax.description'),('stair','dim','stair.description'),('ossuary','dark','ossuary.guarded'),('gallery','dark','gallery.dark'),('study','dark','study.dark'),('pens','dark','pens.guarded'),('chapel','dim','chapel.occupied')]:
    d=dict(fallback=T(desc),variants=[])
    if room in ['gallery','study']: d['variants']=[dict(when=lit(),text=T(room+'.lit'))]
    if room in ['ossuary','pens']: d['variants']=[dict(when=es(room,'combat'),text=T(room+'.cleared'))]
    if room=='chapel': d['variants']=[dict(when=es('loyalists',state),text=T('chapel.after_'+state)) for state in ['departed','combat']]
    kw=dict(site='site.bm.castle' if room in ['gate','dax'] else 'site.bm.undercastle',name=T('name.'+room),description=d,lighting=light,map_layer='exterior' if room in ['gate','dax'] else 'interior',initially_known=room in ['gate','dax'],map_reveal='on_visit',kindling_fire=False)
    if room=='stair': kw['rest']=dict(profile='existing_srd52_hub_rest',short_rest=True,long_rest_gp=None)
    p['locations'].append(ent('loc.bmu.'+room,'Location graph / '+room,**kw))
p['routes']=[]
for id,start,end,req,kind in [('harbor_gate','loc.bm.harbor','loc.bmu.gate',A,'local'),('harbor_dax','loc.bm.harbor','loc.bmu.dax',A,'local'),('gate_stair','loc.bmu.gate','loc.bmu.stair',cf('fact.bmu.admitted'),'passage'),('stair_ossuary','loc.bmu.stair','loc.bmu.ossuary',A,'local'),('ossuary_gallery','loc.bmu.ossuary','loc.bmu.gallery',es('ossuary','combat'),'local'),('ossuary_pens','loc.bmu.ossuary','loc.bmu.pens',es('ossuary','combat'),'local'),('ossuary_chapel','loc.bmu.ossuary','loc.bmu.chapel',es('ossuary','combat'),'local'),('gallery_study','loc.bmu.gallery','loc.bmu.study',A,'local')]:
    p['routes'].append(ent('route.bmu.'+id,'Location graph / '+id,start=start,end=end,outbound_label=T('choice.descend' if id=='gate_stair' else 'name.'+end.split('.')[-1]),return_label=T('bm.name.harbor' if start=='loc.bm.harbor' else 'name.'+start.split('.')[-1]),kind=kind,duration_rounds=10,bidirectional=True,requires=req))
p['actors']=[ent('actor.bmu.'+id,'Identity and ownership',location='loc.bmu.'+r,name=T('name.'+id)) for id,r in [('ilvaren','gate'),('wenna','dax'),('sefton','chapel')]]
for stem,count,r in [('skeleton',4,'ossuary'),('zombie',2,'ossuary'),('ghoul',2,'pens'),('loyalist',2,'chapel')]:
    for i in range(1,count+1):
        actor=ent('actor.bmu.'+stem+'_'+str(i),'Encounters and exact rules',location='loc.bmu.'+r)
        if stem=='loyalist': actor['name']=T('name.loyalist')
        p['actors'].append(actor)
p['quests']=[ent('quest.bmu.chart','Quest and fact transitions',title=T('quest.chart'),objective=T('objective.chart'),giver='actor.bmu.ilvaren',states=['unavailable','offered','active','full','partial','abandoned'],initial='unavailable',terminal=['full','partial','abandoned'],required_success=['full']),ent('quest.bmu.papers','Quest and fact transitions',title=T('quest.papers'),objective=T('objective.papers'),giver='actor.bmu.ilvaren',states=['unavailable','active','delivered'],initial='unavailable',terminal=['delivered'],required_success=['delivered'])]
rooms=['stair','ossuary','gallery','study','pens','chapel']
p['facts']=[ent('observation.bmu.'+r,'Quest and fact transitions / Room chart rules',text=T('observation.'+r)) for r in rooms]
p['items']=[ent('item.bmu.papers','Traps and the strongbox / item.bmu.papers',name=T('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0)]
p['item_sources']=[ent('source.bmu.papers','Traps and the strongbox / item.bmu.papers',location='loc.bmu.study',item='item.bmu.papers',initially_revealed=True,quantity=1,transferable=True,leave_policy='return_to_source')]
p['documents']=[ent('document.bmu.recommendation','Quest and fact transitions / request recommendation',location='loc.bmu.gate',text=T('document.recommendation'))]
p['rewards']=[ent('reward.bmu.chart','Reward and progression review',quest='quest.bmu.chart',policy='once_per_campaign_instance',variants=[dict(id='full',gp=60,party_xp=1200,quest_status='full'),dict(id='partial',gp=20,party_xp=400,quest_status='partial')]),ent('reward.bmu.papers','Reward and progression review',quest='quest.bmu.papers',consumes_source='source.bmu.papers',variants=[dict(id='delivered',gp=25,party_xp=300,quest_status='delivered')])]
p['encounters']=[]
for name,loc,xp,creatures in [('ossuary','ossuary',300,[('skeleton_'+str(i+1),'Skeleton',x,3,['shortbow','shortsword']) for i,x in enumerate([4,6,8,10])]+[('zombie_'+str(i+1),'Zombie',x,6,[]) for i,x in enumerate([5,9])]),('pens','pens',400,[('ghoul_'+str(i+1),'Ghoul',x,4,[]) for i,x in enumerate([5,9])]),('loyalists','chapel',500,[('sefton','Cultist Fanatic',7,2,['leather','holy_symbol']),('loyalist_1','Cultist',5,4,['leather','sickle']),('loyalist_2','Cultist',9,4,['leather','sickle'])])]:
    p['rewards'].append(ent('reward.bmu.'+name,'Encounters and exact rules / SRD XP',variants=[dict(id='neutralized',gp=0,party_xp=xp)]))
    p['encounters'].append(ent('encounter.bmu.'+name,'Encounters and exact rules',location='loc.bmu.'+loc,width=15,height=15,deployment='attacking',approach='S',combatants=[dict(actor='actor.bmu.'+actor,creature=dict(kind='srd',srd_ref=creature),x=x,y=y,facing='S',recoverable_gear=gear) for actor,creature,x,y,gear in creatures],trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+name,reward_variant='neutralized',recovery='explicit_precombat_campaign_and_party_checkpoint',noise_locations=['loc.bmu.study'] if name=='pens' else []))
p['caches']=[ent('cache.bmu.pens','Traps and the strongbox / cache.bmu.pens',location='loc.bmu.pens',perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='At most one missing useful item, or none; first lit charting only, no retry.')]
p['traps']=[ent('trap.bmu.statue','Traps and the strongbox / trap.bmu.statue',srd_trap='Fire-Casting Statue',location='loc.bmu.gallery',name=T('name.statue'),trigger=dict(kind='route',route='route.bmu.gallery_study'),targets='all_living_heroes',save=dict(ability='dexterity',dc=15),damage=dict(dice=2,die=10,damage_type='fire'),on_success='half_damage',reset='rearm',discovery=dict(skill='perception',policy='each_eligible_living_hero_best_total_repeatable',requires_light=True,tiers=[dict(id='glyph',minimum_total=10),dict(id='plate',minimum_total=15)]),disarm=[dict(id='deface',method='carried_item_class',requires_tier='glyph',classes=['slashing_weapon','piercing_weapon','thieves_tools']),dict(id='wedge',method='consume_item',requires_tier='plate',item='iron_spikes',quantity=1)],trigger_message=T('statue.fires'),warning=dict(tier='plate',text=T('warning.statue_cross')),adaptation='The party crosses together within the 15-foot Cone; the statue rearms after each crossing in either direction, rather than each turn. Detect Magic and Arcana study are not implemented or required.'),ent('trap.bmu.needle','Traps and the strongbox / container.bmu.strongbox',srd_trap='Poisoned Needle',location='loc.bmu.study',trigger=dict(kind='lock',container='container.bmu.strongbox'),targets='triggering_hero',save=dict(ability='constitution',dc=11),damage=dict(dice=1,die=10,damage_type='poison'),condition=dict(condition='poisoned',duration_rounds=600),on_success='half_damage',reset='inert_after_trigger',discovery=dict(skill='perception',policy='each_eligible_living_hero_best_total_repeatable',requires_light=True,tiers=[dict(id='needle',minimum_total=15)]),disarm=[dict(id='tools',method='tool_check',requires_tier='needle',tool='thieves_tools',ability='dexterity',skill='sleight_of_hand',dc=15,failure='trigger_on_hero')],trigger_message=T('box.needle_triggered'),adaptation='Exploration search by every eligible living hero; picking while armed triggers the needle on the picker before the lock check, regardless of its outcome; forcing bypasses it.')]
p['containers']=[ent('container.bmu.strongbox','Traps and the strongbox / container.bmu.strongbox',location='loc.bmu.study',name=T('name.strongbox'),lock=dict(tool='thieves_tools',ability='dexterity',skill='sleight_of_hand',dc=15),requires_light=True,trap='trap.bmu.needle',force=dict(method='no_roll',adaptation='Ten minutes of forcing abstracts Breaking Objects: iron AC 19, Small resilient 10 HP; no weapon attacks simulated and no needle trigger.',noise=dict(encounter='encounter.bmu.pens',warning=T('warning.force_box'))),contents=dict(gp=40,items=['potion_of_healing']),contents_policy='granted_on_open')]
p['shops']=[ent('shop.bmu.dax','Services / Dax Brothers',location='loc.bmu.dax',keeper='actor.bmu.wenna',markup_percent=120,rounding='ceil_whole_gp',quality='dax',stock_policy='unlimited',buys='srd_half_cost_floor_whole_gp',stock=[dict(item=i) for i in ['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']]+[dict(item='iron_spikes_10',name=T('name.iron_spikes')),dict(item='torches_5',name=T('name.torch_pack'))])]
p['services']=[ent('service.bmu.potions','Services / Temple potions',location='loc.bm.temple',item='potion_of_healing',price_gp=40,stock_policy='unlimited')]
p['accept_defeat']=dict(label=T('choice.accept_defeat'),confirmation=T('warning.accept_defeat'))
p['actions']=[]; p['scenes']=[]; p['obstacles']=[]
def action(id,loc,label,req=A,effects=None,messages=None,duration=0,speaker=None,once=False,confirmation=None,trigger='player',encounter=None):
    a=ent('action.bmu.'+id,'Scene and text selection / '+id,location=loc if loc.startswith('loc.') else 'loc.bmu.'+loc,label=T(label),requires=req,duration_rounds=duration,once=once,trigger=trigger,resolution=dict(kind='fixed',result=dict(effects=effects or [],messages=messages or [])))
    if speaker:a['speaker']=speaker if speaker.startswith('actor.') else 'actor.bmu.'+speaker
    if confirmation:a['confirmation']=T(confirmation)
    if encounter:a['encounter']='encounter.bmu.'+encounter
    p['actions'].append(a);return a['id']
def scene(id,loc,req=A,paragraphs=None,actions=None,speaker=None,on_talk=None):
    s=ent('scene.bmu.'+id,'Scene and text selection / '+id,location=loc if loc.startswith('loc.') else 'loc.bmu.'+loc,requires=req,paragraphs=[T(t) for t in (paragraphs or [])],actions=actions or [])
    if speaker:s['speaker']=speaker if speaker.startswith('actor.') else 'actor.bmu.'+speaker
    if on_talk:s['on_talk']=on_talk
    p['scenes'].append(s)
rec=cf('fact.bm.temple_recommendation'); admitted=cf('fact.bmu.admitted')
survey_good=C('quest_status',quest='quest.bm.survey',states=['full','partial'])
survey_bad=C('quest_status',quest='quest.bm.survey',states=['refused','abandoned'])
x=action('request_recommendation','loc.bm.temple','choice.request_recommendation',allc(survey_good,cf('fact.bm.temple_recommendation',False)),[C('set_campaign_fact',fact='fact.bm.temple_recommendation')],[msg('mara.recommendation'),msg('document.recommendation')],speaker='actor.bm.mara',once=True)
scene('recommendation','loc.bm.temple',allc(survey_good,cf('fact.bm.temple_recommendation',False)),actions=[x],speaker='actor.bm.mara')
x=action('ask_further_work','loc.bm.temple','choice.ask_further_work',survey_bad,messages=[msg('mara.no_recommendation')],speaker='actor.bm.mara')
scene('no_recommendation','loc.bm.temple',survey_bad,actions=[x],speaker='actor.bm.mara')
potionflag=C('flag',flag='flag.bmu.potion_bought',value=False)
x=action('buy_potion','loc.bm.temple','choice.buy_potion',admitted,[C('use_service',service='service.bmu.potions'),C('set_flag',flag='flag.bmu.potion_bought',value=True)],speaker='actor.bm.mara')
scene('potion_intro','loc.bm.temple',allc(admitted,potionflag),['mara.potions'],speaker='actor.bm.mara')
scene('potion_service','loc.bm.temple',admitted,actions=[x],speaker='actor.bm.mara')
for loc in ['gate','loc.bm.temple']:
    x=action('read_recommendation_'+loc.split('.')[-1],loc,'choice.read_recommendation',rec,messages=[msg('document.recommendation')])
    scene('letter_'+loc.split('.')[-1],loc,rec,actions=[x])
leave=action('leave_gate','gate','choice.leave')
scene('gate_no_letter','gate',cf('fact.bm.temple_recommendation',False),['ilvaren.no_letter'],[leave],speaker='ilvaren')
accept=action('accept_commission','gate','choice.accept_commission',allc(rec,qs('chart','offered')),[trans('chart',['offered'],'active'),trans('papers',['unavailable'],'active'),C('set_campaign_fact',fact='fact.bmu.admitted')],[msg('ilvaren.warning_novice',C('party_level_below',level=2)),msg('ilvaren.accepted')],speaker='ilvaren',once=True)
scene('gate_first_offer','gate',allc(rec,qs('chart','unavailable')),['ilvaren.offer'],[accept,leave],speaker='ilvaren',on_talk=[trans('chart',['unavailable'],'offered')])
scene('gate_offer','gate',allc(rec,qs('chart','offered')),['ilvaren.offer'],[accept,leave],speaker='ilvaren')
report_actions=[]
for state,minn,maxx,label,gp,xp in [('full',6,6,'report_full',60,1200),('partial',1,5,'report_partial',20,400),('abandoned',0,0,'abandon',0,0)]:
    req=allc(qs('chart','active'),C('facts',facts=['observation.bmu.'+r for r in rooms],minimum=minn,maximum=maxx))
    effects=[trans('chart',['active'],state)]
    if state!='abandoned': effects.append(C('claim_reward',event='reward.bmu.chart',variant=state))
    messages=[msg('ilvaren.'+state),msg('ilvaren.breach',obs('chapel')),msg('ending.'+state)]
    report_actions.append(action('report_'+state,'gate','choice.'+label,req,effects,messages,speaker='ilvaren',confirmation='warning.partial' if state=='partial' else 'warning.abandon' if state=='abandoned' else None,once=True))
deliver=action('deliver_papers','gate','choice.deliver_papers',allc(qs('papers','active'),src('carried')),[C('consume_source',source='source.bmu.papers'),trans('papers',['active'],'delivered'),C('claim_reward',event='reward.bmu.papers',variant='delivered')],[msg('ilvaren.papers')],speaker='ilvaren',once=True)
scene('gate_active','gate',qs('chart','active'),actions=report_actions+[deliver,leave],speaker='ilvaren')
scene('gate_settled','gate',qs('chart','full','partial','abandoned'),['ilvaren.repeat'],[deliver,leave],speaker='ilvaren')
quality=action('ask_quality','dax','choice.ask_quality',messages=[msg('wenna.quality')],speaker='wenna')
buyback=action('ask_buyback','dax','choice.ask_buyback',messages=[msg('wenna.buyback')],speaker='wenna')
scene('dax','dax',paragraphs=['wenna.welcome'],actions=[quality,buyback,action('leave_dax','dax','choice.leave')],speaker='wenna')
for name,loc in [('ossuary','ossuary'),('pens','pens'),('loyalists','chapel')]:
    attack=action('attack_'+name,loc,'choice.attack_'+name,es(name),[C('start_encounter',encounter='encounter.bmu.'+name)],confirmation='warning.attack_'+name)
    action('resolve_'+name,loc,'choice.attack_'+name,es(name),[C('resolve_encounter',encounter='encounter.bmu.'+name,method='combat')],trigger='combat_resolved',encounter=name)
    withdraw=action('withdraw_'+name,loc,'choice.withdraw',es(name))
    acts=[attack,withdraw]
    if name=='loyalists':
        depart=action('let_leave',loc,'choice.let_leave',es(name),[C('resolve_encounter',encounter='encounter.bmu.loyalists',method='departed')],[msg('sefton.departing')],speaker='sefton',once=True)
        acts=[depart]+acts
    scene(name+'_unresolved',loc,es(name),['sefton.first'] if name=='loyalists' else [],acts,speaker='sefton' if name=='loyalists' else None)
for room in rooms:
    conditions=[qs('chart','active'),obs(room,0)]
    if room in ['ossuary','pens']: conditions.append(es(room,'combat'))
    if room=='chapel': conditions.append(anyc(es('loyalists','combat'),es('loyalists','departed')))
    if room in ['ossuary','gallery','study','pens']: conditions.append(lit(10))
    effects=[C('learn',fact='observation.bmu.'+room)]
    messages=[msg('observation.'+room)]
    if room=='pens':
        effects.append(C('inspect_cache',cache='cache.bmu.pens'))
        messages.append(msg('cache.found',C('cache_revealed',cache='cache.bmu.pens',value=True)))
    x=action('chart_'+room,room,'choice.chart',allc(*conditions),effects,messages,duration=10,once=True)
    scene('chart_'+room,room,allc(*conditions),actions=[x])
    scene('known_chart_'+room,room,obs(room),['observation.'+room])
scene('papers_present','study',allc(lit(),src('available')),['papers.found'])
x=action('take_papers','study','choice.take_papers',allc(lit(),src('available'),qs('papers','active')),[C('take_source',source='source.bmu.papers')])
scene('papers_pickup','study',allc(lit(),src('available'),qs('papers','active')),actions=[x])
x=action('search_gallery','gallery','choice.search_gallery',lit(10),[C('search_trap',trap='trap.bmu.statue')],[msg('search.nothing',tf('statue','glyph',False)),msg('search.glyph',tf('statue','glyph')),msg('search.plate',tf('statue','plate'))],duration=10)
gallery=[x]
for method,tier,text in [('deface','glyph','statue.defaced'),('wedge','plate','statue.wedged')]:
    gallery.append(action(method,'gallery','choice.'+method,allc(lit(10),ta('statue'),tf('statue',tier)),[C('disarm_trap',trap='trap.bmu.statue',method=method)],[msg(text,ta('statue',False))],duration=10))
scene('gallery_devices','gallery',lit(),actions=gallery)
box=[]
box.append(action('search_box','study','choice.search_box',allc(lit(10),co(False)),[C('search_trap',trap='trap.bmu.needle')],[msg('box.search_nothing',tf('needle','needle',False)),msg('box.needle_found',tf('needle','needle'))],duration=10))
box.append(action('disarm_needle','study','choice.disarm_needle',allc(lit(10),co(False),ta('needle'),tf('needle','needle')),[C('disarm_trap',trap='trap.bmu.needle',method='tools')],duration=10))
box.append(action('pick_lock','study','choice.pick_lock',allc(lit(10),co(False)),[C('pick_lock',container='container.bmu.strongbox')],[msg('box.picked',co()),msg('box.pick_failed',co(False)),msg('box.contents',co())],duration=10))
box.append(action('force_box','study','choice.force_box',allc(lit(100),co(False)),[C('force_container',container='container.bmu.strongbox')],[msg('box.forced',co()),msg('box.contents',co())],duration=100))
scene('study_devices','study',lit(),actions=box)
# Emit JSON-compatible YAML without importing project modules or validation libraries.
notice='This work includes material from the System Reference Document 5.2 (\u201cSRD 5.2\u201d) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
(out/'candidate.yaml').write_text('# '+notice+'\n'+json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
