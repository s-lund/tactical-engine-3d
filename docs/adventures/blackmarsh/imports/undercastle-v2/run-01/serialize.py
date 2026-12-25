"""Blind packet-only authoring helper. No validator or runtime imports."""
import json
from pathlib import Path

OUT = Path(__file__).parent
def t(x): return {'text_id': 'bmu.' + x}
def ev(anchor, source='source.contracts', derivation='authored'):
    return [{'source':source,'anchor':anchor,'derivation':derivation}]
def entity(id, anchor, **kw): return dict(id=id,evidence=ev(anchor),**kw)
def loc(x): return 'loc.bmu.'+x
def act(x): return 'action.bmu.'+x
def encounter(x): return 'encounter.bmu.'+x
def quest(x): return 'quest.bmu.'+x
def obs(x): return 'observation.bmu.'+x
def trap(x): return 'trap.bmu.'+x
def allof(*cs): return {'op':'all','conditions':list(cs)}
def anyof(*cs): return {'op':'any','conditions':list(cs)}
A={'op':'always'}
def light(n=0): return {'op':'carried_light','minimum_rounds':n,'active':True}
def q(x,*states): return {'op':'quest_status','quest':quest(x),'states':list(states)}
def cf(x,value=True): return {'op':'campaign_fact','fact':x,'value':value}
REC='fact.bm.temple_recommendation'
ADM='fact.bmu.admitted'
def status(x,state): return {'op':'encounter_status','encounter':encounter(x),'state':state}
def resolved(x): return anyof(*(status(x,s) for s in ('combat','departed','peaceful')))
def known(fs,minimum,maximum): return {'op':'facts','facts':fs,'minimum':minimum,'maximum':maximum}
def found(x,tier,value=True): return {'op':'trap_found','trap':trap(x),'tier':tier,'value':value}
def armed(x): return {'op':'trap_armed','trap':trap(x),'value':True}
def box(value): return {'op':'container_open','container':'container.bmu.strongbox','value':value}
def source(state): return {'op':'source_state','source':'source.bmu.papers','state':state}
def msg(text,when=A): return {'when':when,'text':t(text)}
def trans(x,froms,to): return {'op':'transition_quest','quest':quest(x),'from_states':froms,'to_state':to}
def effect(op,**kw): return dict(op=op,**kw)
def fixed(effects=(),messages=()): return {'kind':'fixed','result':{'effects':list(effects),'messages':list(messages)}}
P={
 'format':'adventure-candidate','schema_version':3,'profile':'authored-district-v3',
 'id':'blackmarsh_undercastle','campaign':'blackmarsh','package_version':2,
 'title':t('name.undercastle_site'),'text_catalog':'blackmarsh_undercastle','rules_pdf':'rules/SRD_CC_v5.2.pdf',
 'sources':[
  {'id':'source.manuscript','path':'docs/adventures/blackmarsh/UNDERCASTLE.md','sha256_lf':'6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241'},
  {'id':'source.contracts','path':'docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md','sha256_lf':'989b56f1101ba5ec1a11d673caa87ba8d21ad5e57e80a8df06affb0f4a31969d'},
  {'id':'source.text','path':'content/text/blackmarsh_undercastle.yaml','sha256_lf':'95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404'}],
 'extends':[{'package':'blackmarsh_opening','package_version':1,'sites':['site.bm.castle'],
  'locations':[{'id':'loc.bm.harbor','site':'site.bm.castle','name':{'text_id':'bm.name.harbor'}},{'id':'loc.bm.temple','site':'site.bm.castle','name':{'text_id':'bm.name.temple'}}],
  'actors':[{'id':'actor.bm.mara','location':'loc.bm.temple'}],
  'quests':[{'id':'quest.bm.survey','states':['full','partial','refused','abandoned']}], 'campaign_facts':[]}],
 'entry':'loc.bm.harbor','party_size':4,'entry_level':2,
 'reward_review':"Intended level-2 quartet at 350 XP each (325 without supplies). Encounters award 300, 400 and 500 party XP once; departure earns the same loyalist event. Full chart 1200 XP/60 gp, partial 400 XP/20 gp, abandonment zero; independent papers 300 XP/25 gp. Full route 2700 party XP takes 350 to 1025 each, or 325 to 1000. Level-1 entrants with the recommendation remain eligible. Optional collected box adds 40 gp and one potion, producing 125 gp full-route receipts before sales. Traps grant no XP. Normal advancement; no cap change. Source: Reward and progression review; no balance or journey acceptance claimed.",
 'accept_defeat':{'label':t('choice.accept_defeat'),'confirmation':t('warning.accept_defeat'),'scope':'campaign'},
}
for key in ['sites','assets','locations','routes','actors','campaign_facts','flags','facts','quests','rewards','items','item_sources','caches','encounters','traps','containers','services','shops','documents','actions','scenes','obstacles']:
    P[key]=[]
P['sites']=[entity('site.bm.undercastle','Identity and ownership',name=t('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.undercastle_map')]
P['assets']=[entity('asset.bmu.undercastle_map','Location graph: public undercastle map shows the entrance stair only',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle',loc('stair')],visibility='revealed_interior')]
def location(x,lighting,fallback,variants=()):
    P['locations'].append(entity(loc(x),'Location graph; Scene and text selection',site='site.bm.castle' if x in ('gate','dax') else 'site.bm.undercastle',name=t('name.'+x),description={'fallback':t(fallback),'variants':[{'when':c,'text':t(tx)} for c,tx in variants]},lighting=lighting,map_layer='exterior' if x in ('gate','dax') else 'interior',initially_known=x in ('gate','dax'),map_reveal='on_visit',kindling_fire=False,rest={'profile':'existing_srd52_hub_rest','short_rest':True,'long_rest_gp':None} if x=='stair' else None))
location('gate','bright','gate.description')
location('dax','bright','dax.description')
location('stair','dim','stair.description')
location('ossuary','dark','ossuary.guarded',[(resolved('ossuary'),'ossuary.cleared')])
location('gallery','dark','gallery.dark',[(light(),'gallery.lit')])
location('study','dark','study.dark',[(light(),'study.lit')])
location('pens','dark','pens.guarded',[(resolved('pens'),'pens.cleared')])
location('chapel','dim','chapel.occupied',[(status('loyalists','departed'),'chapel.after_departed'),(status('loyalists','combat'),'chapel.after_combat')])
for start,end,req in [('harbor','gate',A),('harbor','dax',A),('gate','stair',cf(ADM)),('stair','ossuary',A),('ossuary','gallery',resolved('ossuary')),('ossuary','pens',resolved('ossuary')),('ossuary','chapel',resolved('ossuary')),('gallery','study',A)]:
    P['routes'].append(entity('route.bmu.'+start+'_'+end,'Location graph',start='loc.bm.harbor' if start=='harbor' else loc(start),end=loc(end),outbound_label=t('choice.descend') if start=='gate' else t('name.'+end),return_label={'text_id':'bm.name.harbor'} if start=='harbor' else t('name.'+start),kind='passage' if start=='gate' else 'local',duration_rounds=10,bidirectional=True,requires=req))
for name,room in [('ilvaren','gate'),('wenna','dax'),('sefton','chapel'),('loyalist_1','chapel'),('loyalist_2','chapel')]:
    P['actors'].append(entity('actor.bmu.'+name,'Identity and ownership; Encounters and exact rules',location=loc(room),name=t('name.loyalist' if name.startswith('loyalist_') else 'name.'+name)))
for kind,count,room in [('skeleton',4,'ossuary'),('zombie',2,'ossuary'),('ghoul',2,'pens')]:
    for i in range(1,count+1): P['actors'].append(entity(f'actor.bmu.{kind}_{i}','Identity and ownership; Encounters and exact rules',location=loc(room)))
for f in (REC,ADM): P['campaign_facts'].append(entity(f,'Quest and fact transitions',type='boolean'))
P['flags']=[entity('flag.bmu.potions_greeting','Revision 2 clarifications: first conversation with Mara after admission',initial=False)]
rooms=['stair','ossuary','gallery','study','pens','chapel']
for r in rooms: P['facts'].append(entity(obs(r),'Quest and fact transitions: observations and room chart rules',text=t('observation.'+r)))
for x,states,terminal,success in [('chart',['unavailable','offered','active','full','partial','abandoned'],['full','partial','abandoned'],['full']),('papers',['unavailable','active','delivered'],['delivered'],['delivered'])]:
    P['quests'].append(entity(quest(x),'Quest and fact transitions',title=t('quest.'+x),objective=t('objective.'+x),giver='actor.bmu.ilvaren',states=states,initial='unavailable',terminal=terminal,required_success=success))
P['rewards'].append(entity('reward.bmu.chart','Quest and fact transitions; Reward and progression review',quest=quest('chart'),policy='once_per_campaign_instance',variants=[{'id':'full','gp':60,'party_xp':1200,'quest_status':'full'},{'id':'partial','gp':20,'party_xp':400,'quest_status':'partial'},{'id':'abandoned','gp':0,'party_xp':0,'quest_status':'abandoned'}]))
P['rewards'].append(entity('reward.bmu.papers','Quest and fact transitions; Reward and progression review',quest=quest('papers'),consumes_source='source.bmu.papers',policy='once_per_campaign_instance',variants=[{'id':'delivered','gp':25,'party_xp':300,'quest_status':'delivered'}]))
for x,xp in [('ossuary',300),('pens',400),('loyalists',500)]: P['rewards'].append(entity('reward.bmu.'+x,'Encounters and exact rules: SRD XP and neutralization',policy='once_per_campaign_instance',variants=[{'id':'resolved','gp':0,'party_xp':xp}]))
P['items']=[entity('item.bmu.papers','Traps and the strongbox: item.bmu.papers',name=t('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0)]
P['item_sources']=[entity('source.bmu.papers','Revision 2 clarifications: papers visible on the lit desk; Traps and the strongbox',location=loc('study'),item='item.bmu.papers',initially_revealed=True,visible_when=light(),quantity=1,transferable=True,leave_policy='return_to_source')]
P['caches']=[entity('cache.bmu.pens','Traps and the strongbox: cache.bmu.pens',location=loc('pens'),perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='At most one missing useful item, or none; frozen discovery on first lit charting after combat, including after partial reporting or abandonment. No retries.')]
def combatant(actor,creature,x,y,gear): return {'actor':'actor.bmu.'+actor,'creature':{'kind':'srd','srd_ref':creature},'x':x,'y':y,'facing':'S','recoverable_gear':gear}
groups={
 'ossuary':[combatant('skeleton_'+str(i),'Skeleton',x,3,['shortbow','shortsword']) for i,x in enumerate([4,6,8,10],1)]+[combatant('zombie_'+str(i),'Zombie',x,6,[]) for i,x in enumerate([5,9],1)],
 'pens':[combatant('ghoul_'+str(i),'Ghoul',x,4,[]) for i,x in enumerate([5,9],1)],
 'loyalists':[combatant('sefton','Cultist Fanatic',7,2,['leather','holy_symbol']),combatant('loyalist_1','Cultist',5,4,['leather','sickle']),combatant('loyalist_2','Cultist',9,4,['leather','sickle'])]}
for x,cs in groups.items(): P['encounters'].append(entity(encounter(x),'Encounters and exact rules; Recovery and acceptance',location=loc('chapel' if x=='loyalists' else x),width=15,height=15,deployment='attacking',approach='S',combatants=cs,trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+x,reward_variant='resolved',recovery='explicit_precombat_campaign_and_party_checkpoint',noise_locations=[loc('study')] if x=='pens' else []))
P['traps']=[
 entity(trap('statue'),'Traps and the strongbox: trap.bmu.statue; Revision 2 clarifications',srd_trap='Fire-Casting Statue',name=t('name.statue'),location=loc('gallery'),trigger={'kind':'route','route':'route.bmu.gallery_study'},targets='all_living_heroes',save={'ability':'dexterity','dc':15},damage={'dice':2,'die':10,'damage_type':'fire'},on_success='half_damage',reset='rearm',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'glyph','minimum_total':10},{'id':'plate','minimum_total':15}]},disarm=[{'id':'deface','method':'carried_item_class','requires_tier':'glyph','classes':['slashing_weapon','piercing_weapon','thieves_tools']},{'id':'wedge','method':'consume_item','requires_tier':'plate','item':'iron_spikes','quantity':1}],trigger_message=t('statue.fires'),warning={'tier':'plate','text':t('warning.statue_cross')},adaptation='SRD 5.2 Gameplay Toolbox / Traps / Fire-Casting Statue: the party crosses together within the 15-foot Cone; it rearms after each exploration crossing in either direction, replacing its turn reset. No Detect Magic or Arcana study action in this slice; carried light throughout search and disarm minutes.'),
 entity(trap('needle'),'Traps and the strongbox: trap.bmu.needle; Revision 2 clarifications',srd_trap='Poisoned Needle',location=loc('study'),trigger={'kind':'lock','container':'container.bmu.strongbox'},targets='triggering_hero',save={'ability':'constitution','dc':11},damage={'dice':1,'die':10,'damage_type':'poison'},on_success='half_damage',condition={'condition':'poisoned','duration_rounds':600},reset='inert_after_trigger',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'needle','minimum_total':15}]},disarm=[{'id':'tools','method':'tool_check','requires_tier':'needle','tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15,'failure':'trigger_on_hero'}],trigger_message=t('box.needle_triggered'),adaptation='SRD 5.2 Gameplay Toolbox / Traps / Poisoned Needle, levels 1-4 nuisance values. Exploration searches and disarming take one minute and require carried light throughout. Picking triggers first while armed; force opening bypasses the needle.')]
P['containers']=[entity('container.bmu.strongbox','Traps and the strongbox; Revision 2 clarifications: optional atomic contents collection',location=loc('study'),name=t('name.strongbox'),lock={'tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15},requires_light=True,trap=trap('needle'),force={'method':'no_roll','adaptation':'Ten minutes of prying and hammering with any living party, abstracting SRD 5.2 Breaking Objects (iron AC 19, Small resilient 10 HP); no attack rolls and no needle trigger.','noise':{'encounter':encounter('pens'),'warning':t('warning.force_box')}},contents={'gp':40,'items':['potion_of_healing']},contents_policy='take_action')]
P['services']=[entity('service.bmu.potions','Services: Temple potions',location='loc.bm.temple',item='potion_of_healing',price_gp=40,stock_policy='unlimited')]
stock=[{'item':x} for x in ['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']]
stock += [{'item':'iron_spikes_10','name':t('name.iron_spikes')},{'item':'torches_5','name':t('name.torch_pack')}]
P['shops']=[entity('shop.bmu.dax','Services: Dax Brothers stock table, quality and selling; Revision 2 clarifications',location=loc('dax'),keeper='actor.bmu.wenna',markup_percent=120,rounding='ceil_whole_gp',stock=stock,stock_policy='unlimited',quality='dax',buys='srd_half_cost_floor_whole_gp',buys_scope='stock')]
P['documents']=[entity('document.bmu.recommendation','Revision 2 clarifications: acquired recommendation available anywhere; Quest and fact transitions',location=loc('gate'),text=t('document.recommendation'),available_when=cf(REC),portable=True)]
def action(x,room,label,requires=A,duration=0,effects=(),messages=(),speaker=None,**kw):
    d=entity(act(x),'Quest and fact transitions; Scene and text selection; Revision 2 clarifications',location=room if room.startswith('loc.') else loc(room),label=t('choice.'+label),requires=requires,duration_rounds=duration,resolution=fixed(effects,messages),**kw)
    if speaker: d['speaker']=speaker if speaker.startswith('actor.') else 'actor.bmu.'+speaker
    P['actions'].append(d)
    return act(x)
def scene(x,room,requires=A,paragraphs=(),actions=(),speaker=None,**kw):
    d=entity('scene.bmu.'+x,'Scene and text selection; Revision 2 clarifications',location=room if room.startswith('loc.') else loc(room),requires=requires,paragraphs=[t(v) for v in paragraphs],actions=list(actions),**kw)
    if speaker: d['speaker']=speaker if speaker.startswith('actor.') else 'actor.bmu.'+speaker
    P['scenes'].append(d)
    return d
survey_good={'op':'quest_status','quest':'quest.bm.survey','states':['full','partial']}
survey_bad={'op':'quest_status','quest':'quest.bm.survey','states':['refused','abandoned']}
req=allof(survey_good,cf(REC,False))
action('request_recommendation','loc.bm.temple','request_recommendation',req,effects=[effect('set_campaign_fact',fact=REC)],messages=[msg('mara.recommendation')],speaker='actor.bm.mara',once=True)
action('ask_further_work','loc.bm.temple','ask_further_work',survey_bad,messages=[msg('mara.no_recommendation')],speaker='actor.bm.mara')
action('buy_potion','loc.bm.temple','buy_potion',cf(ADM),effects=[effect('use_service',service='service.bmu.potions')],speaker='actor.bm.mara')
scene('temple_recommendation','loc.bm.temple',req,actions=[act('request_recommendation')],speaker='actor.bm.mara')
scene('temple_no_recommendation','loc.bm.temple',survey_bad,actions=[act('ask_further_work')],speaker='actor.bm.mara')
scene('temple_potions','loc.bm.temple',cf(ADM),actions=[act('buy_potion')],speaker='actor.bm.mara',greeting={'seen_flag':'flag.bmu.potions_greeting','text':t('mara.potions')})
for room in ['gate','loc.bm.temple']:
    key='gate' if room=='gate' else 'temple'
    action('read_recommendation_'+key,room,'read_recommendation',cf(REC),navigation={'kind':'document','document':'document.bmu.recommendation'})
    scene('recommendation_'+key,room,cf(REC),actions=[act('read_recommendation_'+key)])
for room in ['gate','dax','loc.bm.temple']:
    key='temple' if room=='loc.bm.temple' else room
    action('leave_'+key,room,'leave',navigation={'kind':'dismiss'})
scene('temple_leave','loc.bm.temple',anyof(survey_good,survey_bad,cf(ADM)),actions=[act('leave_temple')],speaker='actor.bm.mara')
scene('gate_no_letter','gate',cf(REC,False),paragraphs=['ilvaren.no_letter'],actions=[act('leave_gate')],speaker='ilvaren')
scene('gate_first_offer','gate',allof(cf(REC),q('chart','unavailable')),paragraphs=['ilvaren.offer'],actions=[act('accept_commission'),act('leave_gate')],speaker='ilvaren',on_talk=[trans('chart',['unavailable'],'offered')])
scene('gate_offer','gate',allof(cf(REC),q('chart','offered')),paragraphs=['ilvaren.offer'],actions=[act('accept_commission'),act('leave_gate')],speaker='ilvaren')
action('accept_commission','gate','accept_commission',allof(cf(REC),q('chart','offered')),effects=[trans('chart',['offered'],'active'),trans('papers',['unavailable'],'active'),effect('set_campaign_fact',fact=ADM)],messages=[msg('ilvaren.warning_novice',{'op':'party_level_below','level':2}),msg('ilvaren.accepted')],speaker='ilvaren',once=True)
all_obs=[obs(r) for r in rooms]
for outcome,lo,hi,label in [('full',6,6,'report_full'),('partial',1,5,'report_partial'),('abandoned',0,0,'abandon')]:
    extra={} if outcome=='full' else {'confirmation':t('warning.partial' if outcome=='partial' else 'warning.abandon')}
    action('report_'+outcome,'gate',label,allof(q('chart','active'),known(all_obs,lo,hi)),effects=[trans('chart',['active'],outcome),effect('claim_reward',event='reward.bmu.chart',variant=outcome)],messages=[msg('ilvaren.'+outcome),msg('ilvaren.breach',known([obs('chapel')],1,1)),msg('ending.'+outcome)],speaker='ilvaren',once=True,**extra)
action('deliver_papers','gate','deliver_papers',allof(q('papers','active'),source('carried')),effects=[effect('consume_source',source='source.bmu.papers'),trans('papers',['active'],'delivered'),effect('claim_reward',event='reward.bmu.papers',variant='delivered')],messages=[msg('ilvaren.papers')],speaker='ilvaren',once=True)
scene('gate_active','gate',q('chart','active'),actions=[act('report_full'),act('report_partial'),act('report_abandoned'),act('deliver_papers'),act('leave_gate')],speaker='ilvaren')
scene('gate_settled','gate',q('chart','full','partial','abandoned'),paragraphs=['ilvaren.repeat'],actions=[act('deliver_papers'),act('leave_gate')],speaker='ilvaren')
for what in ['quality','buyback']:
    action('ask_'+what,'dax','ask_'+what,messages=[msg('wenna.'+what)],speaker='wenna')
scene('dax','dax',paragraphs=['wenna.welcome'],actions=[act('ask_quality'),act('ask_buyback'),act('leave_dax')],speaker='wenna')
for r in rooms:
    conditions=[known([obs(r)],0,0)]
    if r in ['ossuary','gallery','study','pens']: conditions.append(light(10))
    if r in ['ossuary','pens']: conditions.append(resolved(r))
    if r=='chapel': conditions.append(resolved('loyalists'))
    fx=[effect('learn',fact=obs(r))]
    messages=[msg('observation.'+r)]
    if r=='pens':
        fx.append(effect('inspect_cache',cache='cache.bmu.pens'))
        messages.append(msg('cache.found',{'op':'cache_revealed','cache':'cache.bmu.pens','value':True}))
    action('chart_'+r,r,'chart',allof(*conditions),duration=10,effects=fx,messages=messages,once=True)
    scene('chart_'+r,r,actions=[act('chart_'+r)])
for x in ['ossuary','pens','loyalists']:
    r='chapel' if x=='loyalists' else x
    action('attack_'+x,r,'attack_'+x,status(x,'unresolved'),effects=[effect('start_encounter',encounter=encounter(x))],confirmation=t('warning.attack_'+x))
    action('resolve_'+x,r,'attack_'+x,status(x,'unresolved'),effects=[effect('resolve_encounter',encounter=encounter(x),method='combat')],trigger='combat_resolved',encounter=encounter(x))
    action('withdraw_'+x,r,'withdraw',status(x,'unresolved'),navigation={'kind':'dismiss'})
    choices=[act('attack_'+x),act('withdraw_'+x)]
    if x=='loyalists': choices.insert(0,act('let_leave'))
    scene('encounter_'+x,r,status(x,'unresolved'),paragraphs=['sefton.first'] if x=='loyalists' else [],actions=choices,speaker='sefton' if x=='loyalists' else None)
action('let_leave','chapel','let_leave',status('loyalists','unresolved'),effects=[effect('resolve_encounter',encounter=encounter('loyalists'),method='departed')],messages=[msg('sefton.departing')],speaker='sefton',once=True)
action('search_gallery','gallery','search_gallery',light(10),duration=10,effects=[effect('search_trap',trap=trap('statue'))],messages=[msg('search.nothing',found('statue','glyph',False)),msg('search.glyph',found('statue','glyph')),msg('search.plate',found('statue','plate'))])
for method,tier,text in [('deface','glyph','statue.defaced'),('wedge','plate','statue.wedged')]:
    action(method,'gallery',method,allof(light(10),armed('statue'),found('statue',tier)),duration=10,effects=[effect('disarm_trap',trap=trap('statue'),method=method)],messages=[msg(text,{'op':'trap_status','trap':trap('statue'),'state':'disarmed'})])
scene('gallery_devices','gallery',actions=[act('search_gallery'),act('deface'),act('wedge')])
action('search_box','study','search_box',light(10),duration=10,effects=[effect('search_trap',trap=trap('needle'))],messages=[msg('box.search_nothing',found('needle','needle',False)),msg('box.needle_found',found('needle','needle'))])
action('disarm_needle','study','disarm_needle',allof(light(10),armed('needle'),found('needle','needle')),duration=10,effects=[effect('disarm_trap',trap=trap('needle'),method='tools')],messages=[msg('box.needle_disarmed',{'op':'trap_status','trap':trap('needle'),'state':'disarmed'})])
action('pick_lock','study','pick_lock',allof(light(10),box(False)),duration=10,effects=[effect('pick_lock',container='container.bmu.strongbox')],messages=[msg('box.picked',box(True)),msg('box.pick_failed',box(False)),msg('box.contents',box(True))])
action('force_box','study','force_box',allof(light(100),box(False)),duration=100,effects=[effect('force_container',container='container.bmu.strongbox')],messages=[msg('box.forced',box(True)),msg('box.contents',box(True))])
action('take_papers','study','take_papers',allof(light(),q('papers','active'),source('available')),effects=[effect('take_source',source='source.bmu.papers')])
scene('study_devices','study',actions=[act('search_box'),act('disarm_needle'),act('pick_lock'),act('force_box')])
scene('study_papers','study',allof(light(),source('available')),paragraphs=['papers.found'],actions=[act('take_papers')])

# JSON scalars are YAML scalars. Emit a conventional block-style YAML tree
# without importing repository libraries or invoking a checker.
def yaml_lines(value,depth=0):
    pad='  '*depth
    if isinstance(value,dict):
        for key,val in value.items():
            if isinstance(val,(dict,list)) and val:
                yield pad+key+':'
                yield from yaml_lines(val,depth+1)
            else: yield pad+key+': '+json.dumps(val,ensure_ascii=False)
    elif isinstance(value,list):
        for val in value:
            if isinstance(val,(dict,list)) and val:
                yield pad+'-'
                yield from yaml_lines(val,depth+1)
            else: yield pad+'- '+json.dumps(val,ensure_ascii=False)
notice='This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
(OUT/'candidate.yaml').write_text('# '+notice+'\n'+'\n'.join(yaml_lines(P))+'\n',encoding='utf-8',newline='\n')
report='''# BM13 revision-2 generator run 01

Produced a raw adventure-candidate v3 for `blackmarsh_undercastle`, package version 2, campaign `blackmarsh`, entering at imported `loc.bm.harbor`.

## Exposed execution settings and isolation

The session describes this assistant as Codex based on GPT-6. An exact model variant, reasoning-effort setting, temperature, seed and other sampling settings were not exposed. No model override, further agent, repository validator, evaluator, implementation import, commit or push was used. This is a fresh assigned generation context on a shared filesystem, not OS isolation. No parent conversation was requested or read.

The optional `serialize.py` helper contains the authored candidate structure and only serializes these raw outputs using Python's standard library. It does not read repository code or check candidate validity. No successful validation, composition, runtime journey, visual review or acceptance is claimed.

Execution tooling: the ordinary `python` command was absent; `uv run --no-project` failed on its cache, and an offline/no-cache attempt failed while locating managed Python. The backend virtual-environment launcher also could not launch its managed interpreter; no backend module was imported. The workspace-dependency metadata tool then supplied a bundled Python path for isolated standard-library execution of the helper. These runtime-discovery attempts supplied no adventure content.

## Files read

Control inputs:

- `docs/adventures/blackmarsh/imports/undercastle-v2/run-01/prompt.md`
- `docs/adventures/blackmarsh/imports/undercastle-v2/packet/manifest.json`

All ten packet files were read fully, at their packet-local copies. Their original paths are:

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

The schema was read as its complete top-level object followed by all definitions in four bounded batches; JSON whitespace was compacted without dropping fields. The text catalog was read as lines 1–500, 501–1000 and 1001–1515. A directory listing inspected packet file metadata. Packet links were not followed. No implementation, tests, development fixture, oracle, campaign plan, earlier candidates or evaluations were read. The three `sources` declarations use the manifest's original paths and supplied LF digests, not packet paths or newly computed hashes.

## Representation choices and assumptions

- Version-2 contracts override the manuscript and older catalog contexts; guide revision 4 overrides older guide patterns.
- `entry_level: 2` describes the intended quartet. No authored entry, admission or chart gate excludes a level-1 party. The novice line uses `party_level_below` and precedes the acceptance line in committed messages.
- Ten rounds represent one minute; 100 rounds represent ten minutes; the poisoned duration is 600 rounds. Light preconditions cover the whole timed search, chart, disarm, pick or force action.
- The opening extension is limited to the published castle site, harbor, temple, Mara and read-only survey states. Existing inn/temple rests remain owned by the opening. The recommendation's own-location anchor is the gate; portability and availability provide global acquired-document reading, plus local temple/gate choices with typed document navigation.
- Chart observations are facts with individual first-use actions. Their only authored prerequisites are not-yet-charted, room encounter resolution and required carried light. They remain executable after partial reporting or abandonment. The pens action performs its sole cache inspection in the same chart commit.
- Searches are repeatable with no armed, discovery, open-container or active-quest gate. Discovery messages use retained tiers. Disarm messages test actual `trap_status: disarmed`, so failed needle attempts cannot emit successful-disarm copy.
- Strongbox opening has only the opening effect; `take_action` delegates optional later atomic selected-hero collection to ordinary loot controls. The reviewed contents message is conditional on actual opening. Papers are initially revealed at their source but its available listing and found paragraph require light; pickup independently repeats light and active-papers conditions.
- Exact SRD creature references use the five stat-block names supplied in the contracts. No creature statistics were invented. Encounter rewards are owned by the encounter and shared by combat/departure resolution. Per-actor gear is declared; living/departed salvage is excluded by the typed policy.
- The Dax stock uses engine item names corresponding to the contract table. Prices and quality are delegated to typed shop policies, with stock-only resale. The explicit 40 gp temple rate is the authored service exception. No shop item prices were invented.
- The potion introduction is exclusively a dedicated scene greeting. The initially-false flag is not used in authored conditions or effects. Departing loyalists emit only Sefton's departure line, while the changed chapel narration remains a location variant.
- General living-party eligibility, selected eligible heroes, capacity, stale/cancelled transaction behavior, optional resolver decisions, RNG rollback, no refills, persistence and the pre-forcing checkpoint are engine-owned guarantees assumed from the supplied format and contracts, not independently verified here.
- Report effects explicitly transition the quest and claim its reward in the same result. Papers delivery explicitly consumes the carried source, transitions the papers quest and claims the separate reward. The reward declaration also records the source-consumption association.

## Requirements outside the candidate's expressible surface

The schema can request a pending undercastle map but cannot encode image pixels, precise floor-plan geometry, a public map's visual cropping or the darkness mask over room pictures. The asset request identifies the site and entrance stair; location discovery and light state are typed. Artwork, HUD layout, shop controls and their reviewed Buy/Sell/Dax-quality labels require presentation integration. There is no candidate slot to bind those particular generic-control labels, or dynamically remove the force-action label's ellipsis when no noise confirmation is needed.

The schema has no general living-party predicate, equipment-capacity arithmetic, per-actor monster implementation or low-level save transaction definition. These requirements must be satisfied by the supplied typed consumers and existing engine policies; evidence anchors and explanatory strings do not implement them. In particular, this generation cannot certify exact SRD trait/spell execution, persistent global document UI, save/restart behavior, normal player journeys or battle difficulty. A peaceful `departed` encounter, campaign-scope defeat concession, portable document, one-time greeting, stock resale and optional collection do have explicit v3 fields and are not deferred as invented metadata.

No new prose, deeper-level route, crawlway route, countdown, Rangers admission route, trap XP, automatic level assignment or resource refill was added. No known additional mechanical gap was resolved by inventing a schema field. These raw outputs are retained without validation or evaluator feedback.

'''
(OUT/'generation-report.md').write_text(report+notice+'\n',encoding='utf-8',newline='\n')
