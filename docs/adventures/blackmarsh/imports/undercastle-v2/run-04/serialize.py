"""Run 04 raw candidate serializer. No repository imports or validation."""
import json
from pathlib import Path

OUT = Path(__file__).parent
def text(s): return {'text_id': s if s.startswith('bm.') else 'bmu.' + s}
def evidence(anchor, source='source.bmu.contracts', derivation='authored'):
    return [{'source': source, 'anchor': anchor, 'derivation': derivation}]
def entity(id, anchor, **fields): return dict(id=id, evidence=evidence(anchor), **fields)
def always(): return {'op':'always'}
def allof(*c): return {'op':'all','conditions':list(c)}
def anyof(*c): return {'op':'any','conditions':list(c)}
def cf(f, value=True): return {'op':'campaign_fact','fact':f,'value':value}
def qs(q,*states): return {'op':'quest_status','quest':'quest.bmu.'+q,'states':list(states)}
def es(e,state='combat'): return {'op':'encounter_status','encounter':'encounter.bmu.'+e,'state':state}
def light(n=0): return {'op':'carried_light','minimum_rounds':n,'active':True}
def facts(ids,lo,hi): return {'op':'facts','facts':ids,'minimum':lo,'maximum':hi}
def src(state): return {'op':'source_state','source':'source.bmu.papers','state':state}
def armed(t): return {'op':'trap_armed','trap':'trap.bmu.'+t,'value':True}
def found(t,tier,value=True): return {'op':'trap_found','trap':'trap.bmu.'+t,'tier':tier,'value':value}
def opened(value=True): return {'op':'container_open','container':'container.bmu.strongbox','value':value}
def msg(t,when=None): return {'when':when or always(),'text':text(t)}
def fx(op,**kw): return dict(op=op,**kw)
def trans(q,fr,to): return fx('transition_quest',quest='quest.bmu.'+q,from_states=[fr],to_state=to)

d=dict(format='adventure-candidate',schema_version=3,profile='authored-district-v3',id='blackmarsh_undercastle',campaign='blackmarsh',package_version=2,
       title=text('name.undercastle_site'),text_catalog='blackmarsh_undercastle',rules_pdf='rules/SRD_CC_v5.2.pdf',entry='loc.bm.harbor',party_size=4,entry_level=2,
       reward_review='UNDERCASTLE_CONTRACTS_V2.md, Reward and progression review: full chart plus all three neutralized encounters and papers gives 2700 party XP, split among four; 350 each becomes 1025 and 325 each becomes 1000. Full chart without papers gives 2400 party XP. Stair/ossuary partial gives 700 party XP including the ossuary. Zero-observation abandonment grants nothing. Full-route money is 60 gp chart + 25 gp papers + optional 40 gp strongbox collection. Traps grant no XP. Entry level 2 describes the intended party, not an admission gate; a recommended level-1 party is admitted and warned. Encounter arenas use carried-light abstraction, with no arena darkness, scenery, cover or elevation. No travel or entry refill; no countdown or imposed level advancement.')
d['sources']=[
 {'id':'source.bmu.manuscript','path':'docs/adventures/blackmarsh/UNDERCASTLE.md','sha256_lf':'6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241'},
 {'id':'source.bmu.contracts','path':'docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md','sha256_lf':'989b56f1101ba5ec1a11d673caa87ba8d21ad5e57e80a8df06affb0f4a31969d'},
 {'id':'source.bmu.text','path':'content/text/blackmarsh_undercastle.yaml','sha256_lf':'95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404'}]
d['extends']=[dict(package='blackmarsh_opening',package_version=1,sites=['site.bm.castle'],locations=[
 dict(id='loc.bm.harbor',site='site.bm.castle',name=text('bm.name.harbor')),
 dict(id='loc.bm.temple',site='site.bm.castle',name=text('bm.name.temple'))],actors=[dict(id='actor.bm.mara',location='loc.bm.temple')],quests=[dict(id='quest.bm.survey',states=['full','partial','refused','abandoned'])],campaign_facts=[])]
d['accept_defeat']=dict(label=text('choice.accept_defeat'),confirmation=text('warning.accept_defeat'),scope='campaign')
d['assets']=[entity('asset.bmu.undercastle_map','Location graph: public undercastle map shows the entrance stair only',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle','loc.bmu.stair'],visibility='revealed_interior')]
d['sites']=[entity('site.bm.undercastle','Identity and ownership: establishment blackmarsh.town.01, locale 0913',name=text('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.undercastle_map')]
d['campaign_facts']=[entity(f,'Identity and ownership; Quest and fact transitions',type='boolean') for f in ['fact.bm.temple_recommendation','fact.bmu.admitted']]
d['flags']=[entity('flag.bmu.potions_greeting_seen','Revision 2 clarifications: first conversation with Mara after admission',initial=False)]
rooms=['stair','ossuary','gallery','study','pens','chapel']
observations=['observation.bmu.'+r for r in rooms]
d['facts']=[entity(o,'Quest and fact transitions: Observations; Room chart rules',text=text('observation.'+r)) for r,o in zip(rooms,observations)]
d['locations']=[]
descs={'gate':'gate.description','dax':'dax.description','stair':'stair.description','ossuary':'ossuary.guarded','gallery':'gallery.dark','study':'study.dark','pens':'pens.guarded','chapel':'chapel.occupied'}
for r in ['gate','dax']+rooms:
    desc=dict(fallback=text(descs[r]),variants=[])
    if r in ['gallery','study']: desc['variants']=[dict(when=light(),text=text(r+'.lit'))]
    if r in ['ossuary','pens']: desc['variants']=[dict(when=es(r),text=text(r+'.cleared'))]
    if r=='chapel': desc['variants']=[dict(when=es('loyalists','departed'),text=text('chapel.after_departed')),dict(when=es('loyalists'),text=text('chapel.after_combat'))]
    loc=entity('loc.bmu.'+r,'Location graph; Scene and text selection: '+r,site='site.bm.castle' if r in ['gate','dax'] else 'site.bm.undercastle',name=text('name.'+r),description=desc,lighting='bright' if r in ['gate','dax'] else ('dim' if r in ['stair','chapel'] else 'dark'),map_layer='exterior' if r in ['gate','dax'] else 'interior',initially_known=r in ['gate','dax'],map_reveal='on_visit',kindling_fire=False)
    if r=='stair': loc['rest']=dict(profile='existing_srd52_hub_rest',short_rest=True,long_rest_gp=None)
    d['locations'].append(loc)
d['routes']=[]
edges=[('loc.bm.harbor','gate'),('loc.bm.harbor','dax'),('gate','stair'),('stair','ossuary'),('ossuary','gallery'),('ossuary','pens'),('ossuary','chapel'),('gallery','study')]
for a,b in edges:
    start=a if a.startswith('loc.') else 'loc.bmu.'+a
    key=('harbor' if a.startswith('loc.') else a)+'_'+b
    cond=cf('fact.bmu.admitted') if a=='gate' else es('ossuary') if a=='ossuary' else always()
    d['routes'].append(entity('route.bmu.'+key,'Location graph: '+a+' <-> '+b,start=start,end='loc.bmu.'+b,outbound_label=text('choice.descend' if a=='gate' else 'name.'+b),return_label=text('bm.name.harbor' if a.startswith('loc.') else 'name.'+a),kind='passage' if a=='gate' else 'local',duration_rounds=10,bidirectional=True,requires=cond))
d['actors']=[]
for who,room in [('ilvaren','gate'),('wenna','dax'),('sefton','chapel'),('loyalist_1','chapel'),('loyalist_2','chapel')]:
    d['actors'].append(entity('actor.bmu.'+who,'Identity and ownership: Actors',location='loc.bmu.'+room,name=text('name.loyalist' if who.startswith('loyalist') else 'name.'+who)))
for kind,n,room in [('skeleton',4,'ossuary'),('zombie',2,'ossuary'),('ghoul',2,'pens')]:
    for i in range(1,n+1): d['actors'].append(entity(f'actor.bmu.{kind}_{i}','Encounters and exact rules: '+kind,location='loc.bmu.'+room))
d['quests']=[entity('quest.bmu.chart','Quest and fact transitions: chart commission',title=text('quest.chart'),objective=text('objective.chart'),giver='actor.bmu.ilvaren',states=['unavailable','offered','active','full','partial','abandoned'],initial='unavailable',terminal=['full','partial','abandoned'],required_success=['full']),entity('quest.bmu.papers','Quest and fact transitions: independent papers request',title=text('quest.papers'),objective=text('objective.papers'),giver='actor.bmu.ilvaren',states=['unavailable','active','delivered'],initial='unavailable',terminal=['delivered'],required_success=['delivered'])]
d['items']=[entity('item.bmu.papers','Traps and the strongbox: item.bmu.papers',name=text('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0)]
d['item_sources']=[entity('source.bmu.papers','Revision 2 clarifications: working papers listed on lit study desk; Traps and the strongbox',location='loc.bmu.study',item='item.bmu.papers',quantity=1,initially_revealed=True,visible_when=light(),transferable=True,leave_policy='return_to_source')]
d['documents']=[entity('document.bmu.recommendation','Revision 2 clarifications: acquired recommendation available anywhere; Quest and fact transitions',location='loc.bmu.gate',text=text('document.recommendation'),available_when=cf('fact.bm.temple_recommendation'),portable=True)]
d['rewards']=[entity('reward.bmu.chart','Quest and fact transitions; Reward and progression review',quest='quest.bmu.chart',policy='once_per_campaign_instance',variants=[dict(id='full',gp=60,party_xp=1200,quest_status='full'),dict(id='partial',gp=20,party_xp=400,quest_status='partial')]),entity('reward.bmu.papers','Quest and fact transitions; Reward and progression review',quest='quest.bmu.papers',consumes_source='source.bmu.papers',policy='once_per_campaign_instance',variants=[dict(id='delivered',gp=25,party_xp=300,quest_status='delivered')])]
for e,xp in [('ossuary',300),('pens',400),('loyalists',500)]: d['rewards'].append(entity('reward.bmu.'+e,'Encounters and exact rules: XP once for defeating or neutralizing '+e,policy='once_per_campaign_instance',variants=[dict(id='resolved',gp=0,party_xp=xp)]))
d['encounters']=[]
def combatant(a,kind,x,y,gear): return dict(actor='actor.bmu.'+a,creature=dict(kind='srd',srd_ref=kind),x=x,y=y,facing='S',recoverable_gear=gear)
rosters={
 'ossuary':[combatant('skeleton_'+str(i+1),'Skeleton',x,3,['shortbow','shortsword']) for i,x in enumerate([4,6,8,10])]+[combatant('zombie_'+str(i+1),'Zombie',x,6,[]) for i,x in enumerate([5,9])],
 'pens':[combatant('ghoul_'+str(i+1),'Ghoul',x,4,[]) for i,x in enumerate([5,9])],
 'loyalists':[combatant('sefton','Cultist Fanatic',7,2,['leather','holy_symbol']),combatant('loyalist_1','Cultist',5,4,['leather','sickle']),combatant('loyalist_2','Cultist',9,4,['leather','sickle'])]}
for e,roster in rosters.items():
    d['encounters'].append(entity('encounter.bmu.'+e,'Encounters and exact rules: '+e,location='loc.bmu.'+('chapel' if e=='loyalists' else e),width=15,height=15,deployment='attacking',approach='S',combatants=roster,trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+e,reward_variant='resolved',recovery='explicit_precombat_campaign_and_party_checkpoint',noise_locations=['loc.bmu.study'] if e=='pens' else []))
d['caches']=[entity('cache.bmu.pens','Traps and the strongbox: cache.bmu.pens; Revision 2 clarifications: charting after settlement',location='loc.bmu.pens',perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='First lit chart after the pens encounter is resolved, including after partial reporting or abandonment. One useful missing item or none; rolls and selection persist without retry.')]
discovery=lambda tiers:dict(skill='perception',policy='each_eligible_living_hero_best_total_repeatable',requires_light=True,tiers=[dict(id=i,minimum_total=n) for i,n in tiers])
d['traps']=[entity('trap.bmu.statue','Traps and the strongbox: trap.bmu.statue; Revision 2 clarifications',srd_trap='Fire-Casting Statue',location='loc.bmu.gallery',name=text('name.statue'),trigger=dict(kind='route',route='route.bmu.gallery_study'),targets='all_living_heroes',save=dict(ability='dexterity',dc=15),damage=dict(dice=2,die=10,damage_type='fire'),on_success='half_damage',reset='rearm',discovery=discovery([('glyph',10),('plate',15)]),disarm=[dict(id='deface',method='carried_item_class',requires_tier='glyph',classes=['slashing_weapon','piercing_weapon','thieves_tools']),dict(id='wedge',method='consume_item',requires_tier='plate',item='iron_spikes',quantity=1)],trigger_message=text('statue.fires'),warning=dict(tier='plate',text=text('warning.statue_cross')),adaptation='SRD 5.2 Gameplay Toolbox -> Traps -> Fire-Casting Statue: party crosses together inside the 15-foot Cone; triggers in either direction on each armed crossing and resets between crossings, rather than tactical turns. Detect Magic and Arcana study are not implemented. Searches repeat and retain best discovery even after disarming; disarm actions require carried light throughout their minute.'),entity('trap.bmu.needle','Traps and the strongbox: trap.bmu.needle; Revision 2 clarifications',srd_trap='Poisoned Needle',location='loc.bmu.study',trigger=dict(kind='lock',container='container.bmu.strongbox'),targets='triggering_hero',save=dict(ability='constitution',dc=11),damage=dict(dice=1,die=10,damage_type='poison'),condition=dict(condition='poisoned',duration_rounds=600),on_success='half_damage',reset='inert_after_trigger',discovery=discovery([('needle',15)]),disarm=[dict(id='disarm',method='tool_check',requires_tier='needle',tool='thieves_tools',ability='dexterity',skill='sleight_of_hand',dc=15,failure='trigger_on_hero')],trigger_message=text('box.needle_triggered'),adaptation='SRD 5.2 Gameplay Toolbox -> Traps -> Poisoned Needle: exploration lock interaction; failed disarm and armed lock picking trigger on the selected hero, and the trap is then inert. Carried light is required throughout each search/disarm minute. Repeatable searches retain best discovery after discovery, disarm or triggering.')]
d['containers']=[entity('container.bmu.strongbox','Traps and the strongbox: container.bmu.strongbox; Revision 2 clarifications: optional atomic collection',location='loc.bmu.study',name=text('name.strongbox'),lock=dict(tool='thieves_tools',ability='dexterity',skill='sleight_of_hand',dc=15),requires_light=True,trap='trap.bmu.needle',force=dict(method='no_roll',adaptation='Ten minutes, no roll, any living party. Abstracts SRD 5.2 Breaking Objects: iron AC 19, Small resilient 10 HP; no weapon attacks simulated. Does not trigger the needle.',noise=dict(encounter='encounter.bmu.pens',warning=text('warning.force_box'))),contents=dict(gp=40,items=['potion_of_healing']),contents_policy='take_action')]
d['services']=[entity('service.bmu.potions','Services: Temple potions',location='loc.bm.temple',item='potion_of_healing',price_gp=40,stock_policy='unlimited')]
stock=['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']
d['shops']=[entity('shop.bmu.dax','Services: Dax Brothers stock table and selling; Revision 2 clarifications: stock-only resale',location='loc.bmu.dax',keeper='actor.bmu.wenna',markup_percent=120,rounding='ceil_whole_gp',stock=[dict(item=i) for i in stock]+[dict(item='iron_spikes_10',name=text('name.iron_spikes')),dict(item='torches_5',name=text('name.torch_pack'))],stock_policy='unlimited',quality='dax',buys='srd_half_cost_floor_whole_gp',buys_scope='stock')]
d['obstacles']=[]
d['actions']=[]
d['scenes']=[]
def action(id,loc,label,requires=None,effects=None,messages=None,minutes=0,speaker=None,once=False,confirmation=None,navigation=None,trigger='player',encounter=None,anchor='Scene and text selection; Quest and fact transitions'):
    a=entity('action.bmu.'+id,anchor,location=loc if loc.startswith('loc.') else 'loc.bmu.'+loc,label=text(label),requires=requires or always(),duration_rounds=minutes*10,once=once,trigger=trigger,resolution=dict(kind='fixed',result=dict(effects=effects or [],messages=messages or [])))
    if speaker: a['speaker']=speaker if speaker.startswith('actor.') else 'actor.bmu.'+speaker
    if confirmation: a['confirmation']=text(confirmation)
    if navigation: a['navigation']=navigation
    if encounter: a['encounter']='encounter.bmu.'+encounter
    d['actions'].append(a)
    return a['id']
def scene(id,loc,requires=None,paragraphs=None,actions=None,speaker=None,on_talk=None,greeting=None,anchor='Scene and text selection'):
    s=entity('scene.bmu.'+id,anchor,location=loc if loc.startswith('loc.') else 'loc.bmu.'+loc,requires=requires or always(),paragraphs=[text(p) for p in (paragraphs or [])],actions=actions or [])
    if speaker: s['speaker']=speaker if speaker.startswith('actor.') else 'actor.bmu.'+speaker
    if on_talk: s['on_talk']=on_talk
    if greeting: s['greeting']=greeting
    d['scenes'].append(s)
    return s

recommendation=cf('fact.bm.temple_recommendation')
admitted=cf('fact.bmu.admitted')
eligible_survey=dict(op='quest_status',quest='quest.bm.survey',states=['full','partial'])
denied_survey=dict(op='quest_status',quest='quest.bm.survey',states=['refused','abandoned'])
req=allof(eligible_survey,cf('fact.bm.temple_recommendation',False))
a=action('request_recommendation','loc.bm.temple','choice.request_recommendation',req,[fx('set_campaign_fact',fact='fact.bm.temple_recommendation')],[msg('mara.recommendation')],speaker='actor.bm.mara',once=True)
scene('temple_recommendation','loc.bm.temple',req,actions=[a],speaker='actor.bm.mara')
a=action('ask_further_work','loc.bm.temple','choice.ask_further_work',denied_survey,messages=[msg('mara.no_recommendation')],speaker='actor.bm.mara')
scene('temple_no_recommendation','loc.bm.temple',denied_survey,actions=[a],speaker='actor.bm.mara')
a=action('buy_potion','loc.bm.temple','choice.buy_potion',admitted,[fx('use_service',service='service.bmu.potions')],speaker='actor.bm.mara')
scene('temple_potions','loc.bm.temple',admitted,actions=[a],speaker='actor.bm.mara',greeting=dict(seen_flag='flag.bmu.potions_greeting_seen',text=text('mara.potions')),anchor='Revision 2 clarifications: first conversation greeting; Services')
for loc in ['loc.bm.temple','gate']:
    key='temple' if loc.startswith('loc.') else loc
    a=action('read_recommendation_'+key,loc,'choice.read_recommendation',recommendation,navigation=dict(kind='document',document='document.bmu.recommendation'))
    scene('read_recommendation_'+key,loc,recommendation,actions=[a])
leave_gate=action('leave_gate','gate','choice.leave',navigation=dict(kind='dismiss'))
scene('gate_no_letter','gate',cf('fact.bm.temple_recommendation',False),['ilvaren.no_letter'],[leave_gate],speaker='ilvaren')
accept=action('accept_commission','gate','choice.accept_commission',allof(recommendation,qs('chart','offered')),[trans('chart','offered','active'),trans('papers','unavailable','active'),fx('set_campaign_fact',fact='fact.bmu.admitted')],[msg('ilvaren.warning_novice',dict(op='party_level_below',level=2)),msg('ilvaren.accepted')],speaker='ilvaren',once=True)
scene('gate_first_offer','gate',allof(recommendation,qs('chart','unavailable')),['ilvaren.offer'],[accept,leave_gate],speaker='ilvaren',on_talk=[trans('chart','unavailable','offered')])
scene('gate_offered','gate',allof(recommendation,qs('chart','offered')),['ilvaren.offer'],[accept,leave_gate],speaker='ilvaren')
report_ids=[]
for state,lo,hi,label in [('full',6,6,'report_full'),('partial',1,5,'report_partial'),('abandoned',0,0,'abandon')]:
    eff=[trans('chart','active',state)]
    if state!='abandoned': eff.append(fx('claim_reward',event='reward.bmu.chart',variant=state))
    messages=[msg('ilvaren.'+state),msg('ilvaren.breach',facts(['observation.bmu.chapel'],1,1)),msg('ending.'+state)]
    report_ids.append(action('report_'+state,'gate','choice.'+label,allof(qs('chart','active'),facts(observations,lo,hi)),eff,messages,speaker='ilvaren',once=True,confirmation='warning.'+('abandon' if state=='abandoned' else 'partial') if state!='full' else None))
delivery=action('deliver_papers','gate','choice.deliver_papers',allof(qs('papers','active'),src('carried')),[fx('consume_source',source='source.bmu.papers'),trans('papers','active','delivered'),fx('claim_reward',event='reward.bmu.papers',variant='delivered')],[msg('ilvaren.papers')],speaker='ilvaren',once=True)
scene('gate_active','gate',qs('chart','active'),actions=report_ids+[delivery,leave_gate],speaker='ilvaren')
scene('gate_settled','gate',qs('chart','full','partial','abandoned'),['ilvaren.repeat'],[delivery,leave_gate],speaker='ilvaren')
quality=action('ask_quality','dax','choice.ask_quality',messages=[msg('wenna.quality')],speaker='wenna')
buyback=action('ask_buyback','dax','choice.ask_buyback',messages=[msg('wenna.buyback')],speaker='wenna')
leave_dax=action('leave_dax','dax','choice.leave',navigation=dict(kind='dismiss'))
scene('dax','dax',paragraphs=['wenna.welcome'],actions=[quality,buyback,leave_dax],speaker='wenna')
for r in rooms:
    obs='observation.bmu.'+r
    requirements=[facts([obs],0,0)]
    if r in ['ossuary','pens']: requirements.append(es(r))
    if r=='chapel': requirements.append(anyof(es('loyalists'),es('loyalists','departed')))
    if r in ['ossuary','gallery','study','pens']: requirements.append(light(10))
    cond=allof(*requirements)
    eff=[fx('learn',fact=obs)]
    messages=[msg('observation.'+r)]
    if r=='pens':
        eff.append(fx('inspect_cache',cache='cache.bmu.pens'))
        messages.append(msg('cache.found',dict(op='cache_revealed',cache='cache.bmu.pens',value=True)))
    a=action('chart_'+r,r,'choice.chart',cond,eff,messages,minutes=1,once=True,anchor='Quest and fact transitions: Room chart rules; Revision 2 clarifications: chart after terminal settlement')
    scene('chart_'+r,r,cond,actions=[a],anchor='Quest and fact transitions: Room chart rules; Revision 2 clarifications')
for e,room in [('ossuary','ossuary'),('pens','pens'),('loyalists','chapel')]:
    cond=es(e,'unresolved')
    attack=action('attack_'+e,room,'choice.attack_'+e,cond,[fx('start_encounter',encounter='encounter.bmu.'+e)],confirmation='warning.attack_'+e,anchor='Encounters and exact rules: confirmed attack, withdrawal and completion')
    withdraw=action('withdraw_'+e,room,'choice.withdraw',cond,navigation=dict(kind='dismiss'),anchor='Scene and text selection: precombat withdrawal')
    choices=[attack,withdraw]
    if e=='loyalists':
        depart=action('let_loyalists_leave',room,'choice.let_leave',cond,[fx('resolve_encounter',encounter='encounter.bmu.loyalists',method='departed')],[msg('sefton.departing')],speaker='sefton',once=True,anchor='Revision 2 clarifications: loyalist departure; Encounters and exact rules')
        choices=[depart,attack,withdraw]
    scene('encounter_'+e,room,cond,paragraphs=['sefton.first'] if e=='loyalists' else [],actions=choices,speaker='sefton' if e=='loyalists' else None)
    action('resolve_'+e,room,'choice.attack_'+e,cond,[fx('resolve_encounter',encounter='encounter.bmu.'+e,method='combat')],trigger='combat_resolved',encounter=e,anchor='Encounters and exact rules: resolution owns the single reward event')

search_gallery=action('search_gallery','gallery','choice.search_gallery',light(10),[fx('search_trap',trap='trap.bmu.statue')],[msg('search.nothing',found('statue','glyph',False)),msg('search.glyph',found('statue','glyph')),msg('search.plate',found('statue','plate'))],minutes=1,anchor='Revision 2 clarifications: repeatable searches; Traps and the strongbox: statue search')
deface=action('deface','gallery','choice.deface',allof(light(10),armed('statue'),found('statue','glyph')),[fx('disarm_trap',trap='trap.bmu.statue',method='deface')],[msg('statue.defaced',dict(op='trap_status',trap='trap.bmu.statue',state='disarmed'))],minutes=1,anchor='Revision 2 clarifications: continuing light; Traps and the strongbox: deface')
wedge=action('wedge','gallery','choice.wedge',allof(light(10),armed('statue'),found('statue','plate')),[fx('disarm_trap',trap='trap.bmu.statue',method='wedge')],[msg('statue.wedged',dict(op='trap_status',trap='trap.bmu.statue',state='disarmed'))],minutes=1,anchor='Revision 2 clarifications: continuing light; Traps and the strongbox: wedge')
scene('gallery_devices','gallery',light(),actions=[search_gallery,deface,wedge])
search_box=action('search_box','study','choice.search_box',light(10),[fx('search_trap',trap='trap.bmu.needle')],[msg('box.search_nothing',found('needle','needle',False)),msg('box.needle_found',found('needle','needle'))],minutes=1,anchor='Revision 2 clarifications: repeatable searches; Traps and the strongbox: box search')
disarm=action('disarm_needle','study','choice.disarm_needle',allof(light(10),armed('needle'),found('needle','needle')),[fx('disarm_trap',trap='trap.bmu.needle',method='disarm')],[msg('box.needle_disarmed',dict(op='trap_status',trap='trap.bmu.needle',state='disarmed'))],minutes=1,anchor='Revision 2 clarifications: continuing light and needle-success copy; Traps and the strongbox')
pick=action('pick_lock','study','choice.pick_lock',allof(light(10),opened(False)),[fx('pick_lock',container='container.bmu.strongbox')],[msg('box.picked',opened()),msg('box.pick_failed',opened(False)),msg('box.contents',opened())],minutes=1,anchor='Revision 2 clarifications: optional contents; Traps and the strongbox: pick lock')
force=action('force_box','study','choice.force_box',allof(light(100),opened(False)),[fx('force_container',container='container.bmu.strongbox')],[msg('box.forced',opened()),msg('box.contents',opened())],minutes=10,anchor='Revision 2 clarifications: optional contents; Traps and the strongbox: force open and noise')
scene('study_devices','study',light(),actions=[search_box,disarm,pick,force])
papers_condition=allof(light(),src('available'))
take_papers=action('take_papers','study','choice.take_papers',allof(papers_condition,qs('papers','active')),[fx('take_source',source='source.bmu.papers')],anchor='Revision 2 clarifications: lit papers; Traps and the strongbox: item.bmu.papers')
scene('study_papers','study',papers_condition,['papers.found'],[take_papers],anchor='Revision 2 clarifications: darkness hides found paragraph and available-source listing')

# Ordinary block YAML without dependencies; JSON scalar syntax is valid YAML.
def scalar(v):
    if v is None: return 'null'
    if v is True: return 'true'
    if v is False: return 'false'
    return json.dumps(v,ensure_ascii=False)
def emit(v,indent=0):
    pad=' '*indent
    if isinstance(v,dict):
        if not v: return [pad+'{}']
        out=[]
        for k,val in v.items():
            if isinstance(val,(dict,list)) and val:
                out.append(pad+k+':'); out.extend(emit(val,indent+2))
            else: out.append(pad+k+': '+ ('{}' if val=={} else '[]' if val==[] else scalar(val)))
        return out
    if isinstance(v,list):
        if not v: return [pad+'[]']
        out=[]
        for val in v:
            if isinstance(val,(dict,list)) and val:
                lines=emit(val,indent+2); out.append(pad+'- '+lines[0][indent+2:]); out.extend(lines[1:])
            else: out.append(pad+'- '+scalar(val))
        return out
    return [pad+scalar(v)]
notice='This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
candidate='# '+notice+'\n'+'\n'.join(emit(d))+'\n'
(OUT/'candidate.yaml').write_text(candidate,encoding='utf-8',newline='\n')
report='''# BM13 revision-2 generator run 04

Raw generation only. The generator used a fresh child-agent context and the ten-file packet. The filesystem is shared; this is not OS isolation. No implementation, tests, oracle, development fixture, campaign plan, other candidates, evaluations, or linked provenance files were read. No repository validation, evaluator feedback, additional agents, model override, commit or push was used.

## Exposed model and settings

The session identifies the agent as Codex based on GPT-6. An exact model deployment/version, reasoning effort, temperature, sampling seed and token budget are unavailable to this generator. No model or settings override was requested or applied. PowerShell was the exposed shell; Python was used only to serialize the authored candidate. The optional serialization helper has no repository imports, validation, evaluator calls or input reads. Bare `python` was unavailable; initial `uv` discovery failed on cache/install-directory access. The read-only workspace-dependencies tool supplied a bundled Python executable path; this tooling metadata provided no adventure content.

## Files read

Control files: `docs/adventures/blackmarsh/imports/undercastle-v2/run-04/prompt.md` and `docs/adventures/blackmarsh/imports/undercastle-v2/packet/manifest.json`.

All ten files below were read in full from `docs/adventures/blackmarsh/imports/undercastle-v2/packet/`, under these original paths. Large files were split into complete, nonoverlapping line chunks (schema: 1–1100, 1101–2200, 2201–3300, 3301–4595; catalog: 1–380, 381–760, 761–1140, 1141–1515). The packet directory file names and sizes were listed to choose bounded reads.

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v3.schema.json`
5. `docs/adventure-candidates-v3.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventure-candidates/authoring-guide-v4.md`
9. `docs/adventures/blackmarsh/opening-extension-surface.json`
10. `docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V2.md`

Exactly the three content inputs are declared in `sources`, using the manifest's original paths and LF digests. Other packet files constrain format/procedure and imports, not authored content.

## Assumptions and representations

- Version-2 contracts and revision-4 guide take precedence over older manuscript/catalog context. Entry is the imported harbor; charting has no active-quest restriction; searches have no armed/discovery restriction; disarms require a full minute of light; optional strongbox contents use `take_action`; potion introduction is a dedicated scene greeting; papers source visibility is explicit; Dax resale is stock-only; defeat concession has campaign scope.
- Ten rounds represent one minute and 600 rounds one hour, consistent with the schema's explicit condition duration. `entry_level: 2` records the intended quartet's design level; admission has no level gate and gives the source warning to any living hero below level 2.
- Creature `srd_ref` values use the exact five stat-block titles given in the packet. No statistics or unreviewed variant was invented. Curated stat-block interpretation, exact combat mechanics and optional decision handling belong to the existing engine and are not certified here.
- Observations are local facts with reviewed messages. They can first be acquired after partial reporting or abandonment. The pens' first chart performs the cache inspection atomically. No separate repeatable cache-search action exists.
- Papers are initially revealed but their available-source listing and found paragraph require carried light. Acquisition also requires the independent papers quest active. Leaving a carried bundle uses the schema's `return_to_source` policy, so pickup is repeatable if it is returned; consumption/delivery is once-only. The item is a nonsaleable quest bundle and has no document reader.
- The recommendation document anchors to the own castle gate because document anchors cannot be imported locations. Acquisition at the imported temple sets its campaign fact and emits only Mara's recommendation. The acquired portable document and local temple/gate navigation provide rereading without replaying acquisition.
- Chart and papers settlement explicitly transition their independent quests and claim their declared rewards. Papers settlement also consumes its source. Encounter resolution alone owns encounter reward claims. No trap XP or extra kill-XP effect is authored.
- The opening's existing inn/temple rest policies, party ownership, clock, light rules and equipment behavior are inherited without cross-package writes. Stair Short Rest is declared and Long Rest is explicitly unavailable. Technical rewards/adaptation notes are not substitutes for runtime checks.
- The only art declaration is the required pending site map anchored to the site and stair. It is not a claim of delivered art or visual integration.

## Unrepresentable requirements and external acceptance boundaries

- The format cannot author the exact public map drawing (entrance stair only), interior reveal geometry, room pictures hidden by darkness, arena artwork or HUD layout. Location lighting/reveal fields and the pending map request express the available policy; art and its visual acceptance remain external.
- The schema provides no independent living-party predicate for an arbitrary chart action, nor a general action capability/capacity predicate. Living-hero eligibility, equipment possession, sufficient gold/capacity, uninterrupted light consumption, stale/cancelled atomicity and no-RNG-change behavior rely on the existing interpreter and typed consumers. Required light duration and intrinsic trap/service/source/container prerequisites are expressed wherever supported; no unsupported predicate was invented.
- `dismiss` closes a conversation but does not itself move the party to a previous room. Withdraw uses this free no-state-change navigation, after which the declared bidirectional exit supplies the one-minute movement. A single authored choice that both dismisses and travels is unavailable in the schema.
- The Dax shop schema expresses stock, prices, quality and resale policy but has no text-reference slots for the generic Buy/Sell controls or `bmu.label.dax_quality`. Those reviewed labels require presentation binding outside this candidate. Likewise, the supplied force-box label contains an ellipsis; the schema has no conditional action-label variants to suppress it after the pens encounter resolves, although the noise confirmation itself is conditional through the typed consumer.
- Exact four-class party restrictions, entry XP, automatic progression, campaign continuation beyond level four, complete creature resolver implementation, optional combat decisions, save/reload guarantees and every normal UI journey cannot be established by candidate generation. No cap, resource refill, invented class restriction, unlicensed prose or external rules source was added.
- The chapel crawlway and sealed stair remain absent from the movement graph. Their rubble/seal state is reviewed location description, not a newly accessible location or an assertion that deeper levels are clear.

These gaps are reported, not silently accepted. No standalone/schema/composition/runtime validation or acceptance claim is made. Both final raw outputs are written once after serialization.

'''+notice+'\n'
(OUT/'generation-report.md').write_text(report,encoding='utf-8',newline='\n')
