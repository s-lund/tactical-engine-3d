"""Pure candidate serialization. No repository imports or validation."""
import json
from pathlib import Path

OUT = Path(__file__).parent
def text(s): return {'text_id': s if s.startswith(('bmu.', 'bm.')) else 'bmu.'+s}
def evidence(anchor, source='source.contracts', derivation='authored'):
    return [{'source':source, 'anchor':anchor, 'derivation':derivation}]
def entity(i, anchor, **fields): return dict(id=i, evidence=evidence(anchor), **fields)
ALWAYS={'op':'always'}
def all_of(*conditions): return {'op':'all','conditions':list(conditions)}
def any_of(*conditions): return {'op':'any','conditions':list(conditions)}
def light(n=0): return {'op':'carried_light','minimum_rounds':n,'active':True}
def cf(f, value=True): return {'op':'campaign_fact','fact':f,'value':value}
def qs(q,*states): return {'op':'quest_status','quest':'quest.bmu.'+q,'states':list(states)}
def es(e,state='unresolved'): return {'op':'encounter_status','encounter':'encounter.bmu.'+e,'state':state}
def resolved(e): return any_of(es(e,'combat'),es(e,'departed'),es(e,'peaceful'))
def facts(fs,lo,hi): return {'op':'facts','facts':fs,'minimum':lo,'maximum':hi}
def found(trap,tier,value=True): return {'op':'trap_found','trap':'trap.bmu.'+trap,'tier':tier,'value':value}
def armed(trap): return {'op':'trap_armed','trap':'trap.bmu.'+trap,'value':True}
def box_open(value=True): return {'op':'container_open','container':'container.bmu.strongbox','value':value}
def source_state(state): return {'op':'source_state','source':'source.bmu.papers','state':state}
def transition(q,prev,next): return {'op':'transition_quest','quest':'quest.bmu.'+q,'from_states':prev,'to_state':next}
def reward(event,variant): return {'op':'claim_reward','event':'reward.bmu.'+event,'variant':variant}
def msg(t, when=ALWAYS): return {'when':when,'text':text(t)}
def loc(r): return r if r.startswith('loc.') else 'loc.bmu.'+r
def actor(r): return r if r.startswith('actor.') else 'actor.bmu.'+r

candidate=dict(format='adventure-candidate',schema_version=3,profile='authored-district-v3',
 id='blackmarsh_undercastle',campaign='blackmarsh',package_version=2,
 title=text('name.undercastle_site'),text_catalog='blackmarsh_undercastle',rules_pdf='rules/SRD_CC_v5.2.pdf',
 sources=[
 {'id':'source.manuscript','path':'docs/adventures/blackmarsh/UNDERCASTLE.md','sha256_lf':'6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241'},
 {'id':'source.contracts','path':'docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md','sha256_lf':'989b56f1101ba5ec1a11d673caa87ba8d21ad5e57e80a8df06affb0f4a31969d'},
 {'id':'source.text','path':'content/text/blackmarsh_undercastle.yaml','sha256_lf':'95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404'}],
 entry='loc.bm.harbor',party_size=4,entry_level=2,
 reward_review='UNDERCASTLE_CONTRACTS_V2.md, Reward and progression review: intended quartet enters at level 2 with 325 or 350 XP each. Admission is recommendation-only and includes level-1 heroes; entry_level is advisory. Encounter party XP is 300 + 400 + 500, including the same loyalist event on departure. Full chart pays 60 gp and 1200 party XP; partial pays 20 gp and 400 party XP; abandonment pays nothing. Independent papers delivery pays 25 gp and 300 party XP. Full route with papers earns 2700 party XP, 675 per member: 1000 from 325 or 1025 from 350, with normal advancement. Optional box collection adds 40 gp and one potion, producing 125 gp for full chart plus papers plus collected box. No trap XP, automatic level assignment, entry refill, countdown or respawn. Arena darkness is an exploration adaptation: fights resolve as if lit by carried party light. Dax quality is a nonmagical, nonstacking +1 on weapon attacks and tool checks only; it does not overcome resistance. The five-torch bundle is a whole-gp currency adaptation. Temple potions cost 40 gp as the arranged good rate. Breaking the iron box abstracts AC 19 and Small resilient 10 HP into ten minutes without weapon attacks.',
 extends=[dict(package='blackmarsh_opening',package_version=1,sites=['site.bm.castle'],
 locations=[dict(id='loc.bm.harbor',site='site.bm.castle',name=text('bm.name.harbor')),dict(id='loc.bm.temple',site='site.bm.castle',name=text('bm.name.temple'))],
 actors=[dict(id='actor.bm.mara',location='loc.bm.temple')],quests=[dict(id='quest.bm.survey',states=['full','partial','refused','abandoned'])],campaign_facts=[])],
 accept_defeat=dict(label=text('choice.accept_defeat'),confirmation=text('warning.accept_defeat'),scope='campaign'))
for key in ['sites','locations','routes','actors','actions','scenes','facts','flags','campaign_facts','quests','rewards','items','item_sources','documents','caches','encounters','traps','containers','services','shops','assets','obstacles']:
    candidate[key]=[]

candidate['sites']=[entity('site.bm.undercastle','Identity and ownership; Location graph',name=text('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.undercastle_map')]
candidate['assets'].append(entity('asset.bmu.undercastle_map','Location graph: public undercastle map entrance stair only',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle'],visibility='exterior'))

rooms=['stair','ossuary','gallery','study','pens','chapel']
observations=['observation.bmu.'+r for r in rooms]
for r in rooms:
    candidate['facts'].append(entity('observation.bmu.'+r,'Quest and fact transitions: observations and room chart rules',text=text('observation.'+r)))
for f in ['fact.bm.temple_recommendation','fact.bmu.admitted']:
    candidate['campaign_facts'].append(entity(f,'Identity and ownership; Quest and fact transitions',type='boolean'))
candidate['flags']=[entity('flag.bmu.mara_potions_seen','Revision 2 clarifications: first conversation with Mara after admission',initial=False)]

for r,lighting,desc in [('gate','bright','gate.description'),('dax','bright','dax.description'),('stair','dim','stair.description'),('ossuary','dark','ossuary.guarded'),('gallery','dark','gallery.dark'),('study','dark','study.dark'),('pens','dark','pens.guarded'),('chapel','dim','chapel.occupied')]:
    variants=[]
    if r in ['gallery','study']: variants=[{'when':light(),'text':text(r+'.lit')}]
    if r in ['ossuary','pens']: variants=[{'when':resolved(r),'text':text(r+'.cleared')}]
    if r=='chapel': variants=[{'when':es('loyalists','departed'),'text':text('chapel.after_departed')},{'when':es('loyalists','combat'),'text':text('chapel.after_combat')}]
    fields=dict(site='site.bm.castle' if r in ['gate','dax'] else 'site.bm.undercastle',name=text('name.'+r),description={'fallback':text(desc),'variants':variants},lighting=lighting,map_layer='exterior' if r in ['gate','dax'] else 'interior',initially_known=r in ['gate','dax'],map_reveal='on_visit',kindling_fire=False)
    if r=='stair': fields['rest']={'profile':'existing_srd52_hub_rest','short_rest':True,'long_rest_gp':None}
    candidate['locations'].append(entity(loc(r),'Location graph; Scene and text selection: '+r,**fields))
    candidate['assets'].append(entity('asset.bmu.'+r+'_background','Location graph; Scene and text selection: '+r,role='background',status='pending_visual_review',subjects=[loc(r)],visibility='exterior' if r in ['gate','dax'] else 'revealed_interior'))

for a,b,gate in [('loc.bm.harbor','gate',ALWAYS),('loc.bm.harbor','dax',ALWAYS),('gate','stair',cf('fact.bmu.admitted')),('stair','ossuary',ALWAYS),('ossuary','gallery',resolved('ossuary')),('ossuary','pens',resolved('ossuary')),('ossuary','chapel',resolved('ossuary')),('gallery','study',ALWAYS)]:
    start=loc(a); end=loc(b); short=start.split('.')[-1]
    candidate['routes'].append(entity('route.bmu.'+short+'_'+b,'Location graph: '+start+' <-> '+end,start=start,end=end,kind='passage' if a=='gate' else 'local',duration_rounds=10,bidirectional=True,requires=gate,outbound_label=text('choice.descend' if a=='gate' else 'name.'+b),return_label=text('bm.name.harbor' if a=='loc.bm.harbor' else 'name.'+a)))

for who,where in [('ilvaren','gate'),('wenna','dax'),('sefton','chapel')]:
    candidate['actors'].append(entity(actor(who),'Identity and ownership: actors',location=loc(where),name=text('name.'+who)))
    candidate['assets'].append(entity('asset.bmu.'+who+'_portrait','Identity and ownership: '+who,role='portrait',status='pending_visual_review',subjects=[actor(who)],visibility='dialogue'))
for prefix,count,where in [('loyalist',2,'chapel'),('skeleton',4,'ossuary'),('zombie',2,'ossuary'),('ghoul',2,'pens')]:
    for n in range(1,count+1):
        fields=dict(location=loc(where))
        if prefix=='loyalist': fields['name']=text('name.loyalist')
        candidate['actors'].append(entity(actor(prefix+'_'+str(n)),'Identity and ownership; Encounters and exact rules',**fields))

for q,states,terminal,success in [('chart',['unavailable','offered','active','full','partial','abandoned'],['full','partial','abandoned'],['full']),('papers',['unavailable','active','delivered'],['delivered'],['delivered'])]:
    candidate['quests'].append(entity('quest.bmu.'+q,'Quest and fact transitions',title=text('quest.'+q),objective=text('objective.'+q),giver=actor('ilvaren'),states=states,initial='unavailable',terminal=terminal,required_success=success))
candidate['rewards'].append(entity('reward.bmu.chart','Quest and fact transitions; Reward and progression review',quest='quest.bmu.chart',policy='once_per_campaign_instance',variants=[dict(id='full',gp=60,party_xp=1200,quest_status='full'),dict(id='partial',gp=20,party_xp=400,quest_status='partial'),dict(id='abandoned',gp=0,party_xp=0,quest_status='abandoned')]))
candidate['rewards'].append(entity('reward.bmu.papers','Quest and fact transitions: deliver papers',quest='quest.bmu.papers',consumes_source='source.bmu.papers',policy='once_per_campaign_instance',variants=[dict(id='delivered',gp=25,party_xp=300,quest_status='delivered')]))

def action(a,room,label,requires=ALWAYS,effects=(),messages=(),duration=0,speaker=None,once=False,**kwargs):
    f=dict(location=loc(room),label=text(label),requires=requires,duration_rounds=duration,once=once,resolution={'kind':'fixed','result':{'effects':list(effects),'messages':list(messages)}})
    if speaker: f['speaker']=actor(speaker)
    f.update(kwargs)
    obj=entity('action.bmu.'+a,'Quest and fact transitions; Scene and text selection; Revision 2 clarifications: '+a,**f)
    candidate['actions'].append(obj)
    return obj['id']
def scene(s,room,requires=ALWAYS,paragraphs=(),actions=(),speaker=None,**kwargs):
    f=dict(location=loc(room),requires=requires,paragraphs=[text(p) for p in paragraphs],actions=list(actions))
    if speaker: f['speaker']=actor(speaker)
    f.update(kwargs)
    candidate['scenes'].append(entity('scene.bmu.'+s,'Scene and text selection; Revision 2 clarifications: '+s,**f))

recommend=cf('fact.bm.temple_recommendation')
admitted=cf('fact.bmu.admitted')
survey_ok={'op':'quest_status','quest':'quest.bm.survey','states':['full','partial']}
survey_no={'op':'quest_status','quest':'quest.bm.survey','states':['refused','abandoned']}
request=action('request_recommendation','loc.bm.temple','choice.request_recommendation',all_of(survey_ok,cf('fact.bm.temple_recommendation',False)),effects=[{'op':'set_campaign_fact','fact':'fact.bm.temple_recommendation'}],messages=[msg('mara.recommendation')],speaker='actor.bm.mara',once=True)
denied=action('ask_further_work','loc.bm.temple','choice.ask_further_work',survey_no,messages=[msg('mara.no_recommendation')],speaker='actor.bm.mara')
potion=action('buy_potion','loc.bm.temple','choice.buy_potion',admitted,effects=[{'op':'use_service','service':'service.bmu.potions'}],speaker='actor.bm.mara')
candidate['services']=[entity('service.bmu.potions','Services: Temple potions',location='loc.bm.temple',item='potion_of_healing',price_gp=40,stock_policy='unlimited')]
scene('temple_recommendation','loc.bm.temple',all_of(survey_ok,cf('fact.bm.temple_recommendation',False)),actions=[request],speaker='actor.bm.mara')
scene('temple_no_recommendation','loc.bm.temple',survey_no,actions=[denied],speaker='actor.bm.mara')
scene('temple_potions','loc.bm.temple',admitted,actions=[potion],speaker='actor.bm.mara',greeting={'seen_flag':'flag.bmu.mara_potions_seen','text':text('mara.potions')})
candidate['documents']=[entity('document.bmu.recommendation','Revision 2 clarifications: acquired recommendation portable; Identity and ownership',location=loc('gate'),text=text('document.recommendation'),available_when=recommend,portable=True)]
for place,speaker in [('loc.bm.temple','actor.bm.mara'),('gate','ilvaren')]:
    read=action('read_recommendation_'+place.split('.')[-1],place,'choice.read_recommendation',recommend,navigation={'kind':'document','document':'document.bmu.recommendation'},speaker=speaker)
    scene('read_recommendation_'+place.split('.')[-1],place,recommend,actions=[read],speaker=speaker)

leave_gate=action('leave_gate','gate','choice.leave',navigation={'kind':'dismiss'},speaker='ilvaren')
accept=action('accept_commission','gate','choice.accept_commission',all_of(recommend,qs('chart','offered')),effects=[transition('chart',['offered'],'active'),transition('papers',['unavailable'],'active'),{'op':'set_campaign_fact','fact':'fact.bmu.admitted'}],messages=[msg('ilvaren.warning_novice',{'op':'party_level_below','level':2}),msg('ilvaren.accepted')],speaker='ilvaren',once=True)
scene('gate_no_letter','gate',cf('fact.bm.temple_recommendation',False),paragraphs=['ilvaren.no_letter'],actions=[leave_gate],speaker='ilvaren')
scene('gate_first_offer','gate',all_of(recommend,qs('chart','unavailable')),paragraphs=['ilvaren.offer'],actions=[accept,leave_gate],speaker='ilvaren',on_talk=[transition('chart',['unavailable'],'offered')])
scene('gate_offer','gate',all_of(recommend,qs('chart','offered')),paragraphs=['ilvaren.offer'],actions=[accept,leave_gate],speaker='ilvaren')
reports=[]
for state,lo,hi,label in [('full',6,6,'report_full'),('partial',1,5,'report_partial'),('abandoned',0,0,'abandon')]:
    opts={}
    if state!='full': opts['confirmation']=text('warning.partial' if state=='partial' else 'warning.abandon')
    reports.append(action('report_'+state,'gate','choice.'+label,all_of(qs('chart','active'),facts(observations,lo,hi)),effects=[transition('chart',['active'],state),reward('chart',state)],messages=[msg('ilvaren.'+state),msg('ilvaren.breach',facts(['observation.bmu.chapel'],1,1)),msg('ending.'+state)],speaker='ilvaren',once=True,**opts))
deliver=action('deliver_papers','gate','choice.deliver_papers',all_of(qs('papers','active'),source_state('carried')),effects=[{'op':'consume_source','source':'source.bmu.papers'},transition('papers',['active'],'delivered'),reward('papers','delivered')],messages=[msg('ilvaren.papers')],speaker='ilvaren',once=True)
scene('gate_active','gate',qs('chart','active'),actions=reports+[deliver,leave_gate],speaker='ilvaren')
scene('gate_settled','gate',qs('chart','full','partial','abandoned'),paragraphs=['ilvaren.repeat'],actions=[deliver,leave_gate],speaker='ilvaren')

quality=action('ask_quality','dax','choice.ask_quality',messages=[msg('wenna.quality')],speaker='wenna')
buyback=action('ask_buyback','dax','choice.ask_buyback',messages=[msg('wenna.buyback')],speaker='wenna')
leave_dax=action('leave_dax','dax','choice.leave',navigation={'kind':'dismiss'},speaker='wenna')
scene('dax','dax',paragraphs=['wenna.welcome'],actions=[quality,buyback,leave_dax],speaker='wenna')
stock=[{'item':i} for i in ['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']]
stock += [{'item':'iron_spikes_10','name':text('name.iron_spikes')},{'item':'torches_5','name':text('name.torch_pack')}]
candidate['shops']=[entity('shop.bmu.dax','Services: Dax Brothers; Revision 2 clarifications: stock-only resale',location=loc('dax'),keeper=actor('wenna'),markup_percent=120,rounding='ceil_whole_gp',quality='dax',stock=stock,stock_policy='unlimited',buys='srd_half_cost_floor_whole_gp',buys_scope='stock')]

def combatant(a,creature,x,y,gear):
    return {'actor':actor(a),'creature':{'kind':'srd','srd_ref':creature},'x':x,'y':y,'facing':'S','recoverable_gear':gear}
fights=[('ossuary','ossuary',300,[combatant('skeleton_'+str(i+1),'Skeleton',x,3,['shortbow','shortsword']) for i,x in enumerate([4,6,8,10])]+[combatant('zombie_'+str(i+1),'Zombie',x,6,[]) for i,x in enumerate([5,9])]),('pens','pens',400,[combatant('ghoul_'+str(i+1),'Ghoul',x,4,[]) for i,x in enumerate([5,9])]),('loyalists','chapel',500,[combatant('sefton','Cultist Fanatic',7,2,['leather','holy_symbol']),combatant('loyalist_1','Cultist',5,4,['leather','sickle']),combatant('loyalist_2','Cultist',9,4,['leather','sickle'])])]
for e,room,xp,combatants in fights:
    candidate['rewards'].append(entity('reward.bmu.'+e,'Encounters and exact rules; Reward and progression review',variants=[dict(id='resolved',gp=0,party_xp=xp)],policy='once_per_campaign_instance'))
    candidate['encounters'].append(entity('encounter.bmu.'+e,'Encounters and exact rules; Recovery and acceptance',location=loc(room),width=15,height=15,deployment='attacking',approach='S',combatants=combatants,trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+e,reward_variant='resolved',recovery='explicit_precombat_campaign_and_party_checkpoint',noise_locations=[loc('study')] if e=='pens' else []))
    atk=action('attack_'+e,room,'choice.attack_'+e,es(e),effects=[{'op':'start_encounter','encounter':'encounter.bmu.'+e}],confirmation=text('warning.attack_'+e),speaker='sefton' if e=='loyalists' else None)
    retreat=action('withdraw_'+e,room,'choice.withdraw',es(e),navigation={'kind':'dismiss'},speaker='sefton' if e=='loyalists' else None)
    action('complete_'+e,room,'choice.attack_'+e,es(e),effects=[{'op':'resolve_encounter','encounter':'encounter.bmu.'+e,'method':'combat'}],trigger='combat_resolved',encounter='encounter.bmu.'+e)
    choices=[atk,retreat]
    if e=='loyalists':
        depart=action('let_leave',room,'choice.let_leave',es(e),effects=[{'op':'resolve_encounter','encounter':'encounter.bmu.loyalists','method':'departed'}],messages=[msg('sefton.departing')],speaker='sefton',once=True)
        choices=[depart,atk,retreat]
    scene('encounter_'+e,room,es(e),paragraphs=['sefton.first'] if e=='loyalists' else [],actions=choices,speaker='sefton' if e=='loyalists' else None)

candidate['caches']=[entity('cache.bmu.pens','Traps and the strongbox: cache.bmu.pens; Revision 2 clarifications: first lit chart',location=loc('pens'),perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='First lit chart after resolving the pens, including after partial report or abandonment; DC 12 Perception per eligible living hero, persist rolls without retry. At most one missing useful item, or none. No XP.')]
for r in rooms:
    conditions=[facts(['observation.bmu.'+r],0,0)]
    if r in ['ossuary','gallery','study','pens']: conditions.append(light(10))
    if r in ['ossuary','pens']: conditions.append(resolved(r))
    if r=='chapel': conditions.append(resolved('loyalists'))
    effects=[{'op':'learn','fact':'observation.bmu.'+r}]
    messages=[msg('observation.'+r)]
    if r=='pens':
        effects.append({'op':'inspect_cache','cache':'cache.bmu.pens'})
        messages.append(msg('cache.found',{'op':'cache_revealed','cache':'cache.bmu.pens','value':True}))
    chart=action('chart_'+r,r,'choice.chart',all_of(*conditions),effects=effects,messages=messages,duration=10,once=True)
    scene('chart_'+r,r,ALWAYS,actions=[chart])

candidate['items']=[entity('item.bmu.papers','Traps and the strongbox: item.bmu.papers',name=text('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0)]
candidate['item_sources']=[entity('source.bmu.papers','Traps and the strongbox: papers; Revision 2 clarifications: visible lit desk',location=loc('study'),item='item.bmu.papers',initially_revealed=True,quantity=1,leave_policy='return_to_source',transferable=True,visible_when=light())]
take=action('take_papers','study','choice.take_papers',all_of(qs('papers','active'),source_state('available'),light()),effects=[{'op':'take_source','source':'source.bmu.papers'}])
scene('papers_on_desk','study',all_of(light(),source_state('available')),paragraphs=['papers.found'],actions=[take])

candidate['traps']=[
 entity('trap.bmu.statue','Traps and the strongbox: trap.bmu.statue; Revision 2 continuing-light policy',srd_trap='Fire-Casting Statue',location=loc('gallery'),name=text('name.statue'),trigger={'kind':'route','route':'route.bmu.gallery_study'},targets='all_living_heroes',save={'ability':'dexterity','dc':15},damage={'dice':2,'die':10,'damage_type':'fire'},on_success='half_damage',reset='rearm',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'glyph','minimum_total':10},{'id':'plate','minimum_total':15}]},disarm=[{'id':'deface','method':'carried_item_class','requires_tier':'glyph','classes':['slashing_weapon','piercing_weapon','thieves_tools']},{'id':'wedge','method':'consume_item','requires_tier':'plate','item':'iron_spikes','quantity':1}],trigger_message=text('statue.fires'),warning={'tier':'plate','text':text('warning.statue_cross')},adaptation='Whole-party exploration crossing places every living hero in the 15-foot Cone. Each armed gallery-study crossing in either direction triggers and rearms the statue, replacing the SRD turn reset with a crossing reset. Searching and either disarm method take one minute and require carried light throughout. Detection retains the best result; Detect Magic and Arcana study are outside this slice.'),
 entity('trap.bmu.needle','Traps and the strongbox: Poisoned Needle; Revision 2 continuing-light policy',srd_trap='Poisoned Needle',location=loc('study'),trigger={'kind':'lock','container':'container.bmu.strongbox'},targets='triggering_hero',save={'ability':'constitution','dc':11},damage={'dice':1,'die':10,'damage_type':'poison'},condition={'condition':'poisoned','duration_rounds':600},on_success='half_damage',reset='inert_after_trigger',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'needle','minimum_total':15}]},disarm=[{'id':'disarm','method':'tool_check','requires_tier':'needle','tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15,'failure':'trigger_on_hero'}],trigger_message=text('box.needle_triggered'),adaptation='The strongbox lock trap affects only the selected hero: an armed pick attempt triggers it before the lock result regardless of success; failed disarming triggers it on that hero. It becomes inert after one trigger. Search, disarm and pick are one-minute exploration actions with continuing carried light; repeatable searches retain discovery even after disarming or triggering. Force-opening abstracts ten minutes of breaking the box and bypasses the needle. Failed saves retain the SRD one-hour Poisoned duration.')]
candidate['containers']=[entity('container.bmu.strongbox','Traps and the strongbox; Revision 2 clarifications: opening and collection separate',location=loc('study'),name=text('name.strongbox'),lock={'tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15},requires_light=True,trap='trap.bmu.needle',force={'method':'no_roll','adaptation':'Ten minutes of forcing abstracts SRD Breaking Objects: iron AC 19, Small resilient 10 HP; any living party, no weapon attacks or roll, and no needle trigger.','noise':{'encounter':'encounter.bmu.pens','warning':text('warning.force_box')}},contents={'gp':40,'items':['potion_of_healing']},contents_policy='take_action')]
search_gallery=action('search_gallery','gallery','choice.search_gallery',light(10),effects=[{'op':'search_trap','trap':'trap.bmu.statue'}],messages=[msg('search.nothing',found('statue','glyph',False)),msg('search.glyph',found('statue','glyph')),msg('search.plate',found('statue','plate'))],duration=10)
deface=action('deface','gallery','choice.deface',all_of(light(10),armed('statue'),found('statue','glyph')),effects=[{'op':'disarm_trap','trap':'trap.bmu.statue','method':'deface'}],messages=[msg('statue.defaced',{'op':'trap_status','trap':'trap.bmu.statue','state':'disarmed'})],duration=10)
wedge=action('wedge','gallery','choice.wedge',all_of(light(10),armed('statue'),found('statue','plate')),effects=[{'op':'disarm_trap','trap':'trap.bmu.statue','method':'wedge'}],messages=[msg('statue.wedged',{'op':'trap_status','trap':'trap.bmu.statue','state':'disarmed'})],duration=10)
scene('gallery_devices','gallery',light(),actions=[search_gallery,deface,wedge])
search_box=action('search_box','study','choice.search_box',light(10),effects=[{'op':'search_trap','trap':'trap.bmu.needle'}],messages=[msg('box.search_nothing',found('needle','needle',False)),msg('box.needle_found',found('needle','needle'))],duration=10)
disarm=action('disarm_needle','study','choice.disarm_needle',all_of(light(10),armed('needle'),found('needle','needle')),effects=[{'op':'disarm_trap','trap':'trap.bmu.needle','method':'disarm'}],messages=[msg('box.needle_disarmed',{'op':'trap_status','trap':'trap.bmu.needle','state':'disarmed'})],duration=10)
pick=action('pick_lock','study','choice.pick_lock',all_of(light(10),box_open(False)),effects=[{'op':'pick_lock','container':'container.bmu.strongbox'}],messages=[msg('box.picked',box_open()),msg('box.pick_failed',box_open(False)),msg('box.contents',box_open())],duration=10)
force=action('force_box','study','choice.force_box',all_of(light(100),box_open(False)),effects=[{'op':'force_container','container':'container.bmu.strongbox'}],messages=[msg('box.forced',box_open()),msg('box.contents',box_open())],duration=100)
scene('study_devices','study',light(),actions=[search_box,disarm,pick,force])

NOTICE='This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'

# JSON is the YAML 1.2 flow-style subset. This avoids aliases and serializer-specific tags.
with (OUT/'candidate.yaml').open('w',encoding='utf-8',newline='\n') as f:
    f.write('# '+NOTICE+'\n')
    f.write(json.dumps(candidate,ensure_ascii=False,indent=2)+'\n')

report='''# BM13 revision-3 generator run 04

Raw generation only. No validator, evaluator, repository implementation, test,
development fixture, campaign plan, prior candidate or evaluation was read or
executed. No further agents were spawned. No commit or push was performed.
This context worked on a shared filesystem; it was not OS isolated.

The exposed system identity is Codex, based on GPT-6. An exact deployed model
identifier, reasoning-effort value, sampling parameters and seed were not exposed
to this generator. No model override was requested or applied.

## Reads

Read run-04/prompt.md and packet/manifest.json. Read the following eleven files
only from the supplied packet directory; original paths below are provenance:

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

The schema and text catalog were read in full in contiguous chunks. The initial
combined manuscript/contracts/procedure output was truncated within contracts;
the contracts were subsequently read fully in two smaller chunks. Packet file
names, lengths and line counts were listed to size those reads. Linked files
outside the eleven-file packet were not followed. Source declarations use the
manifest's three original content paths and LF digests verbatim.

## Representation and assumptions

Candidate uses schema 3, authored-district-v3, package version 2, campaign
blackmarsh and imported harbor entry. All new identified entities carry source
evidence; nested trap method/tier identifiers inherit their containing device's
evidence because the schema gives them no evidence slot. Source-reviewed text is
referenced, never rewritten. Exactly the three content inputs are declared.

Ten rounds represent one minute and 600 rounds one hour, consistent with the
schema's duration convention. Entry level 2 and party size 4 describe the intended
quartet. No authored minimum-level admission guard is added. The novice warning
is selected before the acceptance line when any living hero is below level 2.

The acquired letter is a portable document anchored at the own gate, with
acquisition read from the recommendation fact; Mara's acquisition result prints
only her recommendation line. Temple and gate rereads use typed document
navigation. The dedicated initially-false potion greeting flag is owned only by
the greeting consumer and is never read or written by authored predicates or
effects. Purchases remain available after that first conversation.

Room chart actions depend on room, light, encounter and uncharted state, never on
active chart status. Their containing scenes do not add an active-quest gate.
Native living-party/action eligibility is assumed, since there is no explicit
living-party condition in this schema. Searches remain repeatable without armed,
undiscovered or closed-box gates. Disarming requires ten rounds of carried light.
Each trap includes its own nonempty exploration adaptation. Needle success copy
uses the direct trap_status=disarmed result selector.

Box opening uses take_action contents policy and no authored take_container
effect; ordinary collection supplies optional atomic, selected-hero loot later.
The papers source is initially revealed and available but explicitly hidden by
visible_when without light. Its paragraph and pickup both require light. Papers
remain a transferable, unsellable quest bundle; no document grants their reading.
Dax resale uses stock scope. Campaign-scoped Accept defeat is declared once.
Loyalist departure emits its dialogue once and leaves the after-departure room
description solely in the location display variants.

The zero-value abandoned variant closes the chart reward event without paying
currency, XP or items. Every encounter has one shared resolution event. Rewards,
quest transitions and papers consumption are explicit effects in the same result.
Exact creature names in srd_ref are taken from the source contracts; no statistics
or variants are invented. Device DCs and damage are copied from those contracts,
with no additional SRD or implementation reads permitted by this blind trial.

The candidate is UTF-8 with LF newlines, serialized as JSON flow-style YAML 1.2
plus an attribution comment. The helper uses only Python standard-library JSON
and pathlib with isolated Python, no repository imports or schema execution.
The initial helper execution stopped on an uninitialized encounters list before
writing either raw output. That serialization-only error was corrected before
the final write; it supplied no validation or evaluator feedback.

## Unrepresentable or unproven requirements

- Literal one-click physical withdrawal cannot be expressed by the supplied
  dismiss/return_root/document navigation types. Withdraw dismisses the menu;
  the declared bidirectional return route performs physical retreat at its
  one-minute cost. No instant movement effect was invented.
- Public-map masking to the entrance stair, concrete room pictures, dark-room
  picture masking, portraits, grid presentation and scene layout require visual
  integration. Pending asset requests are declarations, not produced art. The
  format does not encode arbitrary map geometry or a list of public-map cells.
- Ordinary shop Buy/Sell controls, backend item names and prices, rest controls,
  global document controls, and optional container/cache loot controls need their
  native consumers. There are no typed shop-navigation or rest actions in this
  schema; no fake no-op purchase/rest actions or new labels were invented.
- The supplied static force-box label contains an ellipsis. The engine owns
  conditional noise confirmation; this schema has no conditional label variant
  that removes the ellipsis after the pens are resolved.
- entry_level is advisory author metadata here. Intended quartet classes, precise
  starting XP, level advancement, no cap change, resource persistence, per-actor
  outcomes, checkpoint/RNG restoration, optional resolver decisions, exact SRD
  creature fidelity and campaign-wide concession need their existing runtime
  consumers. This raw file does not prove their execution.
- Normal UI journeys, literal input gestures, player registration, manual saves,
  restart, cross-district persistence and broader source-conversion acceptance
  remain separate evidence. No runtime or visual acceptance is claimed.

'''+NOTICE+'\n'
with (OUT/'generation-report.md').open('w',encoding='utf-8',newline='\n') as f:
    f.write(report)
