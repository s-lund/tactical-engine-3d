"""Blind packet-only candidate authoring/serialization; no validation or repository imports."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
PACKET = OUT.parent / 'packet'
manifest = json.loads((PACKET / 'manifest.json').read_text(encoding='utf-8-sig'))

def txt(s): return {'text_id': s if s.startswith('bm.') else 'bmu.' + s}
def ev(anchor, source='source.contracts', derivation='authored'):
    return [{'source':source,'anchor':anchor,'derivation':derivation}]
def entity(id, anchor, **kw): return dict(id=id,evidence=ev(anchor),**kw)
def loc(s): return 'loc.bmu.'+s
def aid(s): return 'action.bmu.'+s
def actor(s): return 'actor.bmu.'+s
def encounter(s): return 'encounter.bmu.'+s
def obs(s): return 'observation.bmu.'+s
def quest(s,*states): return {'op':'quest_status','quest':'quest.bmu.'+s,'states':list(states)}
def cf(s, value=True): return {'op':'campaign_fact','fact':s,'value':value}
def ens(s,state='unresolved'): return {'op':'encounter_status','encounter':encounter(s),'state':state}
def allof(*cs): return {'op':'all','conditions':list(cs)}
def anyof(*cs): return {'op':'any','conditions':list(cs)}
def light(n=0): return {'op':'carried_light','minimum_rounds':n,'active':True}
def facts(names,minimum,maximum): return {'op':'facts','facts':[obs(n) for n in names],'minimum':minimum,'maximum':maximum}
def source(state): return {'op':'source_state','source':'source.bmu.papers','state':state}
def found(trap,tier,value=True): return {'op':'trap_found','trap':'trap.bmu.'+trap,'tier':tier,'value':value}
def armed(trap): return {'op':'trap_armed','trap':'trap.bmu.'+trap,'value':True}
def opened(value=True): return {'op':'container_open','container':'container.bmu.strongbox','value':value}
def fx(op,**kw): return dict(op=op,**kw)
def transition(q,old,new): return fx('transition_quest',quest='quest.bmu.'+q,from_states=[old],to_state=new)
ALWAYS={'op':'always'}
REC=cf('fact.bm.temple_recommendation')
ADMIT=cf('fact.bmu.admitted')
ROOMS=['stair','ossuary','gallery','study','pens','chapel']

def msg(s,when=None): return {'when':when or ALWAYS,'text':txt(s)}
def action(key,where,label,requires=None,effects=(),messages=(),duration=0,anchor='Scene and text selection',**kw):
    a=entity(aid(key),anchor,location=where,label=txt('choice.'+label),requires=requires or ALWAYS,duration_rounds=duration,
        resolution={'kind':'fixed','result':{'effects':list(effects),'messages':list(messages)}},**kw)
    c['actions'].append(a)
    return a['id']
def scene(key,where,requires=None,paragraphs=(),actions=(),speaker=None,anchor='Scene and text selection',**kw):
    s=entity('scene.bmu.'+key,anchor,location=where,requires=requires or ALWAYS,paragraphs=[txt(t) for t in paragraphs],actions=list(actions),**kw)
    if speaker: s['speaker']=speaker
    c['scenes'].append(s)
    return s

c=dict(format='adventure-candidate',schema_version=3,profile='authored-district-v3',id='blackmarsh_undercastle',campaign='blackmarsh',package_version=2,
    title=txt('name.undercastle_site'),text_catalog='blackmarsh_undercastle',rules_pdf='rules/SRD_CC_v5.2.pdf',
    sources=[dict(id=sid,**s) for sid,s in zip(['source.manuscript','source.contracts','source.text'],manifest['content_inputs'])],
    entry='loc.bm.harbor',party_size=4,entry_level=1,
    reward_review='Intended level-2 quartet at 350 XP each; level-1 partial-survey parties remain admitted. Full chart, all three neutralizations and papers award 2700 party XP; peaceful loyalists award the same event. At 325 each the full route reaches 1000 each. Full chart without papers awards 2400; stair/ossuary partial route awards 700. Full report pays 60 gp, partial 20, papers 25; optional collected box adds 40. No trap XP, entry refill, respawn, countdown or level assignment. Dax quality, torch bundles, potion discount, whole-party resetting statue crossings, force abstraction and lit arenas are declared source adaptations.',
    sites=[],locations=[],routes=[],actors=[],assets=[],campaign_facts=[],facts=[],flags=[],quests=[],items=[],item_sources=[],documents=[],services=[],shops=[],caches=[],traps=[],containers=[],encounters=[],rewards=[],actions=[],scenes=[],obstacles=[])
c['extends']=[dict(package='blackmarsh_opening',package_version=1,sites=['site.bm.castle'],
    locations=[dict(id='loc.bm.'+x,site='site.bm.castle',name=txt('bm.name.'+x)) for x in ['harbor','temple']],
    actors=[dict(id='actor.bm.mara',location='loc.bm.temple')],quests=[dict(id='quest.bm.survey',states=['full','partial','refused','abandoned'])],campaign_facts=[])]
c['accept_defeat']=dict(label=txt('choice.accept_defeat'),confirmation=txt('warning.accept_defeat'),scope='campaign')
c['sites']=[entity('site.bm.undercastle','Identity and ownership',name=txt('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.undercastle_map')]
c['assets']=[entity('asset.bmu.undercastle_map','Location graph: public undercastle map shows entrance stair only',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle'],visibility='exterior')]
for room in ['gate','dax']+ROOMS:
    desc={'fallback':txt(room+'.description')}
    if room in ['gallery','study']:
        desc={'fallback':txt(room+'.dark'),'variants':[{'when':light(),'text':txt(room+'.lit')}]}
    elif room in ['ossuary','pens']:
        desc={'fallback':txt(room+'.guarded'),'variants':[{'when':ens(room,'combat'),'text':txt(room+'.cleared')}]}
    elif room=='chapel':
        desc={'fallback':txt('chapel.occupied'),'variants':[{'when':ens('loyalists','departed'),'text':txt('chapel.after_departed')},{'when':ens('loyalists','combat'),'text':txt('chapel.after_combat')}]}
    d=entity(loc(room),'Location graph; Room chart rules',site='site.bm.castle' if room in ['gate','dax'] else 'site.bm.undercastle',name=txt('name.'+room),description=desc,
        lighting='bright' if room in ['gate','dax'] else 'dim' if room in ['stair','chapel'] else 'dark',map_layer='exterior' if room in ['gate','dax'] else 'interior',
        initially_known=room in ['gate','dax'],map_reveal='on_visit')
    if room=='stair': d['rest']={'profile':'existing_srd52_hub_rest','short_rest':True,'long_rest_gp':None}
    c['locations'].append(d)
    c['assets'].append(entity('asset.bmu.'+room,'Location graph; Scene and text selection',role='background',status='pending_visual_review',subjects=[loc(room)],visibility='exterior' if room in ['gate','dax'] else 'revealed_interior'))

edges=[('harbor','gate',ALWAYS),('harbor','dax',ALWAYS),('gate','stair',ADMIT),('stair','ossuary',ALWAYS),('ossuary','gallery',ens('ossuary','combat')),('ossuary','pens',ens('ossuary','combat')),('ossuary','chapel',ens('ossuary','combat')),('gallery','study',ALWAYS)]
for start,end,req in edges:
    c['routes'].append(entity('route.bmu.'+start+'_'+end,'Location graph',start='loc.bm.harbor' if start=='harbor' else loc(start),end=loc(end),
        outbound_label=txt('choice.descend' if end=='stair' else 'name.'+end),return_label=txt('bm.name.harbor' if start=='harbor' else 'name.'+start),kind='passage' if start=='gate' else 'local',duration_rounds=10,bidirectional=True,requires=req))

for name,where in [('ilvaren','gate'),('wenna','dax'),('sefton','chapel'),('loyalist_1','chapel'),('loyalist_2','chapel')]:
    c['actors'].append(entity(actor(name),'Identity and ownership',location=loc(where),name=txt('name.loyalist' if name.startswith('loyalist_') else 'name.'+name)))
for species,count,where in [('skeleton',4,'ossuary'),('zombie',2,'ossuary'),('ghoul',2,'pens')]:
    for n in range(1,count+1): c['actors'].append(entity(actor(species+'_'+str(n)),'Identity and ownership; Encounters and exact rules',location=loc(where)))
for name in ['ilvaren','wenna','sefton']:
    c['assets'].append(entity('asset.bmu.portrait_'+name,'Identity and ownership; Scene and text selection',role='portrait',status='pending_visual_review',subjects=[actor(name)],visibility='dialogue'))
c['campaign_facts']=[entity(s,'Quest and fact transitions',type='boolean') for s in ['fact.bm.temple_recommendation','fact.bmu.admitted']]
c['flags']=[entity('flag.bmu.potions_introduced','Revision 2 clarifications: first conversation with Mara after admission',initial=False)]
c['facts']=[entity(obs(r),'Quest and fact transitions: Observations; Room chart rules',text=txt('observation.'+r)) for r in ROOMS]
for q,states,terminal,success in [('chart',['unavailable','offered','active','full','partial','abandoned'],['full','partial','abandoned'],'full'),('papers',['unavailable','active','delivered'],['delivered'],'delivered')]:
    c['quests'].append(entity('quest.bmu.'+q,'Quest and fact transitions',title=txt('quest.'+q),objective=txt('objective.'+q),giver=actor('ilvaren'),states=states,initial='unavailable',terminal=terminal,required_success=[success]))
c['items']=[entity('item.bmu.papers','Traps and the strongbox: item.bmu.papers',name=txt('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0)]
c['item_sources']=[entity('source.bmu.papers','Revision 2 clarifications: working papers; Traps and the strongbox',location=loc('study'),item='item.bmu.papers',initially_revealed=True,visible_when=light(),quantity=1,leave_policy='return_to_source',transferable=True)]
c['documents']=[entity('document.bmu.recommendation','Revision 2 clarifications: acquired recommendation available anywhere',location=loc('gate'),text=txt('document.recommendation'),available_when=REC,portable=True)]
c['services']=[entity('service.bmu.potions','Services: Temple potions',location='loc.bm.temple',item='potion_of_healing',price_gp=40,stock_policy='unlimited')]
stock=[{'item':i} for i in ['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']]
stock += [{'item':'iron_spikes_10','name':txt('name.iron_spikes')},{'item':'torches_5','name':txt('name.torch_pack')}]
c['shops']=[entity('shop.bmu.dax','Services: Dax Brothers; Revision 2 clarifications: stock-only resale',location=loc('dax'),keeper=actor('wenna'),markup_percent=120,rounding='ceil_whole_gp',stock=stock,stock_policy='unlimited',quality='dax',buys='srd_half_cost_floor_whole_gp',buys_scope='stock')]
c['caches']=[entity('cache.bmu.pens','Traps and the strongbox: cache.bmu.pens',location=loc('pens'),perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='At most one useful missing item, or none; first lit chart only, including after partial settlement or abandonment. No retry.')]

c['traps']=[entity('trap.bmu.statue','Traps and the strongbox: trap.bmu.statue',srd_trap='Fire-Casting Statue',location=loc('gallery'),name=txt('name.statue'),
    trigger={'kind':'route','route':'route.bmu.gallery_study'},targets='all_living_heroes',save={'ability':'dexterity','dc':15},damage={'dice':2,'die':10,'damage_type':'fire'},on_success='half_damage',reset='rearm',
    discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'glyph','minimum_total':10},{'id':'plate','minimum_total':15}]},
    disarm=[{'id':'deface','method':'carried_item_class','requires_tier':'glyph','classes':['slashing_weapon','piercing_weapon','thieves_tools']},{'id':'wedge','method':'consume_item','requires_tier':'plate','item':'iron_spikes','quantity':1}],
    trigger_message=txt('statue.fires'),warning={'tier':'plate','text':txt('warning.statue_cross')},adaptation='Exploration adaptation: whole living party crosses inside the 15-foot Cone; rearm on each crossing in either direction instead of each turn. Disarm actions require carried light for the whole minute.'),
    entity('trap.bmu.needle','Traps and the strongbox: trap.bmu.needle',srd_trap='Poisoned Needle',location=loc('study'),trigger={'kind':'lock','container':'container.bmu.strongbox'},targets='triggering_hero',
        save={'ability':'constitution','dc':11},damage={'dice':1,'die':10,'damage_type':'poison'},condition={'condition':'poisoned','duration_rounds':600},on_success='half_damage',reset='inert_after_trigger',
        discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'needle','minimum_total':15}]},
        disarm=[{'id':'tools','method':'tool_check','requires_tier':'needle','tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15,'failure':'trigger_on_hero'}],trigger_message=txt('box.needle_triggered'))]
c['containers']=[entity('container.bmu.strongbox','Traps and the strongbox: container.bmu.strongbox; Revision 2 clarifications: optional atomic collection',location=loc('study'),name=txt('name.strongbox'),
    lock={'tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15},requires_light=True,trap='trap.bmu.needle',
    force={'method':'no_roll','adaptation':'Ten minutes of forcing abstracts SRD Breaking Objects (iron AC 19, Small resilient 10 HP); no weapon attack simulation, and no needle trigger.', 'noise':{'encounter':encounter('pens'),'warning':txt('warning.force_box')}},
    contents={'gp':40,'items':['potion_of_healing']},contents_policy='take_action')]

def combatant(name,srd,x,y,gear): return dict(actor=actor(name),creature={'kind':'srd','srd_ref':srd},x=x,y=y,facing='S',recoverable_gear=gear)
groups={
    'ossuary':[combatant('skeleton_'+str(n),'Skeleton',x,3,['shortbow','shortsword']) for n,x in enumerate([4,6,8,10],1)]+[combatant('zombie_'+str(n),'Zombie',x,6,[]) for n,x in enumerate([5,9],1)],
    'pens':[combatant('ghoul_'+str(n),'Ghoul',x,4,[]) for n,x in enumerate([5,9],1)],
    'loyalists':[combatant('sefton','Cultist Fanatic',7,2,['leather','holy_symbol'])]+[combatant('loyalist_'+str(n),'Cultist',x,4,['leather','sickle']) for n,x in enumerate([5,9],1)]}
for key,xp in [('ossuary',300),('pens',400),('loyalists',500)]:
    c['encounters'].append(entity(encounter(key),'Encounters and exact rules; Recovery and acceptance',location=loc('chapel' if key=='loyalists' else key),width=15,height=15,deployment='attacking',approach='S',combatants=groups[key],trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+key,reward_variant='neutralized',recovery='explicit_precombat_campaign_and_party_checkpoint',noise_locations=[loc('study')] if key=='pens' else []))
    c['rewards'].append(entity('reward.bmu.'+key,'Encounters and exact rules; Reward and progression review',policy='once_per_campaign_instance',variants=[{'id':'neutralized','gp':0,'party_xp':xp}]))
c['rewards'] += [entity('reward.bmu.chart','Quest and fact transitions; Reward and progression review',quest='quest.bmu.chart',policy='once_per_campaign_instance',variants=[{'id':'full','gp':60,'party_xp':1200,'quest_status':'full'},{'id':'partial','gp':20,'party_xp':400,'quest_status':'partial'}]),
    entity('reward.bmu.papers','Quest and fact transitions; Reward and progression review',quest='quest.bmu.papers',consumes_source='source.bmu.papers',policy='once_per_campaign_instance',variants=[{'id':'delivered','gp':25,'party_xp':300,'quest_status':'delivered'}])]

# Temple extension and portable document: acquisition emits only Mara's line.
survey=lambda *s: {'op':'quest_status','quest':'quest.bm.survey','states':list(s)}
req=allof(survey('full','partial'),cf('fact.bm.temple_recommendation',False))
request=action('request_recommendation','loc.bm.temple','request_recommendation',req,[fx('set_campaign_fact',fact='fact.bm.temple_recommendation')],[msg('mara.recommendation')],speaker='actor.bm.mara',once=True,anchor='Quest and fact transitions: request recommendation; Revision 2 clarifications')
scene('temple_recommendation','loc.bm.temple',req,actions=[request],speaker='actor.bm.mara')
refuse=action('ask_further_work','loc.bm.temple','ask_further_work',survey('refused','abandoned'),messages=[msg('mara.no_recommendation')],speaker='actor.bm.mara')
scene('temple_no_recommendation','loc.bm.temple',survey('refused','abandoned'),actions=[refuse],speaker='actor.bm.mara')
buy=action('buy_potion','loc.bm.temple','buy_potion',ADMIT,[fx('use_service',service='service.bmu.potions')],speaker='actor.bm.mara',anchor='Services: Temple potions')
scene('temple_potions','loc.bm.temple',ADMIT,actions=[buy],speaker='actor.bm.mara',greeting={'seen_flag':'flag.bmu.potions_introduced','text':txt('mara.potions')},anchor='Revision 2 clarifications: first conversation with Mara after admission')
for where in ['loc.bm.temple',loc('gate')]:
    key='read_recommendation_'+where.split('.')[-1]
    read=action(key,where,'read_recommendation',REC,navigation={'kind':'document','document':'document.bmu.recommendation'})
    scene(key,where,REC,actions=[read])

# Explicit free conversation dismissal, with no state changes.
leave={}
for place,speaker in [('gate',actor('ilvaren')),('dax',actor('wenna'))]:
    leave[place]=action('leave_'+place,loc(place),'leave',navigation={'kind':'dismiss'},speaker=speaker)
scene('gate_no_letter',loc('gate'),cf('fact.bm.temple_recommendation',False),['ilvaren.no_letter'],[leave['gate']],actor('ilvaren'))
accept=action('accept_commission',loc('gate'),'accept_commission',allof(REC,quest('chart','offered')),
    [transition('chart','offered','active'),transition('papers','unavailable','active'),fx('set_campaign_fact',fact='fact.bmu.admitted')],
    [msg('ilvaren.warning_novice',{'op':'party_level_below','level':2}),msg('ilvaren.accepted')],speaker=actor('ilvaren'),once=True,anchor='Quest and fact transitions: accept commission')
scene('gate_first_offer',loc('gate'),allof(REC,quest('chart','unavailable')),['ilvaren.offer'],[accept,leave['gate']],actor('ilvaren'),on_talk=[transition('chart','unavailable','offered')])
scene('gate_offer',loc('gate'),allof(REC,quest('chart','offered')),['ilvaren.offer'],[accept,leave['gate']],actor('ilvaren'))
reports=[]
for state,lo,hi,label in [('full',6,6,'report_full'),('partial',1,5,'report_partial'),('abandoned',0,0,'abandon')]:
    effects=[transition('chart','active',state)]
    if state!='abandoned': effects.append(fx('claim_reward',event='reward.bmu.chart',variant=state))
    kw={'speaker':actor('ilvaren'),'once':True}
    if state!='full': kw['confirmation']=txt('warning.partial' if state=='partial' else 'warning.abandon')
    reports.append(action('report_'+state,loc('gate'),label,allof(quest('chart','active'),facts(ROOMS,lo,hi)),effects,
        [msg('ilvaren.'+state),msg('ilvaren.breach',facts(['chapel'],1,1)),msg('ending.'+state)],anchor='Quest and fact transitions: reports; Scene and text selection: Settlement',**kw))
scene('gate_active',loc('gate'),quest('chart','active'),actions=reports+[leave['gate']],speaker=actor('ilvaren'))
scene('gate_settled',loc('gate'),quest('chart','full','partial','abandoned'),['ilvaren.repeat'],[leave['gate']],actor('ilvaren'))
deliver=action('deliver_papers',loc('gate'),'deliver_papers',allof(quest('papers','active'),source('carried')),
    [fx('consume_source',source='source.bmu.papers'),transition('papers','active','delivered'),fx('claim_reward',event='reward.bmu.papers',variant='delivered')],
    [msg('ilvaren.papers')],speaker=actor('ilvaren'),once=True,anchor='Quest and fact transitions: deliver papers')
scene('gate_papers',loc('gate'),allof(quest('papers','active'),source('carried')),actions=[deliver],speaker=actor('ilvaren'))

quality=action('ask_quality',loc('dax'),'ask_quality',messages=[msg('wenna.quality')],speaker=actor('wenna'))
buyback=action('ask_buyback',loc('dax'),'ask_buyback',messages=[msg('wenna.buyback')],speaker=actor('wenna'))
scene('dax',loc('dax'),paragraphs=['wenna.welcome'],actions=[quality,buyback,leave['dax']],speaker=actor('wenna'))

# Observations are facts, independent of chart quest status after admission.
for room in ROOMS:
    reqs=[facts([room],0,0)]
    if room in ['ossuary','gallery','study','pens']: reqs.append(light(10))
    if room in ['ossuary','pens']: reqs.append(ens(room,'combat'))
    if room=='chapel': reqs.append(anyof(ens('loyalists','combat'),ens('loyalists','departed')))
    effects=[fx('learn',fact=obs(room))]
    messages=[msg('observation.'+room)]
    if room=='pens':
        effects.append(fx('inspect_cache',cache='cache.bmu.pens'))
        messages.append(msg('cache.found',{'op':'cache_revealed','cache':'cache.bmu.pens','value':True}))
    chart=action('chart_'+room,loc(room),'chart',allof(*reqs),effects,messages,duration=10,once=True,anchor='Quest and fact transitions: Room chart rules; Revision 2 clarifications: chart after terminal outcomes')
    scene('chart_'+room,loc(room),actions=[chart],anchor='Quest and fact transitions: Room chart rules')

for key in ['ossuary','pens','loyalists']:
    room='chapel' if key=='loyalists' else key
    attack=action('attack_'+key,loc(room),'attack_'+key,ens(key),[fx('start_encounter',encounter=encounter(key))],confirmation=txt('warning.attack_'+key),anchor='Encounters and exact rules')
    # Navigation dismisses the encounter menu; the ordinary back route remains available.
    withdraw=action('withdraw_'+key,loc(room),'withdraw',ens(key),navigation={'kind':'dismiss'},anchor='Encounters and exact rules: pre-combat withdrawal')
    opts=[attack,withdraw]
    if key=='loyalists':
        peaceful=action('let_leave',loc(room),'let_leave',ens(key),[fx('resolve_encounter',encounter=encounter(key),method='departed')],[msg('sefton.departing')],speaker=actor('sefton'),once=True,anchor='Revision 2 clarifications: loyalist departure; Encounters and exact rules')
        opts=[peaceful,attack,withdraw]
    scene('guarded_'+key,loc(room),ens(key),['sefton.first'] if key=='loyalists' else [],opts,actor('sefton') if key=='loyalists' else None)
    action('resolve_'+key,loc(room),'attack_'+key,ens(key),[fx('resolve_encounter',encounter=encounter(key),method='combat')],trigger='combat_resolved',encounter=encounter(key),anchor='Encounters and exact rules: once-only resolution')

search_gallery=action('search_gallery',loc('gallery'),'search_gallery',light(10),[fx('search_trap',trap='trap.bmu.statue')],
    [msg('search.nothing',found('statue','glyph',False)),msg('search.glyph',found('statue','glyph')),msg('search.plate',found('statue','plate'))],duration=10,anchor='Revision 2 clarifications: repeatable searches; Traps and the strongbox: statue')
gallery_actions=[search_gallery]
for method,tier,copy in [('deface','glyph','defaced'),('wedge','plate','wedged')]:
    gallery_actions.append(action(method,loc('gallery'),method,allof(light(10),armed('statue'),found('statue',tier)),[fx('disarm_trap',trap='trap.bmu.statue',method=method)],
        [msg('statue.'+copy,{'op':'trap_status','trap':'trap.bmu.statue','state':'disarmed'})],duration=10,anchor='Revision 2 clarifications: continuing light; Traps and the strongbox: statue disarm'))
scene('gallery_devices',loc('gallery'),actions=gallery_actions)
search_box=action('search_box',loc('study'),'search_box',light(10),[fx('search_trap',trap='trap.bmu.needle')],
    [msg('box.search_nothing',found('needle','needle',False)),msg('box.needle_found',found('needle','needle'))],duration=10,anchor='Revision 2 clarifications: repeatable searches; Traps and the strongbox: box')
disarm=action('disarm_needle',loc('study'),'disarm_needle',allof(light(10),armed('needle'),found('needle','needle')),[fx('disarm_trap',trap='trap.bmu.needle',method='tools')],
    [msg('box.needle_disarmed',{'op':'trap_status','trap':'trap.bmu.needle','state':'disarmed'})],duration=10,anchor='Revision 2 clarifications: successful-disarm message and continuing light')
pick=action('pick_lock',loc('study'),'pick_lock',allof(light(10),opened(False)),[fx('pick_lock',container='container.bmu.strongbox')],
    [msg('box.picked',opened()),msg('box.pick_failed',opened(False)),msg('box.contents',opened())],duration=10,anchor='Traps and the strongbox: pick lock; Revision 2 clarifications: optional collection')
force=action('force_box',loc('study'),'force_box',allof(light(100),opened(False)),[fx('force_container',container='container.bmu.strongbox')],
    [msg('box.forced',opened()),msg('box.contents',opened())],duration=100,anchor='Traps and the strongbox: force; Recovery and acceptance')
scene('study_box',loc('study'),actions=[search_box,disarm,pick,force])
papers=action('take_papers',loc('study'),'take_papers',allof(light(),quest('papers','active'),source('available')),[fx('take_source',source='source.bmu.papers')],anchor='Traps and the strongbox: papers; Revision 2 clarifications: lit source visibility')
scene('study_papers',loc('study'),allof(light(),source('available')),['papers.found'],[papers],anchor='Revision 2 clarifications: papers listed and found paragraph on first lit visit')

# Plain YAML with JSON-quoted scalar strings; no third-party code or validator.
def scalar(v):
    if v is None: return 'null'
    if v is True: return 'true'
    if v is False: return 'false'
    return json.dumps(v,ensure_ascii=False)
def yaml(v,depth=0):
    p='  '*depth
    if isinstance(v,dict):
        if not v: return p+'{}\n'
        out=''
        for k,x in v.items():
            if isinstance(x,(dict,list)) and x: out+=p+k+':\n'+yaml(x,depth+1)
            else: out+=p+k+': '+('[]' if x==[] else '{}' if x=={} else scalar(x))+'\n'
        return out
    if isinstance(v,list):
        if not v: return p+'[]\n'
        return ''.join(p+'-\n'+yaml(x,depth+1) if isinstance(x,(dict,list)) else p+'- '+scalar(x)+'\n' for x in v)
    return p+scalar(v)+'\n'

notice='This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
(OUT/'candidate.yaml').write_text('# '+notice+'\n'+yaml(c),encoding='utf-8',newline='\n')

report='''# BM13 revision-2 generation, run 05

Fresh blind generation from the frozen ten-file packet. Candidate package `blackmarsh_undercastle`, version 2, campaign `blackmarsh`, candidate schema 3/profile `authored-district-v3`. Raw output is not validated or evaluated.

## Exposed settings and isolation

The runtime identifies this assistant as Codex based on GPT-6. A precise deployed model identifier, reasoning-effort setting, sampling temperature and seed are not exposed to this generator. No model override or further agent was used. This is a fresh task context on a shared filesystem, not OS isolation. The parent supplied the bounded assignment only; no parent conversation or other generation/evaluation was read.

## Files read

The run's `prompt.md` and the packet `manifest.json` were read. The following ten originals were read exclusively from the frozen packet directory, never by following their provenance links:

'''+''.join('- `'+f['path']+'`\n' for f in manifest['files'])+'''
The manuscript and contracts were read in full. Long catalog reads initially exceeded aggregate tool output limits; overlapping smaller ranges were reread to recover the complete text. The entire schema was then read as lossless compact JSON, in five groups of definitions plus its root properties, so no schema definition was omitted. The other guides, format description, extension surface and procedure were read in full. The serialization helper reads only the already-read packet manifest to copy the three original source paths and LF digests.

No implementation, tests, development fixture, oracle, campaign plan, old/new candidate, evaluation or linked source was consulted. No repository reconnaissance, validation, evaluator, commit or push was run. The helper only serializes authored data and this report. Plain `python` was unavailable; `uv run --no-project` failed on its cache, and the no-cache invocation failed on inaccessible managed-Python discovery. A command-availability query returned only uv. The parent then supplied only the executable path from workspace runtime metadata: `C:/Users/big10/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`. That executable was used in isolated standard-library mode to run this helper. No candidate or evaluator information accompanied the runtime assistance.

## Representation and assumptions

- Revision-2 contracts and revision-4 guidance override the older manuscript/catalog context. Entry is imported `loc.bm.harbor`; the gate is an ordinary district destination. Only the published castle site, harbor, temple, Mara and the survey statuses read by this district are imported.
- One minute is ten rounds and one hour is 600 rounds. `entry_level: 1` records the lowest permitted entry, while the reward review records the intended level-2 quartet; no level is assigned by an action.
- Six observations use the schema's fact entities with their source-specified `observation.bmu.*` IDs. Chart actions have not-yet-charted, light and encounter prerequisites only. No chart action or containing scene has an active-quest restriction.
- The acquired recommendation is a portable document gated by the campaign fact. Its own-location anchor is the gate because documents must anchor to an owned location; acquisition remains at Mara's imported temple. Local reread actions at temple/gate invoke the same document, and the global document consumer supplies anywhere rereading.
- The Mara introduction flag is dedicated to the eligible scene's greeting and never tested or written by authored action logic. The purchase result does not repeat that line.
- Opening and collecting strongbox contents are independent. The generic v3 collection intent carries the 40 gp/potion atomically to the selected eligible hero; no take effect is attached to opening and no extra collection label is invented.
- Device searches have only continuing-light requirements and remain repeatable in every discovery/armed state. Disarm results use the dedicated successful-disarm predicate. The source's typed disarm methods supply carried equipment, spike consumption and selected-hero tool requirements intrinsically.
- Creature `srd_ref` values use the source's exact stat-block names (`Skeleton`, `Zombie`, `Ghoul`, `Cultist`, `Cultist Fanatic`); the packet supplies no alternate registry spelling. Exact profiles are requested without locally fabricated statistics or declared simplifications.
- No creature kill reward is added separately. Combat and peaceful departure share each encounter's one event. Departure emits only Sefton's departing dialogue; the changed chapel description is a display variant.
- Full/partial reporting and delivery bind each terminal transition to its own reward event; papers are consumed in the same fixed result. Admission is never removed. Chart settlement does not gate exploration or first cache inspection.
- Return travel remains the explicit bidirectional graph. Typed dismissal closes conversation/encounter menus; travel out of a room uses its existing route and costs the specified minute. No movement effect or fake route was invented.
- Dark-room pictures are represented by lighting and revealed-interior pending art requests. The site-map request cites the entrance-only public-map contract; no hidden map geometry was invented.
- Existing opening rest services are inherited, not copied or overwritten. Dax stock prices derive from the declared 120 percent markup and rounding; resale is explicitly stock-only. The reviewed 40-gp temple service is an explicit service price.

## Unrepresentable requirements and integration limits

1. The schema has no general living-party condition for fixed chart/acceptance actions. It expresses eligible living participants intrinsically for searches, disarm methods, caches, service/loot selection and combat; ordinary fixed observation learning still depends on the interpreter's living-party eligibility rule. This raw candidate cannot independently encode that missing predicate without an unsupported field.
2. `srd_ref` requests exact profiles but cannot encode or prove the named SRD traits, spells, enemy AI or optional check/save decision behavior. The packet does not include the canonical PDF or registry implementation; neither was read. All exact-profile requirements remain consumers' obligations, not verified generation evidence.
3. Precise map geometry, entrance-only painted public map, carried-light picture masking, arena appearance and the tactical grid's no-scenery/no-cover/no-elevation policy have no complete executable visual definition in this schema. Pending art evidence is not implementation. Normal UI controls for shops, rest, documents, optional collection and typed navigation remain integration work.
4. The format cannot independently prove transaction rollback of clock, RNG and inventory; pre-force checkpoint timing; portable-party carry limits/overflow; no travel refill; full save/reload/revisit behavior; or unchanged legacy recovery. It declares supported policies and persistent entities, leaving the source-required runtime guarantees for later evaluation.
5. A single entry-level scalar cannot represent both intended level-2 balance and admission of any existing recommended party without interpretation. The candidate uses 1 as the minimum and documents the intended party in reward review.

No additional prose, prices, statistics, countdown, Ranger route, sealed-stair exit or crawlway exit was invented. All user-visible candidate text uses existing catalog references. This report does not certify solvability, fidelity, validity, balance, runtime implementation, hosted checks or player acceptance.

'''+notice+'\n'
(OUT/'generation-report.md').write_text(report,encoding='utf-8',newline='\n')
print('Wrote candidate.yaml and generation-report.md; no validation performed.')
