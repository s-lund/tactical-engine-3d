import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
PACKET = OUT.parent / 'packet'
manifest = json.loads((PACKET / 'manifest.json').read_text(encoding='utf-8-sig'))

def t(s):
    return {'text_id': s if s.startswith(('bmu.', 'bm.')) else 'bmu.' + s}
def evidence(anchor, source='source.contracts', derivation='authored'):
    return [{'source': source, 'anchor': anchor, 'derivation': derivation}]
def entity(i, anchor, **kw):
    return dict(id=i, evidence=evidence(anchor), **kw)
def always(): return {'op': 'always'}
def allof(*c): return c[0] if len(c) == 1 else {'op': 'all', 'conditions': list(c)}
def anyof(*c): return {'op': 'any', 'conditions': list(c)}
def light(n=0): return {'op': 'carried_light', 'minimum_rounds': n, 'active': True}
def cf(f, value=True): return {'op': 'campaign_fact', 'fact': f, 'value': value}
def qs(q, *states): return {'op': 'quest_status', 'quest': q, 'states': list(states)}
def es(e, state): return {'op': 'encounter_status', 'encounter': 'encounter.bmu.'+e, 'state': state}
def resolved(e): return anyof(*(es(e, s) for s in ['combat','departed','peaceful']))
def count(fs, lo, hi): return {'op': 'facts', 'facts': fs, 'minimum': lo, 'maximum': hi}
def source(state): return {'op':'source_state','source':'source.bmu.papers','state':state}
def found(trap, tier, value=True): return {'op':'trap_found','trap':'trap.bmu.'+trap,'tier':tier,'value':value}
def armed(trap): return {'op':'trap_armed','trap':'trap.bmu.'+trap,'value':True}
def opened(value=True): return {'op':'container_open','container':'container.bmu.strongbox','value':value}
def disarmed(trap): return {'op':'trap_status','trap':'trap.bmu.'+trap,'state':'disarmed'}
def msg(text, when=None): return {'when':when or always(),'text':t(text)}
def tr(q, prior, after): return {'op':'transition_quest','quest':q,'from_states':[prior],'to_state':after}
def claim(event, variant): return {'op':'claim_reward','event':'reward.bmu.'+event,'variant':variant}
def act(key, loc, label, req=None, effects=None, messages=None, duration=0, speaker=None, once=False, **extra):
    a=entity('action.bmu.'+key, 'Scene and text selection; Quest and fact transitions; Traps and the strongbox',
        location=loc, label=t('choice.'+label), requires=req or always(), duration_rounds=duration,
        trigger='player', once=once, resolution={'kind':'fixed','result':{'effects':effects or [],'messages':messages or []}})
    if speaker: a['speaker']=speaker
    a.update(extra)
    c['actions'].append(a)
    return a['id']
def scene(key, loc, req=None, paragraphs=None, actions=None, speaker=None, **extra):
    s=entity('scene.bmu.'+key, 'Scene and text selection; Revision 2 clarifications',
        location=loc, requires=req or always(), paragraphs=[t(x) for x in (paragraphs or [])], actions=actions or [])
    if speaker: s['speaker']=speaker
    s.update(extra)
    c['scenes'].append(s)
    return s

rooms=['stair','ossuary','gallery','study','pens','chapel']
observations=['observation.bmu.'+r for r in rooms]
chart='quest.bmu.chart'
papers='quest.bmu.papers'
letter='fact.bm.temple_recommendation'
admitted='fact.bmu.admitted'
temple='loc.bm.temple'
gate='loc.bmu.gate'
warden='actor.bmu.ilvaren'
mara='actor.bm.mara'
wenna='actor.bmu.wenna'
sefton='actor.bmu.sefton'
c={
 'format':'adventure-candidate','schema_version':3,'profile':'authored-district-v3',
 'id':'blackmarsh_undercastle','campaign':'blackmarsh','package_version':2,
 'title':t('name.undercastle_site'),'text_catalog':'blackmarsh_undercastle',
 'rules_pdf':'rules/SRD_CC_v5.2.pdf',
 'sources':[dict(id=i, **s) for i,s in zip(['source.manuscript','source.contracts','source.catalog'],manifest['content_inputs'])],
 'entry':'loc.bm.harbor','party_size':4,'entry_level':2,
 'reward_review':'UNDERCASTLE_CONTRACTS_V2.md, Reward and progression review: encounter events 300 + 400 + 500 party XP, full chart 1200 and papers 300 = 2700 party XP; from 350 each, quartet reaches 1025 each, or 1000 from 325. Peaceful loyalist departure earns the same 500 once. Full without papers gives 2400. Partial stair/ossuary gives 700 including the ossuary. Full chart and papers pay 85 gp; optional box collection adds 40 gp, for 125 gp excluding sales. No trap XP. Normal advancement only, no level assignment or cap change. Level-1 admission remains allowed. Dax quality and torch packs, 40-gp temple potions, party-wide statue crossings resetting per crossing, forced-box abstraction and tactical lighting are declared source adaptations.',
 'extends':[{'package':'blackmarsh_opening','package_version':1,'sites':['site.bm.castle'],
     'locations':[{'id':'loc.bm.harbor','site':'site.bm.castle','name':t('bm.name.harbor')},
                  {'id':temple,'site':'site.bm.castle','name':t('bm.name.temple')}],
     'actors':[{'id':mara,'location':temple}],
     'quests':[{'id':'quest.bm.survey','states':['full','partial','refused','abandoned']}], 'campaign_facts':[]}],
 'accept_defeat':{'label':t('choice.accept_defeat'),'confirmation':t('warning.accept_defeat'),'scope':'campaign'},
 'sites':[entity('site.bm.undercastle','Identity and ownership; Location graph',name=t('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.map')],
 'assets':[entity('asset.bmu.map','Location graph: public undercastle map shows entrance stair only',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle'],visibility='revealed_interior')],
 'locations':[], 'routes':[], 'actors':[], 'actions':[], 'scenes':[],
 'campaign_facts':[entity(f,'Quest and fact transitions; Identity and ownership',type='boolean') for f in [letter,admitted]],
 'flags':[entity('flag.bmu.potions_greeting','Revision 2 clarifications: first Mara conversation after admission',initial=False)],
 'facts':[entity(o,'Quest and fact transitions: room chart rules and observations',text=t('observation.'+r)) for o,r in zip(observations,rooms)],
 'quests':[
   entity(chart,'Quest and fact transitions',title=t('quest.chart'),objective=t('objective.chart'),giver=warden,states=['unavailable','offered','active','full','partial','abandoned'],initial='unavailable',terminal=['full','partial','abandoned'],required_success=['full']),
   entity(papers,'Quest and fact transitions',title=t('quest.papers'),objective=t('objective.papers'),giver=warden,states=['unavailable','active','delivered'],initial='unavailable',terminal=['delivered'],required_success=['delivered'])],
 'items':[entity('item.bmu.papers','Traps and the strongbox: item.bmu.papers',name=t('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0)],
 'item_sources':[entity('source.bmu.papers','Revision 2 clarifications: working papers; Traps and the strongbox',location='loc.bmu.study',item='item.bmu.papers',initially_revealed=True,quantity=1,transferable=True,leave_policy='return_to_source',visible_when=light())],
 'documents':[entity('document.bmu.recommendation','Revision 2 clarifications: acquired recommendation; Quest and fact transitions',location=gate,text=t('document.recommendation'),available_when=cf(letter),portable=True)],
 'rewards':[], 'encounters':[], 'traps':[], 'containers':[],
 'services':[entity('service.bmu.potions','Services: Temple potions',location=temple,item='potion_of_healing',price_gp=40,stock_policy='unlimited')],
 'shops':[], 'caches':[entity('cache.bmu.pens','Traps and the strongbox: cache.bmu.pens; Revision 2 clarifications',location='loc.bmu.pens',perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='At most one missing useful item, or none. First lit charting after encounter resolution inspects once, including after partial reporting or abandonment; rolls and choice persist.')], 'obstacles':[]
}

for r in ['gate','dax']+rooms:
    variants=[]
    if r in ['gate','dax','stair']: fallback=r+'.description'
    elif r in ['gallery','study']:
        fallback=r+'.dark'; variants=[{'when':light(),'text':t(r+'.lit')}]
    elif r in ['ossuary','pens']:
        fallback=r+'.guarded'; variants=[{'when':resolved(r),'text':t(r+'.cleared')}]
    else:
        fallback='chapel.occupied'; variants=[{'when':es('loyalists','departed'),'text':t('chapel.after_departed')},{'when':es('loyalists','combat'),'text':t('chapel.after_combat')}]
    loc=entity('loc.bmu.'+r,'Location graph; Scene and text selection',site='site.bm.castle' if r in ['gate','dax'] else 'site.bm.undercastle',name=t('name.'+r),description={'fallback':t(fallback),'variants':variants},lighting='bright' if r in ['gate','dax'] else ('dim' if r in ['stair','chapel'] else 'dark'),map_layer='exterior' if r in ['gate','dax'] else 'interior',initially_known=r in ['gate','dax'],map_reveal='on_visit',kindling_fire=False)
    if r=='stair': loc['rest']={'profile':'existing_srd52_hub_rest','short_rest':True,'long_rest_gp':None}
    c['locations'].append(loc)
    c['assets'].append(entity('asset.bmu.background_'+r,'Location graph: room pictures and darkness; Scene and text selection',role='background',status='pending_visual_review',subjects=['loc.bmu.'+r],visibility='exterior' if r in ['gate','dax'] else 'revealed_interior'))

for a,b in [('harbor','gate'),('harbor','dax'),('gate','stair'),('stair','ossuary'),('ossuary','gallery'),('ossuary','pens'),('ossuary','chapel'),('gallery','study')]:
    c['routes'].append(entity('route.bmu.'+a+'_'+b,'Location graph: '+a+' <-> '+b,start='loc.bm.harbor' if a=='harbor' else 'loc.bmu.'+a,end='loc.bmu.'+b,outbound_label=t('choice.descend' if (a,b)==('gate','stair') else 'name.'+b),return_label=t('bm.name.harbor' if a=='harbor' else 'name.'+a),kind='passage' if (a,b)==('gate','stair') else 'local',duration_rounds=10,bidirectional=True,requires=cf(admitted) if (a,b)==('gate','stair') else (resolved('ossuary') if a=='ossuary' else always())))

for key,loc in [('ilvaren','gate'),('wenna','dax'),('sefton','chapel')]:
    c['actors'].append(entity('actor.bmu.'+key,'Identity and ownership: Actors',location='loc.bmu.'+loc,name=t('name.'+key)))
    c['assets'].append(entity('asset.bmu.portrait_'+key,'Identity and ownership: Actors; Scene and text selection',role='portrait',status='pending_visual_review',subjects=['actor.bmu.'+key],visibility='dialogue'))
for key,loc,n in [('skeleton','ossuary',4),('zombie','ossuary',2),('ghoul','pens',2),('loyalist','chapel',2)]:
    for i in range(1,n+1):
        a=entity('actor.bmu.'+key+'_'+str(i),'Identity and ownership: Actors; Encounters and exact rules',location='loc.bmu.'+loc)
        if key=='loyalist': a['name']=t('name.loyalist')
        c['actors'].append(a)

def reward(key, variants, **kw):
    c['rewards'].append(entity('reward.bmu.'+key,'Quest and fact transitions; Encounters and exact rules; Reward and progression review',policy='once_per_campaign_instance',variants=variants,**kw))
reward('chart',[{'id':'full','gp':60,'party_xp':1200,'quest_status':'full'},{'id':'partial','gp':20,'party_xp':400,'quest_status':'partial'}],quest=chart)
reward('papers',[{'id':'delivered','gp':25,'party_xp':300,'quest_status':'delivered'}],quest=papers,consumes_source='source.bmu.papers')
for key,xp in [('ossuary',300),('pens',400),('loyalists',500)]: reward(key,[{'id':'resolved','gp':0,'party_xp':xp}])
def combatant(actor,stat,x,y,gear):
    return {'actor':'actor.bmu.'+actor,'creature':{'kind':'srd','srd_ref':stat},'x':x,'y':y,'facing':'S','recoverable_gear':gear}
troops={
 'ossuary':[combatant('skeleton_'+str(i),'Skeleton',x,3,['shortbow','shortsword']) for i,x in enumerate([4,6,8,10],1)]+[combatant('zombie_'+str(i),'Zombie',x,6,[]) for i,x in enumerate([5,9],1)],
 'pens':[combatant('ghoul_'+str(i),'Ghoul',x,4,[]) for i,x in enumerate([5,9],1)],
 'loyalists':[combatant('sefton','Cultist Fanatic',7,2,['leather','holy_symbol'])]+[combatant('loyalist_'+str(i),'Cultist',x,4,['leather','sickle']) for i,x in enumerate([5,9],1)]}
for key in troops:
    loc='loc.bmu.'+('chapel' if key=='loyalists' else key)
    c['encounters'].append(entity('encounter.bmu.'+key,'Encounters and exact rules; Recovery and acceptance',location=loc,width=15,height=15,deployment='attacking',approach='S',combatants=troops[key],trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+key,reward_variant='resolved',recovery='explicit_precombat_campaign_and_party_checkpoint',noise_locations=['loc.bmu.study'] if key=='pens' else []))
    attack=act('attack_'+key,loc,'attack_'+key,es(key,'unresolved'),[{'op':'start_encounter','encounter':'encounter.bmu.'+key}],confirmation=t('warning.attack_'+key))
    act('resolve_'+key,loc,'attack_'+key,es(key,'unresolved'),[{'op':'resolve_encounter','encounter':'encounter.bmu.'+key,'method':'combat'}],trigger='combat_resolved',encounter='encounter.bmu.'+key)
    withdraw=act('withdraw_'+key,loc,'withdraw',es(key,'unresolved'),navigation={'kind':'dismiss'})
    actions=[attack,withdraw]
    if key=='loyalists':
        leave=act('let_leave',loc,'let_leave',es(key,'unresolved'),[{'op':'resolve_encounter','encounter':'encounter.bmu.loyalists','method':'departed'}],[msg('sefton.departing')],speaker=sefton,once=True)
        actions=[leave,attack,withdraw]
    scene('encounter_'+key,loc,es(key,'unresolved'),['sefton.first'] if key=='loyalists' else [],actions,sefton if key=='loyalists' else None)

# Temple extension: acquisition, repeat refusal, portable reread and first-talk service greeting.
req=allof(qs('quest.bm.survey','full','partial'),cf(letter,False))
rec=act('request_recommendation',temple,'request_recommendation',req,[{'op':'set_campaign_fact','fact':letter}],[msg('mara.recommendation')],speaker=mara,once=True)
scene('temple_recommendation',temple,req,actions=[rec],speaker=mara)
ref=act('ask_further_work',temple,'ask_further_work',qs('quest.bm.survey','refused','abandoned'),messages=[msg('mara.no_recommendation')],speaker=mara)
scene('temple_refused',temple,qs('quest.bm.survey','refused','abandoned'),actions=[ref],speaker=mara)
buy=act('buy_potion',temple,'buy_potion',cf(admitted),[{'op':'use_service','service':'service.bmu.potions'}],speaker=mara)
scene('temple_potions',temple,cf(admitted),actions=[buy],speaker=mara,greeting={'seen_flag':'flag.bmu.potions_greeting','text':t('mara.potions')})
for key,loc,sp in [('temple',temple,mara),('gate',gate,warden)]:
    read=act('read_recommendation_'+key,loc,'read_recommendation',cf(letter),navigation={'kind':'document','document':'document.bmu.recommendation'})
    scene('read_recommendation_'+key,loc,cf(letter),actions=[read],speaker=sp)

# The commission starts only on acceptance; leaving never refuses.
leave=act('leave_gate',gate,'leave',navigation={'kind':'dismiss'})
scene('gate_no_letter',gate,cf(letter,False),['ilvaren.no_letter'],[leave],warden)
accept=act('accept_commission',gate,'accept_commission',allof(cf(letter),qs(chart,'offered')),[tr(chart,'offered','active'),tr(papers,'unavailable','active'),{'op':'set_campaign_fact','fact':admitted}],[msg('ilvaren.warning_novice',{'op':'party_level_below','level':2}),msg('ilvaren.accepted')],speaker=warden,once=True)
scene('gate_first_offer',gate,allof(cf(letter),qs(chart,'unavailable')),['ilvaren.offer'],[accept,leave],warden,on_talk=[tr(chart,'unavailable','offered')])
scene('gate_offered',gate,allof(cf(letter),qs(chart,'offered')),['ilvaren.offer'],[accept,leave],warden)
reports=[]
for state,lo,hi,label in [('full',6,6,'report_full'),('partial',1,5,'report_partial'),('abandoned',0,0,'abandon')]:
    effects=[tr(chart,'active',state)]
    if state!='abandoned': effects.append(claim('chart',state))
    extra={} if state=='full' else {'confirmation':t('warning.partial' if state=='partial' else 'warning.abandon')}
    reports.append(act('report_'+state,gate,label,allof(qs(chart,'active'),count(observations,lo,hi)),effects,[msg('ilvaren.'+state),msg('ilvaren.breach',count(['observation.bmu.chapel'],1,1)),msg('ending.'+state)],speaker=warden,once=True,**extra))
deliver=act('deliver_papers',gate,'deliver_papers',allof(qs(papers,'active'),source('carried')),[{'op':'consume_source','source':'source.bmu.papers'},tr(papers,'active','delivered'),claim('papers','delivered')],[msg('ilvaren.papers')],speaker=warden,once=True)
scene('gate_active',gate,qs(chart,'active'),actions=reports+[leave],speaker=warden)
scene('gate_settled',gate,qs(chart,'full','partial','abandoned'),['ilvaren.repeat'],[leave],warden)
scene('gate_papers',gate,allof(qs(papers,'active'),source('carried')),actions=[deliver],speaker=warden)

# Chart actions remain possible following every terminal chart outcome.
for r,o in zip(rooms,observations):
    cond=[count([o],0,0)]
    if r in ['ossuary','gallery','study','pens']: cond.append(light(10))
    if r in ['ossuary','pens']: cond.append(resolved(r))
    if r=='chapel': cond.append(resolved('loyalists'))
    effects=[{'op':'learn','fact':o}]
    messages=[msg('observation.'+r)]
    if r=='pens':
        effects.append({'op':'inspect_cache','cache':'cache.bmu.pens'})
        messages.append(msg('cache.found',{'op':'cache_revealed','cache':'cache.bmu.pens','value':True}))
    action=act('chart_'+r,'loc.bmu.'+r,'chart',allof(*cond),effects,messages,duration=10,once=True)
    scene('chart_'+r,'loc.bmu.'+r,allof(*cond),actions=[action])

c['traps']=[
 entity('trap.bmu.statue','Traps and the strongbox: trap.bmu.statue; Revision 2 clarifications',srd_trap='Fire-Casting Statue',location='loc.bmu.gallery',name=t('name.statue'),trigger={'kind':'route','route':'route.bmu.gallery_study'},targets='all_living_heroes',save={'ability':'dexterity','dc':15},damage={'dice':2,'die':10,'damage_type':'fire'},on_success='half_damage',reset='rearm',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'glyph','minimum_total':10},{'id':'plate','minimum_total':15}]},disarm=[{'id':'deface','method':'carried_item_class','requires_tier':'glyph','classes':['slashing_weapon','piercing_weapon','thieves_tools']},{'id':'wedge','method':'consume_item','requires_tier':'plate','item':'iron_spikes','quantity':1}],warning={'tier':'plate','text':t('warning.statue_cross')},trigger_message=t('statue.fires'),adaptation='SRD 5.2 Gameplay Toolbox > Traps > Fire-Casting Statue: the whole living party crosses together within the 15-foot Cone; resets after each crossing in either direction instead of each turn. Search and disarm take one minute and require continuing carried light. Detect Magic and Arcana study are not implemented.'),
 entity('trap.bmu.needle','Traps and the strongbox: trap.bmu.needle; Revision 2 clarifications',srd_trap='Poisoned Needle',location='loc.bmu.study',trigger={'kind':'lock','container':'container.bmu.strongbox'},targets='triggering_hero',save={'ability':'constitution','dc':11},damage={'dice':1,'die':10,'damage_type':'poison'},on_success='half_damage',condition={'condition':'poisoned','duration_rounds':600},reset='inert_after_trigger',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'needle','minimum_total':15}]},disarm=[{'id':'tools','method':'tool_check','requires_tier':'needle','tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15,'failure':'trigger_on_hero'}],trigger_message=t('box.needle_triggered'),adaptation='SRD 5.2 Gameplay Toolbox > Traps > Poisoned Needle, nuisance levels 1-4. Search and disarm use one minute of continuing carried light. Lock picking triggers an armed needle before the check; forcing does not trigger it.')]
c['containers']=[entity('container.bmu.strongbox','Traps and the strongbox; Revision 2 clarifications: opening and optional contents',location='loc.bmu.study',name=t('name.strongbox'),lock={'tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15},requires_light=True,trap='trap.bmu.needle',force={'method':'no_roll','adaptation':'Ten minutes of forcing replaces SRD 5.2 Breaking Objects attacks against iron AC 19, Small resilient 10 HP. No needle trigger. Checkpoint precedes forcing commit when unresolved pens ghouls come to the study.','noise':{'encounter':'encounter.bmu.pens','warning':t('warning.force_box')}},contents={'gp':40,'items':['potion_of_healing']},contents_policy='take_action')]

search=act('search_gallery','loc.bmu.gallery','search_gallery',light(10),[{'op':'search_trap','trap':'trap.bmu.statue'}],[msg('search.nothing',found('statue','glyph',False)),msg('search.glyph',found('statue','glyph')),msg('search.plate',found('statue','plate'))],duration=10)
gallery_actions=[search]
for key,tier in [('deface','glyph'),('wedge','plate')]:
    gallery_actions.append(act(key,'loc.bmu.gallery',key,allof(light(10),armed('statue'),found('statue',tier)),[{'op':'disarm_trap','trap':'trap.bmu.statue','method':key}],[msg('statue.defaced' if key=='deface' else 'statue.wedged',disarmed('statue'))],duration=10))
scene('gallery_devices','loc.bmu.gallery',light(),actions=gallery_actions)
search=act('search_box','loc.bmu.study','search_box',light(10),[{'op':'search_trap','trap':'trap.bmu.needle'}],[msg('box.search_nothing',found('needle','needle',False)),msg('box.needle_found',found('needle','needle'))],duration=10)
disarm=act('disarm_needle','loc.bmu.study','disarm_needle',allof(light(10),armed('needle'),found('needle','needle')),[{'op':'disarm_trap','trap':'trap.bmu.needle','method':'tools'}],[msg('box.needle_disarmed',disarmed('needle'))],duration=10)
pick=act('pick_lock','loc.bmu.study','pick_lock',allof(light(10),opened(False)),[{'op':'pick_lock','container':'container.bmu.strongbox'}],[msg('box.pick_failed',opened(False)),msg('box.picked',opened()),msg('box.contents',opened())],duration=10)
force=act('force_box','loc.bmu.study','force_box',allof(light(100),opened(False)),[{'op':'force_container','container':'container.bmu.strongbox'}],[msg('box.forced',opened()),msg('box.contents',opened())],duration=100)
scene('study_devices','loc.bmu.study',light(),actions=[search,disarm,pick,force])
take=act('take_papers','loc.bmu.study','take_papers',allof(light(),qs(papers,'active'),source('available')),[{'op':'take_source','source':'source.bmu.papers'}])
scene('study_papers','loc.bmu.study',allof(light(),source('available')),['papers.found'],[take])

# Dax's typed shop owns prices, stock, quality and resale exclusions.
stock=['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']
c['shops']=[entity('shop.bmu.dax','Services: Dax Brothers stock table and selling; Revision 2 clarifications',location='loc.bmu.dax',keeper=wenna,markup_percent=120,rounding='ceil_whole_gp',stock=[{'item':i} for i in stock]+[{'item':'iron_spikes_10','name':t('name.iron_spikes')},{'item':'torches_5','name':t('name.torch_pack')}],stock_policy='unlimited',quality='dax',buys='srd_half_cost_floor_whole_gp',buys_scope='stock')]
dax_actions=[]
for key,text in [('ask_quality','quality'),('ask_buyback','buyback')]:
    dax_actions.append(act(key,'loc.bmu.dax',key,messages=[msg('wenna.'+text)],speaker=wenna))
dax_actions.append(act('leave_dax','loc.bmu.dax','leave',navigation={'kind':'dismiss'}))
scene('dax','loc.bmu.dax',paragraphs=['wenna.welcome'],actions=dax_actions,speaker=wenna)

# JSON is a strict YAML 1.2 subset; no runtime imports or repository validation.
notice='This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
(OUT/'candidate.yaml').write_text('# '+notice+'\n'+json.dumps(c,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
report='''# BM13 revision-2 generator run 03

Produced one raw adventure-candidate v3 for blackmarsh_undercastle version 2, joining blackmarsh at the imported harbor. The candidate is serialized in JSON-style YAML, preceded by the required SRD notice. No repository validation, evaluator feedback, runtime inspection, tests, commits or pushes were used.

## Exposed execution information

The role context identifies this agent as Codex based on GPT-6. A precise serving model identifier, reasoning-effort setting, temperature, seed and other sampling settings were not exposed to this worker. No model override was requested or applied. This was a fresh delegated context with only the run instructions and packet as generation input; the shared filesystem is not OS isolation. No further agents were used.

## Files read

Read run-03/prompt.md and packet/manifest.json. Listed packet file names and sizes to locate the provided files. Read all ten files below in full from the packet directory, without following their links. Schema was read in four contiguous chunks (1–1150, 1151–2300, 2301–3450, 3451–4595); catalog in three (1–510, 511–1020, 1021–1515). The serializer rereads only the supplied manifest for exact original source paths and LF digests.

1. docs/adventures/blackmarsh/UNDERCASTLE.md
2. docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md
3. content/text/blackmarsh_undercastle.yaml
4. docs/adventure-candidates/v3.schema.json
5. docs/adventure-candidates-v3.md
6. docs/adventure-candidates/authoring-guide-v2.md
7. docs/adventure-candidates/authoring-guide-v3.md
8. docs/adventure-candidates/authoring-guide-v4.md
9. docs/adventures/blackmarsh/opening-extension-surface.json
10. docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V2.md

No implementation, tests, fixture, oracle, campaign plan, previous candidate, evaluation or parent conversation was read. Only candidate.yaml, generation-report.md and the allowed serialize.py helper were written in this run directory. Initial serialization launch attempts with python, uv (no project/config) and the conventional backend virtual-environment interpreter failed before helper execution. Command-path discovery and the workspace-dependency locator supplied runtime executable paths only; the successful serializer uses the bundled Python with standard-library imports and reads no backend code.

## Interpretations and assumptions

- Version-2 contracts and guide revision 4 override older manuscript/catalog context. Initial chart state is unavailable; first warden conversation with the letter offers it. Leaving merely dismisses. Admission persists after every chart settlement.
- entry_level 2 records the intended party, not a level restriction. Level-1 heroes with the recommendation must remain eligible; the novice message is conditional on any living hero below level 2. party_size 4 records the specified quartet.
- A minute is ten rounds and an hour six hundred. Continuing carried light is required for every timed dark-room action. The force action requires one hundred rounds of light because the box needs light to interact for its ten-minute action.
- Required quest success uses the declared successful terminal status. Report reward variants identify matching quest status; explicit quest transition, source consumption where relevant, and event claim are in the same result.
- Exact creature srd_ref values are the stat-block names supplied in the contracts, without copied or invented statistics. Trait fidelity, enemy spells, optional check decisions, capacity, item transfer, eligibility of living heroes, atomic failure and stale-intent rejection are responsibilities of the existing typed consumers, not fabricated predicates.
- The portable recommendation is anchored at the own gate because documents cannot belong to the imported temple. Acquisition is determined by the campaign fact; both local choices and global document access use the same document. Acquisition prints only Mara's recommendation line.
- Searches have only their continuing-light prerequisite and remain repeatable in every discovery and trap state. Disarm messages use the successful-disarmed selector. Strongbox opening and ordinary optional collection are separate. The paper source is initially available but its listing and found paragraph require light; pickup additionally requires the active papers quest.
- Encounter callbacks resolve their canonical encounter at its declared location. The pens' explicit noise_locations and the container's noise declaration delegate study deployment and pre-force checkpoint recovery to the typed consumer.
- Quest facts represent the six observations. Chart actions do not depend on chart-quest status; the first pens chart carries the one-time cache inspection even after partial reporting or abandonment.
- No new player-facing prose was authored. Runtime text slots refer only to approved catalog assets, except the expressly allowed imported harbor route label. The catalog remains externally referenced; Mara's unchanged speaker profile is supplied by that catalog.
- Dax prices are derived with 120-percent markup and ceiling rounding; stock-only resale is explicit. Temple 40 gp and reward/contents gp are source-specified values. No arbitrary item price or creature statistic was added.

## Requirements not fully expressible in candidate data

- The schema has no living-party condition for fixed chart actions. The candidate relies on the backend's eligible-party action policy; it cannot independently assert that rule without an unsupported operation.
- Asset requests cannot encode spoiler-safe map geometry or limit a site-map drawing to the entrance stair, nor directly bind picture hiding to carried light. Pending visual review plus room lighting/map-reveal fields preserve intent, but actual geometry, art and darkness presentation need their consumers and later visual review.
- Buy/sell controls and the Dax-quality display label have no authored shop label slots. Typed shop policy supplies mechanics, while the approved bmu.choice.buy, bmu.choice.sell and bmu.label.dax_quality require presentation integration. Rest controls likewise use existing rest support; there is no approved bespoke rest label/action in this packet.
- The force-box label contains an ellipsis in its single approved text asset. The schema has no conditional label variant to remove it when the pens encounter is resolved; conditional noise confirmation itself is expressible and declared.
- Dismiss navigation can exit the encounter conversation without changing state. Actual movement out of the room is represented by the one-minute return route; the schema has no navigation-to-location action. The candidate does not invent instant movement for Withdraw.
- The recommendation document schema has no name field, so its reviewed title label cannot be attached directly to the document object. Acquired visibility, persistence policy and local/global rereading are represented.
- Engine atomicity, RNG/clock rollback, all-zero defeat eligibility, exact SRD stat fidelity, optional resolver decisions, precombat checkpoints, no entry refill, shared XP splitting, ordinary advancement, inventory capacity and legacy-campaign isolation cannot be established by this unvalidated candidate alone. Relevant typed declarations are present; no implementation or acceptance claim is made.

All such limitations are reported for review, not asserted to have been silently satisfied. No generated art, registration, runtime implementation or normal-player journey is included.

'''+notice+'\n'
(OUT/'generation-report.md').write_text(report,encoding='utf-8',newline='\n')
