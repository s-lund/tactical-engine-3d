import json
from pathlib import Path

OUT = Path(__file__).parent
def t(s): return {'text_id': s if s.startswith(('bmu.', 'bm.')) else 'bmu.' + s}
def ev(anchor, source='source.contracts', derivation='authored'):
    return [{'source': source, 'anchor': anchor, 'derivation': derivation}]
def entity(id, anchor, **kw): return dict(id=id, evidence=ev(anchor), **kw)
def loc(s): return s if s.startswith('loc.') else 'loc.bmu.'+s
def actor(s): return s if s.startswith('actor.') else 'actor.bmu.'+s
def aid(s): return 'action.bmu.'+s
def always(): return {'op':'always'}
def allof(*cs): return {'op':'all','conditions':list(cs)}
def anyof(*cs): return {'op':'any','conditions':list(cs)}
def quest(q,*states): return {'op':'quest_status','quest':'quest.bmu.'+q,'states':list(states)}
def cf(f, value=True): return {'op':'campaign_fact','fact':f,'value':value}
def light(n=0): return {'op':'carried_light','minimum_rounds':n,'active':True}
def enc(e,state='unresolved'): return {'op':'encounter_status','encounter':'encounter.bmu.'+e,'state':state}
def resolved(e): return anyof(*[enc(e,s) for s in ['combat','departed','peaceful']])
def facts(fs, minimum, maximum): return {'op':'facts','facts':fs,'minimum':minimum,'maximum':maximum}
def obs(r): return 'observation.bmu.'+r
def source_state(s): return {'op':'source_state','source':'source.bmu.papers','state':s}
def armed(tr, val=True): return {'op':'trap_armed','trap':'trap.bmu.'+tr,'value':val}
def found(tr,tier,val=True): return {'op':'trap_found','trap':'trap.bmu.'+tr,'tier':tier,'value':val}
def opened(val=True): return {'op':'container_open','container':'container.bmu.strongbox','value':val}
def msg(s,when=None): return {'when':when or always(),'text':t(s)}
def transition(q,old,new): return {'op':'transition_quest','quest':'quest.bmu.'+q,'from_states':[old],'to_state':new}
def claim(r,v): return {'op':'claim_reward','event':'reward.bmu.'+r,'variant':v}
def action(s,where,label,requires=None,effects=None,messages=None,duration=0,speaker=None,once=False,anchor='Scene and text selection',**kw):
    a=entity(aid(s),anchor,location=loc(where),label=t(label),requires=requires or always(),duration_rounds=duration,once=once,trigger='player',resolution={'kind':'fixed','result':{'effects':effects or [],'messages':messages or []}},**kw)
    if speaker: a['speaker']=actor(speaker)
    c['actions'].append(a)
    return aid(s)
def scene(s,where,requires=None,paragraphs=None,actions=None,speaker=None,anchor='Scene and text selection',**kw):
    z=entity('scene.bmu.'+s,anchor,location=loc(where),requires=requires or always(),paragraphs=[t(p) for p in paragraphs or []],actions=[aid(a) for a in actions or []],**kw)
    if speaker: z['speaker']=actor(speaker)
    c['scenes'].append(z)

notice='This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
c={'format':'adventure-candidate','schema_version':3,'profile':'authored-district-v3','id':'blackmarsh_undercastle','campaign':'blackmarsh','package_version':2,'title':t('name.undercastle_site'),'text_catalog':'blackmarsh_undercastle','rules_pdf':'rules/SRD_CC_v5.2.pdf','entry':'loc.bm.harbor','party_size':4,'entry_level':2,
   'reward_review':'Intended four level-2 heroes enter at 325–350 XP each; entry_level is advisory, and recommendation also admits level-1 heroes. Ossuary 300, pens 400, loyalists 500 party XP (combat or departure once), full chart 1200, papers 300: 2700 total, 675 each. Partial chart is 400 XP and 20 gp; full is 60 gp; papers 25 gp independently. Abandonment pays nothing. Optional strongbox collection adds 40 gp and one potion, not XP. No trap XP. Cache selects at most one missing useful item. Dax quality is a nonmagical nonstacking +1 weapon attack/tool check adaptation; torch packs are gp-only bundles. Combat darkness is abstracted as party-lit; no tactical darkness simulation. ' + notice,
   'sources':[
       {'id':'source.manuscript','path':'docs/adventures/blackmarsh/UNDERCASTLE.md','sha256_lf':'6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241'},
       {'id':'source.contracts','path':'docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md','sha256_lf':'989b56f1101ba5ec1a11d673caa87ba8d21ad5e57e80a8df06affb0f4a31969d'},
       {'id':'source.text','path':'content/text/blackmarsh_undercastle.yaml','sha256_lf':'95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404'}],
   'extends':[{'package':'blackmarsh_opening','package_version':1,'sites':['site.bm.castle'],'locations':[{'id':'loc.bm.'+s,'site':'site.bm.castle','name':t('bm.name.'+s)} for s in ['harbor','temple']], 'actors':[{'id':'actor.bm.mara','location':'loc.bm.temple'}], 'quests':[{'id':'quest.bm.survey','states':['full','partial','refused','abandoned']}], 'campaign_facts':[]}],
   'accept_defeat':{'label':t('choice.accept_defeat'),'confirmation':t('warning.accept_defeat'),'scope':'campaign'},
   'sites':[entity('site.bm.undercastle','Identity and ownership',name=t('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.undercastle_map')],
   'assets':[entity('asset.bmu.undercastle_map','Location graph',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle'],visibility='revealed_interior')],
   'locations':[], 'routes':[], 'actors':[], 'actions':[], 'scenes':[],
   'flags':[entity('flag.bmu.potions_greeting','Revision 2 clarifications: first conversation with Mara after admission',initial=False)],
   'campaign_facts':[entity(f,'Quest and fact transitions',type='boolean') for f in ['fact.bm.temple_recommendation','fact.bmu.admitted']],
   'facts':[entity(obs(r),'Quest and fact transitions: observations and room chart rules',text=t('observation.'+r)) for r in ['stair','ossuary','gallery','study','pens','chapel']],
   'quests':[], 'rewards':[], 'items':[], 'item_sources':[], 'documents':[], 'encounters':[], 'traps':[], 'containers':[], 'caches':[], 'services':[], 'shops':[], 'obstacles':[]}

rooms=['stair','ossuary','gallery','study','pens','chapel']
for r,lighting,fallback,variants in [
    ('gate','bright','gate.description',[]),('dax','bright','dax.description',[]),('stair','dim','stair.description',[]),
    ('ossuary','dark','ossuary.guarded',[{'when':resolved('ossuary'),'text':t('ossuary.cleared')}]),
    ('gallery','dark','gallery.dark',[{'when':light(),'text':t('gallery.lit')}]),
    ('study','dark','study.dark',[{'when':light(),'text':t('study.lit')}]),
    ('pens','dark','pens.guarded',[{'when':resolved('pens'),'text':t('pens.cleared')}]),
    ('chapel','dim','chapel.occupied',[{'when':enc('loyalists','departed'),'text':t('chapel.after_departed')},{'when':enc('loyalists','combat'),'text':t('chapel.after_combat')}])]:
    z=entity(loc(r),'Location graph; Scene and text selection',site='site.bm.castle' if r in ['gate','dax'] else 'site.bm.undercastle',name=t('name.'+r),description={'fallback':t(fallback),'variants':variants},lighting=lighting,map_layer='exterior' if r in ['gate','dax'] else 'interior',initially_known=r in ['gate','dax'],map_reveal='on_visit',kindling_fire=False)
    if r=='stair': z['rest']={'profile':'existing_srd52_hub_rest','short_rest':True,'long_rest_gp':None}
    c['locations'].append(z)
for a,b,req in [('loc.bm.harbor','gate',always()),('loc.bm.harbor','dax',always()),('gate','stair',cf('fact.bmu.admitted')),('stair','ossuary',always()),('ossuary','gallery',resolved('ossuary')),('ossuary','pens',resolved('ossuary')),('ossuary','chapel',resolved('ossuary')),('gallery','study',always())]:
    start=loc(a); end=loc(b); rid='route.bmu.'+start.split('.')[-1]+'_'+b
    c['routes'].append(entity(rid,'Location graph',start=start,end=end,outbound_label=t('choice.descend' if (a,b)==('gate','stair') else 'name.'+b),return_label=t('bm.name.harbor' if a=='loc.bm.harbor' else 'name.'+a),kind='passage' if a=='gate' and b=='stair' else 'local',duration_rounds=10,requires=req,bidirectional=True))
for who,where,name in [('ilvaren','gate','ilvaren'),('wenna','dax','wenna'),('sefton','chapel','sefton'),('loyalist_1','chapel','loyalist'),('loyalist_2','chapel','loyalist')]+[(f'skeleton_{i}','ossuary',None) for i in range(1,5)]+[(f'zombie_{i}','ossuary',None) for i in range(1,3)]+[(f'ghoul_{i}','pens',None) for i in range(1,3)]:
    z=entity(actor(who),'Identity and ownership; Encounters and exact rules',location=loc(where))
    if name: z['name']=t('name.'+name)
    c['actors'].append(z)
for q,states,terminal,success in [('chart',['unavailable','offered','active','full','partial','abandoned'],['full','partial','abandoned'],['full']),('papers',['unavailable','active','delivered'],['delivered'],['delivered'])]:
    c['quests'].append(entity('quest.bmu.'+q,'Quest and fact transitions',title=t('quest.'+q),objective=t('objective.'+q),giver=actor('ilvaren'),states=states,initial='unavailable',terminal=terminal,required_success=success))
c['rewards']=[entity('reward.bmu.chart','Quest and fact transitions; Reward and progression review',quest='quest.bmu.chart',policy='once_per_campaign_instance',variants=[{'id':'full','gp':60,'party_xp':1200,'quest_status':'full'},{'id':'partial','gp':20,'party_xp':400,'quest_status':'partial'}]),entity('reward.bmu.papers','Quest and fact transitions',quest='quest.bmu.papers',consumes_source='source.bmu.papers',policy='once_per_campaign_instance',variants=[{'id':'delivered','gp':25,'party_xp':300,'quest_status':'delivered'}])]
for e,xp in [('ossuary',300),('pens',400),('loyalists',500)]: c['rewards'].append(entity('reward.bmu.'+e,'Encounters and exact rules',policy='once_per_campaign_instance',variants=[{'id':'resolved','gp':0,'party_xp':xp}]))
c['items']=[entity('item.bmu.papers','Traps and the strongbox: item.bmu.papers',name=t('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0)]
c['item_sources']=[entity('source.bmu.papers','Revision 2 clarifications: working papers; Traps and the strongbox',location=loc('study'),item='item.bmu.papers',initially_revealed=True,visible_when=light(),quantity=1,transferable=True,leave_policy='return_to_source')]
c['documents']=[entity('document.bmu.recommendation','Revision 2 clarifications: acquired recommendation',location=loc('gate'),text=t('document.recommendation'),available_when=cf('fact.bm.temple_recommendation'),portable=True)]
c['caches']=[entity('cache.bmu.pens','Traps and the strongbox: cache.bmu.pens',location=loc('pens'),perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='First lit charting after encounter resolution, including after partial reporting or abandonment. One useful missing item or none; no retry or XP.')]
c['services']=[entity('service.bmu.potions','Services: Temple potions',location='loc.bm.temple',item='potion_of_healing',price_gp=40,stock_policy='unlimited')]
stock=['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']
c['shops']=[entity('shop.bmu.dax','Services: Dax Brothers; Revision 2 clarifications: stock-only resale',location=loc('dax'),keeper=actor('wenna'),markup_percent=120,rounding='ceil_whole_gp',quality='dax',stock_policy='unlimited',buys='srd_half_cost_floor_whole_gp',buys_scope='stock',stock=[{'item':x} for x in stock]+[{'item':'iron_spikes_10','name':t('name.iron_spikes')},{'item':'torches_5','name':t('name.torch_pack')}])]
def combatant(who,srd,x,y,gear): return {'actor':actor(who),'creature':{'kind':'srd','srd_ref':srd},'x':x,'y':y,'facing':'S','recoverable_gear':gear}
rosters={
 'ossuary':[combatant('skeleton_'+str(i),'Skeleton',x,3,['shortbow','shortsword']) for i,x in enumerate([4,6,8,10],1)]+[combatant('zombie_'+str(i),'Zombie',x,6,[]) for i,x in enumerate([5,9],1)],
 'pens':[combatant('ghoul_'+str(i),'Ghoul',x,4,[]) for i,x in enumerate([5,9],1)],
 'loyalists':[combatant('sefton','Cultist Fanatic',7,2,['leather','holy_symbol']),combatant('loyalist_1','Cultist',5,4,['leather','sickle']),combatant('loyalist_2','Cultist',9,4,['leather','sickle'])]}
for e,roster in rosters.items():
    c['encounters'].append(entity('encounter.bmu.'+e,'Encounters and exact rules; Recovery and acceptance',location=loc('chapel' if e=='loyalists' else e),width=15,height=15,deployment='attacking',approach='S',combatants=roster,trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+e,reward_variant='resolved',recovery='explicit_precombat_campaign_and_party_checkpoint',noise_locations=[loc('study')] if e=='pens' else []))
c['traps']=[
 entity('trap.bmu.statue','Traps and the strongbox: trap.bmu.statue; Revision 2 clarifications: continuing-light policy',srd_trap='Fire-Casting Statue',name=t('name.statue'),location=loc('gallery'),trigger={'kind':'route','route':'route.bmu.gallery_study'},targets='all_living_heroes',save={'ability':'dexterity','dc':15},damage={'dice':2,'die':10,'damage_type':'fire'},on_success='half_damage',reset='rearm',adaptation='The whole living party crosses together within the 15-foot Cone on the gallery–study route in either direction. While armed the statue triggers on every crossing, rearming between crossings instead of each tactical turn. Searches and both disarm methods each take one minute and require carried light throughout.',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'glyph','minimum_total':10},{'id':'plate','minimum_total':15}]},disarm=[{'id':'deface','method':'carried_item_class','requires_tier':'glyph','classes':['slashing_weapon','piercing_weapon','thieves_tools']},{'id':'wedge','method':'consume_item','requires_tier':'plate','item':'iron_spikes','quantity':1}],trigger_message=t('statue.fires'),warning={'tier':'plate','text':t('warning.statue_cross')}),
 entity('trap.bmu.needle','Traps and the strongbox: trap.bmu.needle; Revision 2 clarifications: continuing-light policy',srd_trap='Poisoned Needle',location=loc('study'),trigger={'kind':'lock','container':'container.bmu.strongbox'},targets='triggering_hero',save={'ability':'constitution','dc':11},damage={'dice':1,'die':10,'damage_type':'poison'},condition={'condition':'poisoned','duration_rounds':600},on_success='half_damage',reset='inert_after_trigger',adaptation='The lock needle targets the selected hero on a failed disarm or, while armed, before any lock-picking result. It becomes inert after one trigger; forcing does not trigger it. Search, tool disarm and picking each take one exploration minute with carried light throughout; the failed-save Poisoned duration is one hour.',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'needle','minimum_total':15}]},disarm=[{'id':'tools','method':'tool_check','requires_tier':'needle','tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15,'failure':'trigger_on_hero'}],trigger_message=t('box.needle_triggered'))]
c['containers']=[entity('container.bmu.strongbox','Traps and the strongbox: container.bmu.strongbox; Revision 2 clarifications: optional contents',location=loc('study'),name=t('name.strongbox'),lock={'tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15},requires_light=True,trap='trap.bmu.needle',force={'method':'no_roll','adaptation':'Ten minutes of forcing by any living party abstracts SRD Breaking Objects for the iron Small resilient strongbox (AC 19, 10 HP); no weapon attacks are simulated and the needle does not trigger.','noise':{'encounter':'encounter.bmu.pens','warning':t('warning.force_box')}},contents={'gp':40,'items':['potion_of_healing']},contents_policy='take_action')]

# Temple extensions and first-conversation introduction.
recommendation_req=allof({'op':'quest_status','quest':'quest.bm.survey','states':['full','partial']},cf('fact.bm.temple_recommendation',False))
action('request_recommendation','loc.bm.temple','choice.request_recommendation',recommendation_req,[{'op':'set_campaign_fact','fact':'fact.bm.temple_recommendation'}],[msg('mara.recommendation')],speaker='actor.bm.mara',once=True,anchor='Quest and fact transitions; Revision 2 clarifications: recommendation acquisition')
scene('temple_recommendation','loc.bm.temple',recommendation_req,actions=['request_recommendation'],speaker='actor.bm.mara')
no_letter_req={'op':'quest_status','quest':'quest.bm.survey','states':['refused','abandoned']}
action('ask_further_work','loc.bm.temple','choice.ask_further_work',no_letter_req,messages=[msg('mara.no_recommendation')],speaker='actor.bm.mara')
scene('temple_no_recommendation','loc.bm.temple',no_letter_req,actions=['ask_further_work'],speaker='actor.bm.mara')
action('buy_potion','loc.bm.temple','choice.buy_potion',cf('fact.bmu.admitted'),[{'op':'use_service','service':'service.bmu.potions'}],speaker='actor.bm.mara',anchor='Services: Temple potions')
scene('temple_potions','loc.bm.temple',cf('fact.bmu.admitted'),actions=['buy_potion'],speaker='actor.bm.mara',greeting={'seen_flag':'flag.bmu.potions_greeting','text':t('mara.potions')},anchor='Revision 2 clarifications: first conversation with Mara after admission')
for where in ['gate','loc.bm.temple']:
    suffix='gate' if where=='gate' else 'temple'
    action('read_recommendation_'+suffix,where,'choice.read_recommendation',cf('fact.bm.temple_recommendation'),navigation={'kind':'document','document':'document.bmu.recommendation'},anchor='Revision 2 clarifications: portable recommendation and local reread')
    scene('read_recommendation_'+suffix,where,cf('fact.bm.temple_recommendation'),actions=['read_recommendation_'+suffix])

# Stable free menu dismissal does not move the party.
for where in ['gate','dax','loc.bm.temple']:
    suffix='temple' if where=='loc.bm.temple' else where
    action('leave_'+suffix,where,'choice.leave',navigation={'kind':'dismiss'})
action('ask_quality','dax','choice.ask_quality',messages=[msg('wenna.quality')],speaker='wenna')
action('ask_buyback','dax','choice.ask_buyback',messages=[msg('wenna.buyback')],speaker='wenna')
scene('dax','dax',paragraphs=['wenna.welcome'],actions=['ask_quality','ask_buyback','leave_dax'],speaker='wenna')
scene('temple_leave','loc.bm.temple',actions=['leave_temple'],speaker='actor.bm.mara')
scene('gate_no_letter','gate',cf('fact.bm.temple_recommendation',False),paragraphs=['ilvaren.no_letter'],actions=['leave_gate'],speaker='ilvaren')
scene('gate_first_offer','gate',allof(cf('fact.bm.temple_recommendation'),quest('chart','unavailable')),paragraphs=['ilvaren.offer'],actions=['accept_commission','leave_gate'],speaker='ilvaren',on_talk=[transition('chart','unavailable','offered')])
scene('gate_offered','gate',allof(cf('fact.bm.temple_recommendation'),quest('chart','offered')),paragraphs=['ilvaren.offer'],actions=['accept_commission','leave_gate'],speaker='ilvaren')
action('accept_commission','gate','choice.accept_commission',allof(cf('fact.bm.temple_recommendation'),quest('chart','offered')),[transition('chart','offered','active'),transition('papers','unavailable','active'),{'op':'set_campaign_fact','fact':'fact.bmu.admitted'}],[msg('ilvaren.warning_novice',{'op':'party_level_below','level':2}),msg('ilvaren.accepted')],speaker='ilvaren',once=True,anchor='Quest and fact transitions: accept commission')
scene('gate_active','gate',quest('chart','active'),actions=['report_full','report_partial','abandon','leave_gate'],speaker='ilvaren')
scene('gate_settled','gate',quest('chart','full','partial','abandoned'),paragraphs=['ilvaren.repeat'],actions=['leave_gate'],speaker='ilvaren')
observations=[obs(r) for r in rooms]
for state,lo,hi,label in [('full',6,6,'report_full'),('partial',1,5,'report_partial'),('abandoned',0,0,'abandon')]:
    effects=[transition('chart','active',state)]
    if state!='abandoned': effects.append(claim('chart',state))
    kw={} if state=='full' else {'confirmation':t('warning.'+('abandon' if state=='abandoned' else state))}
    action(label,'gate','choice.'+label,allof(quest('chart','active'),facts(observations,lo,hi)),effects,[msg('ilvaren.'+state),msg('ilvaren.breach',facts([obs('chapel')],1,1)),msg('ending.'+state)],speaker='ilvaren',once=True,anchor='Quest and fact transitions: report settlement; Scene and text selection',**kw)
papers_req=allof(quest('papers','active'),source_state('carried'))
action('deliver_papers','gate','choice.deliver_papers',papers_req,[{'op':'consume_source','source':'source.bmu.papers'},transition('papers','active','delivered'),claim('papers','delivered')],[msg('ilvaren.papers')],speaker='ilvaren',once=True,anchor='Quest and fact transitions: independent papers delivery')
scene('gate_deliver_papers','gate',papers_req,actions=['deliver_papers'],speaker='ilvaren')

# First charts are independent of the commission's current status.
for r in rooms:
    guards=[facts([obs(r)],0,0)]
    if r in ['ossuary','pens']: guards.append(resolved(r))
    if r=='chapel': guards.append(resolved('loyalists'))
    if r in ['ossuary','gallery','study','pens']: guards.append(light(10))
    effects=[{'op':'learn','fact':obs(r)}]
    messages=[msg('observation.'+r)]
    if r=='pens':
        effects.append({'op':'inspect_cache','cache':'cache.bmu.pens'})
        messages.append(msg('cache.found',{'op':'cache_revealed','cache':'cache.bmu.pens','value':True}))
    req=allof(*guards)
    action('chart_'+r,r,'choice.chart',req,effects,messages,duration=10,once=True,anchor='Quest and fact transitions: room chart rules; Revision 2 clarifications: chart after settlement')
    scene('chart_'+r,r,req,actions=['chart_'+r])

# Explicit player starts and separate engine-owned completion callbacks.
for e in ['ossuary','pens','loyalists']:
    where='chapel' if e=='loyalists' else e
    action('attack_'+e,where,'choice.attack_'+e,enc(e),[{'op':'start_encounter','encounter':'encounter.bmu.'+e}],confirmation=t('warning.attack_'+e),anchor='Encounters and exact rules')
    action('complete_'+e,where,'choice.attack_'+e,enc(e),[{'op':'resolve_encounter','encounter':'encounter.bmu.'+e,'method':'combat'}],once=True,encounter='encounter.bmu.'+e,anchor='Encounters and exact rules: encounter completion')
    c['actions'][-1]['trigger']='combat_resolved'
    action('withdraw_'+e,where,'choice.withdraw',enc(e),navigation={'kind':'dismiss'},anchor='Encounters and exact rules: precombat withdrawal; Location graph')
    scene('encounter_'+e,where,enc(e),paragraphs=['sefton.first'] if e=='loyalists' else [],actions=(['let_leave'] if e=='loyalists' else [])+['attack_'+e,'withdraw_'+e],speaker='sefton' if e=='loyalists' else None)
action('let_leave','chapel','choice.let_leave',enc('loyalists'),[{'op':'resolve_encounter','encounter':'encounter.bmu.loyalists','method':'departed'}],[msg('sefton.departing')],speaker='sefton',once=True,anchor='Encounters and exact rules: peaceful loyalist departure; Revision 2 clarifications: departure message')

# Repeatable searches remain offered after maximum discovery and any trap outcome.
action('search_gallery','gallery','choice.search_gallery',light(10),[{'op':'search_trap','trap':'trap.bmu.statue'}],[msg('search.nothing',found('statue','glyph',False)),msg('search.glyph',found('statue','glyph')),msg('search.plate',found('statue','plate'))],duration=10,anchor='Traps and the strongbox: statue search; Revision 2 clarifications: repeatable searches')
for method,tier,line in [('deface','glyph','statue.defaced'),('wedge','plate','statue.wedged')]:
    action(method,'gallery','choice.'+method,allof(light(10),armed('statue'),found('statue',tier)),[{'op':'disarm_trap','trap':'trap.bmu.statue','method':method}],[msg(line,{'op':'trap_status','trap':'trap.bmu.statue','state':'disarmed'})],duration=10,anchor='Traps and the strongbox: statue disarm; Revision 2 clarifications: continuing-light policy')
scene('gallery_devices','gallery',light(),actions=['search_gallery','deface','wedge'])
action('search_box','study','choice.search_box',light(10),[{'op':'search_trap','trap':'trap.bmu.needle'}],[msg('box.search_nothing',found('needle','needle',False)),msg('box.needle_found',found('needle','needle'))],duration=10,anchor='Traps and the strongbox: needle search; Revision 2 clarifications: repeatable searches')
action('disarm_needle','study','choice.disarm_needle',allof(light(10),armed('needle'),found('needle','needle')),[{'op':'disarm_trap','trap':'trap.bmu.needle','method':'tools'}],[msg('box.needle_disarmed',{'op':'trap_status','trap':'trap.bmu.needle','state':'disarmed'})],duration=10,anchor='Revision 2 clarifications: needle success copy and continuing light; Traps and the strongbox')
action('pick_lock','study','choice.pick_lock',allof(light(10),opened(False)),[{'op':'pick_lock','container':'container.bmu.strongbox'}],[msg('box.picked',opened()),msg('box.pick_failed',opened(False)),msg('box.contents',opened())],duration=10,anchor='Traps and the strongbox: pick lock; Revision 2 clarifications: optional contents')
action('force_box','study','choice.force_box',allof(light(100),opened(False)),[{'op':'force_container','container':'container.bmu.strongbox'}],[msg('box.forced',opened()),msg('box.contents',opened())],duration=100,anchor='Traps and the strongbox: force open; Recovery and acceptance; Revision 2 clarifications: optional contents')
scene('study_devices','study',light(),actions=['search_box','disarm_needle','pick_lock','force_box'])
paper_pick=allof(light(),quest('papers','active'),source_state('available'))
action('take_papers','study','choice.take_papers',paper_pick,[{'op':'take_source','source':'source.bmu.papers'}],anchor='Traps and the strongbox: item.bmu.papers; Revision 2 clarifications: source visibility')
scene('papers_present','study',allof(light(),source_state('available')),paragraphs=['papers.found'],actions=['take_papers'])

# JSON syntax is a valid YAML 1.2 serialization; no repository imports or validation.
with (OUT/'candidate.yaml').open('w',encoding='utf-8',newline='\n') as f:
    json.dump(c,f,ensure_ascii=False,indent=2)
    f.write('\n')

report='''# BM13 revision-3 generator run 05

One raw adventure-candidate v3 was authored from the supplied packet. No validator, evaluator, tests, implementation, fixture, oracle, campaign plan, earlier candidate or evaluation was read or run. No links were followed. No additional agent, model override, commit or push was used. Shared filesystem access is not OS isolation.

The exposed role identifies Codex based on GPT-6. An exact serving model identifier, reasoning setting, temperature and sampling settings were not exposed; no stronger model or settings claim is made.

Read inventory:

- run-05/prompt.md and packet/manifest.json.
- packet/docs/adventures/blackmarsh/UNDERCASTLE.md (full).
- packet/docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md (full).
- packet/content/text/blackmarsh_undercastle.yaml (full, three sequential chunks).
- packet/docs/adventure-candidates/v3.schema.json (full schema object, split into ordered definition groups and root fields after an initially truncated tool display).
- packet/docs/adventure-candidates-v3.md (full).
- packet/docs/adventure-candidates/authoring-guide-v2.md (full).
- packet/docs/adventure-candidates/authoring-guide-v3.md (full).
- packet/docs/adventure-candidates/authoring-guide-v4.md (full).
- packet/docs/adventure-candidates/authoring-guide-v5.md (full).
- packet/docs/adventures/blackmarsh/opening-extension-surface.json (full).
- packet/docs/adventures/blackmarsh/IMPORT_PROCEDURE_UNDERCASTLE_V3.md (full).

A directory listing and two file lengths were inspected only within the packet. The manifest original paths and LF digests are copied into exactly three content-source declarations. Source contracts revision 2 and guides 4–5 take precedence over older manuscript/catalog contexts and guide patterns. The generated Python helper uses only standard-library JSON and pathlib and is invoked with -I using the supplied bundled interpreter; it performs serialization, not repository validation. Candidate and report are UTF-8 with LF newlines. The candidate uses JSON syntax, a YAML 1.2 subset, to avoid serializer ambiguity.

Authored assumptions:

- One minute equals ten rounds; one hour equals 600 rounds. All eight movement edges cost ten rounds in both directions. Only the gate-to-stair cross-site edge uses passage; same-site edges use local.
- The recommendation document is anchored at the owned gate because documents cannot be anchored at an imported temple. Its acquisition predicate and portable flag make it readable anywhere after acquisition; temple and gate reread choices use typed document navigation.
- entry_level 2 describes the intended quartet. No level prerequisite blocks admission; the novice dialogue is selected for any living hero below level 2.
- The supported primitives are assumed to enforce their published living-hero, tool, capacity, payment, loot atomicity, persistent discovery, checkpoint and timed-status policies. The condition vocabulary has no general living-party predicate; none was invented. All timed dark interactions explicitly require enough carried light for the full duration.
- Exact creature names from the packet are used as srd_ref values. No unexposed registry, numeric creature statistics or variant is invented. Likewise ordinary equipment uses the source's engine-style keys and backend prices.
- Abandonment makes a terminal quest transition with no reward claim or payout. Papers settlement explicitly consumes the carried source, transitions its independent quest and claims its source-linked event in one result.
- Search results use persisted best discovery. Search actions remain repeatable even after disarm or trigger. Both traps have distinct nonempty adaptation declarations. Needle-success copy uses disarmed status, not merely unarmed status.
- Charts have no active-quest guard. First lit pens charting still inspects the cache after partial settlement or abandonment. Opening and optional ordinary loot collection are separate through take_action policy, and no collection action or unreviewed label is invented.

Unrepresentable or consumer-bound requirements:

- The typed navigation vocabulary cannot perform literal one-click physical withdrawal along a route. Withdraw dismisses the encounter menu; the declared return edge remains the physical retreat and costs one minute. Instant movement was not invented.
- A candidate cannot certify tactical stat implementation, exact creature AI/spell use, optional decision resolvers, save/reload, checkpoint recovery or combined campaign consumers. It declares exact SRD references and policies; execution remains untested in this blind run.
- The pending site-map asset cannot encode geometry or an entrance-stair-only public map mask. Location discovery and lighting are declared; artwork, masking, darkness-hidden room pictures, normal controls, registration and desktop/player journey acceptance remain separate integration work.
- The schema has no dedicated combat-lighting adaptation field. The source's party-lit arena abstraction is explicitly recorded in reward_review; no tactical light simulation is claimed.
- Shop buy/sell list labels, Dax-quality property label, dynamic removal of the force-action label's ellipsis when no noise confirmation is required, and the stair Short Rest control depend on their existing consumers. The package declares shop/rest/noise policies without inventing unsupported UI fields.
- A generic living-party prerequisite, explicit no-entry-refill toggle, advancement/class quartet restriction and source-specific clock/RNG rollback declarations are not schema fields. Existing published engine and joined-opening behavior must provide these guarantees; no additional restrictions or policy fields were fabricated.

No runtime acceptance or complete source-fidelity pass is claimed. The raw files are ready for the separate authorized evaluation and must not be silently repaired from its feedback.

'''+notice+'\n'
with (OUT/'generation-report.md').open('w',encoding='utf-8',newline='\n') as f:
    f.write(report)
