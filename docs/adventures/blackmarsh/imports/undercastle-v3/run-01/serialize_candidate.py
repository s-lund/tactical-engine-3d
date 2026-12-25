from pathlib import Path
import json
OUT=Path(r'C:/Users/big10/projects/tactical-engine/docs/adventures/blackmarsh/imports/undercastle-v3/run-01')
def text(s): return {'text_id':'bmu.'+s}
def ev(anchor): return [{'source':'source.contracts','anchor':anchor,'derivation':'authored'}]
def ent(id,anchor,**kw): return dict(id=id,evidence=ev(anchor),**kw)
def always(): return {'op':'always'}
def allof(*cs): return {'op':'all','conditions':list(cs)}
def anyof(*cs): return {'op':'any','conditions':list(cs)}
def cf(f,v=True): return {'op':'campaign_fact','fact':f,'value':v}
def qs(q,*ss): return {'op':'quest_status','quest':q,'states':list(ss)}
def light(n=0): return {'op':'carried_light','minimum_rounds':n,'active':True}
def es(e,s='unresolved'): return {'op':'encounter_status','encounter':'encounter.bmu.'+e,'state':s}
def resolved(e): return anyof(es(e,'combat'),es(e,'departed'),es(e,'peaceful'))
def facts(fs,lo,hi): return {'op':'facts','facts':fs,'minimum':lo,'maximum':hi}
def found(t,tier,v=True): return {'op':'trap_found','trap':'trap.bmu.'+t,'tier':tier,'value':v}
def armed(t): return {'op':'trap_armed','trap':'trap.bmu.'+t,'value':True}
def opened(v=True): return {'op':'container_open','container':'container.bmu.strongbox','value':v}
def source(s): return {'op':'source_state','source':'source.bmu.papers','state':s}
def effect(op,**kw): return dict(op=op,**kw)
def msg(s,c=None): return {'when':c or always(),'text':text(s)}
def transition(q,frm,to): return effect('transition_quest',quest=q,from_states=[frm],to_state=to)
def loc(s): return 'loc.bmu.'+s
def aid(s): return 'action.bmu.'+s
def act(s,l,label,requires=None,duration=0,effects=None,messages=None,**kw):
    c['actions'].append(ent(aid(s),'Scene and text selection; Quest and fact transitions; Traps and the strongbox',location=l,label=text(label),requires=requires or always(),duration_rounds=duration,resolution={'kind':'fixed','result':{'effects':effects or [],'messages':messages or []}},**kw))
    return aid(s)
def scene(s,l,requires=None,paragraphs=None,actions=None,**kw):
    c['scenes'].append(ent('scene.bmu.'+s,'Scene and text selection; Revision 2 clarifications',location=l,requires=requires or always(),paragraphs=[text(x) for x in (paragraphs or [])],actions=actions or [],**kw))
def nav(s,l,label='choice.leave',requires=None,kind='dismiss',**kw): return act(s,l,label,requires=requires,navigation={'kind':kind,**kw})
notice='This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.'
c={'format':'adventure-candidate','schema_version':3,'profile':'authored-district-v3','id':'blackmarsh_undercastle','campaign':'blackmarsh','package_version':2,'title':text('name.undercastle_site'),'text_catalog':'blackmarsh_undercastle','rules_pdf':'rules/SRD_CC_v5.2.pdf',
'sources':[
{'id':'source.manuscript','path':'docs/adventures/blackmarsh/UNDERCASTLE.md','sha256_lf':'6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241'},
{'id':'source.contracts','path':'docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md','sha256_lf':'989b56f1101ba5ec1a11d673caa87ba8d21ad5e57e80a8df06affb0f4a31969d'},
{'id':'source.text','path':'content/text/blackmarsh_undercastle.yaml','sha256_lf':'95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404'}],
'entry':'loc.bm.harbor','party_size':4,'entry_level':2,
'reward_review':'Source contracts, Reward and progression review: encounter XP 300 + 400 + 500, full chart 1200 and papers 300 = 2700 party XP, split among four heroes. Peaceful loyalist departure uses the same event as combat. Full chart plus papers pays 85 gp; optional box collection adds 40 gp. Partial chart pays 20 gp and 400 party XP; abandonment pays nothing. No trap XP. Intended entry is level 2, but recommendation admits level-1 parties with advice only. Arena darkness is adapted as if lit by carried light. Dax quality is the source-declared nonmagical nonstacking +1 on weapon attacks and checks using tools; no armor or gear bonus. Torch packs adapt gp-only currency. '+notice,
'extends':[{'package':'blackmarsh_opening','package_version':1,'sites':['site.bm.castle'],'locations':[{'id':'loc.bm.harbor','site':'site.bm.castle','name':{'text_id':'bm.name.harbor'}},{'id':'loc.bm.temple','site':'site.bm.castle','name':{'text_id':'bm.name.temple'}}],'actors':[{'id':'actor.bm.mara','location':'loc.bm.temple'}],'quests':[{'id':'quest.bm.survey','states':['full','partial','refused','abandoned']}],'campaign_facts':[]}],
'accept_defeat':{'label':text('choice.accept_defeat'),'confirmation':text('warning.accept_defeat'),'scope':'campaign'},
'sites':[ent('site.bm.undercastle','Identity and ownership; Location graph',name=text('name.undercastle_site'),source_key='blackmarsh.town.01',map_asset='asset.bmu.undercastle_map')],
'assets':[ent('asset.bmu.undercastle_map','Location graph: public undercastle map shows entrance stair only',role='site_map',status='pending_visual_review',subjects=['site.bm.undercastle'],visibility='revealed_interior')]}
for field in ['locations','routes','actors','quests','campaign_facts','flags','facts','items','item_sources','documents','rewards','encounters','traps','containers','caches','services','shops','actions','scenes','obstacles']: c[field]=[]
rooms=['stair','ossuary','gallery','study','pens','chapel']
observations=['observation.bmu.'+r for r in rooms]
for r in ['gate','dax']+rooms:
    fallback={'gate':'gate.description','dax':'dax.description','stair':'stair.description','ossuary':'ossuary.guarded','gallery':'gallery.dark','study':'study.dark','pens':'pens.guarded','chapel':'chapel.occupied'}[r]
    variants=[]
    if r in ['gallery','study']: variants=[{'when':light(),'text':text(r+'.lit')}]
    if r in ['ossuary','pens']: variants=[{'when':resolved(r),'text':text(r+'.cleared')}]
    if r=='chapel': variants=[{'when':es('loyalists','departed'),'text':text('chapel.after_departed')},{'when':es('loyalists','combat'),'text':text('chapel.after_combat')}]
    li=ent(loc(r),'Location graph; Scene and text selection',site='site.bm.castle' if r in ['gate','dax'] else 'site.bm.undercastle',name=text('name.'+r),description={'fallback':text(fallback),'variants':variants},lighting='bright' if r in ['gate','dax'] else 'dim' if r in ['stair','chapel'] else 'dark',map_layer='exterior' if r in ['gate','dax'] else 'interior',initially_known=r in ['gate','dax'],map_reveal='on_visit',kindling_fire=False)
    if r=='stair': li['rest']={'profile':'existing_srd52_hub_rest','short_rest':True,'long_rest_gp':None}
    c['locations'].append(li)
edges=[('harbor_gate','loc.bm.harbor',loc('gate'),always()),('harbor_dax','loc.bm.harbor',loc('dax'),always()),('gate_stair',loc('gate'),loc('stair'),cf('fact.bmu.admitted')),('stair_ossuary',loc('stair'),loc('ossuary'),always()),('ossuary_gallery',loc('ossuary'),loc('gallery'),resolved('ossuary')),('ossuary_pens',loc('ossuary'),loc('pens'),resolved('ossuary')),('ossuary_chapel',loc('ossuary'),loc('chapel'),resolved('ossuary')),('gallery_study',loc('gallery'),loc('study'),always())]
for n,start,end,req in edges:
    ret={'text_id':'bm.name.harbor'} if start=='loc.bm.harbor' else text('name.'+start.split('.')[-1])
    out=text('choice.descend') if n=='gate_stair' else text('name.'+end.split('.')[-1])
    c['routes'].append(ent('route.bmu.'+n,'Location graph',start=start,end=end,outbound_label=out,return_label=ret,kind='passage' if n=='gate_stair' else 'local',duration_rounds=10,requires=req,bidirectional=True))
for name,room in [('ilvaren','gate'),('wenna','dax'),('sefton','chapel'),('loyalist_1','chapel'),('loyalist_2','chapel')]+[(f'skeleton_{i}','ossuary') for i in range(1,5)]+[(f'zombie_{i}','ossuary') for i in range(1,3)]+[(f'ghoul_{i}','pens') for i in range(1,3)]:
    a=ent('actor.bmu.'+name,'Identity and ownership; Encounters and exact rules',location=loc(room))
    if name in ['ilvaren','wenna','sefton']: a['name']=text('name.'+name)
    if name.startswith('loyalist'): a['name']=text('name.loyalist')
    c['actors'].append(a)
for q,states,terminal,success in [('chart',['unavailable','offered','active','full','partial','abandoned'],['full','partial','abandoned'],['full']),('papers',['unavailable','active','delivered'],['delivered'],['delivered'])]:
    c['quests'].append(ent('quest.bmu.'+q,'Quest and fact transitions',title=text('quest.'+q),objective=text('objective.'+q),giver='actor.bmu.ilvaren',states=states,initial='unavailable',terminal=terminal,required_success=success))
for f in ['fact.bm.temple_recommendation','fact.bmu.admitted']: c['campaign_facts'].append(ent(f,'Identity and ownership; Quest and fact transitions',type='boolean'))
c['flags'].append(ent('flag.bmu.potions_greeting','Revision 2 clarifications: first conversation with Mara after admission',initial=False))
for r in rooms: c['facts'].append(ent('observation.bmu.'+r,'Quest and fact transitions: observations and room chart rules',text=text('observation.'+r)))
c['items'].append(ent('item.bmu.papers','Traps and the strongbox: item.bmu.papers',name=text('name.papers'),weight_lb=2,kind='quest_bundle',sale_value_gp=0))
c['item_sources'].append(ent('source.bmu.papers','Revision 2 clarifications: papers visible on lit desk; Traps and the strongbox',location=loc('study'),item='item.bmu.papers',initially_revealed=True,visible_when=light(),quantity=1,transferable=True,leave_policy='return_to_source'))
c['documents'].append(ent('document.bmu.recommendation','Revision 2 clarifications: acquired recommendation available anywhere',location=loc('gate'),text=text('document.recommendation'),available_when=cf('fact.bm.temple_recommendation'),portable=True))
for q,variants in [('chart',[('full',60,1200),('partial',20,400)]),('papers',[('delivered',25,300)])]:
    e=ent('reward.bmu.'+q,'Quest and fact transitions; Reward and progression review',quest='quest.bmu.'+q,policy='once_per_campaign_instance',variants=[{'id':v,'gp':gp,'party_xp':xp,'quest_status':v} for v,gp,xp in variants])
    if q=='papers': e['consumes_source']='source.bmu.papers'
    c['rewards'].append(e)
for e,xp in [('ossuary',300),('pens',400),('loyalists',500)]: c['rewards'].append(ent('reward.bmu.'+e,'Encounters and exact rules; Reward and progression review',policy='once_per_campaign_instance',variants=[{'id':'resolved','gp':0,'party_xp':xp}]))
def combatant(a,creature,x,y,gear): return {'actor':'actor.bmu.'+a,'creature':{'kind':'srd','srd_ref':creature},'x':x,'y':y,'facing':'S','recoverable_gear':gear}
rosters={'ossuary':[combatant('skeleton_'+str(i+1),'Skeleton',x,3,['shortbow','shortsword']) for i,x in enumerate([4,6,8,10])]+[combatant('zombie_'+str(i+1),'Zombie',x,6,[]) for i,x in enumerate([5,9])],'pens':[combatant('ghoul_'+str(i+1),'Ghoul',x,4,[]) for i,x in enumerate([5,9])],'loyalists':[combatant('sefton','Cultist Fanatic',7,2,['leather','holy_symbol']),combatant('loyalist_1','Cultist',5,4,['leather','sickle']),combatant('loyalist_2','Cultist',9,4,['leather','sickle'])]}
for e,roster in rosters.items():
    c['encounters'].append(ent('encounter.bmu.'+e,'Encounters and exact rules; Recovery and acceptance',location=loc('chapel' if e=='loyalists' else e),width=15,height=15,deployment='attacking',approach='S',combatants=roster,trigger='explicit_confirmed_action',salvage='dead_actors_declared_gear_only',reward_event='reward.bmu.'+e,reward_variant='resolved',recovery='explicit_precombat_campaign_and_party_checkpoint',noise_locations=[loc('study')] if e=='pens' else []))
c['traps']=[ent('trap.bmu.statue','Traps and the strongbox: trap.bmu.statue; Revision 2 clarifications',srd_trap='Fire-Casting Statue',name=text('name.statue'),location=loc('gallery'),trigger={'kind':'route','route':'route.bmu.gallery_study'},targets='all_living_heroes',save={'ability':'dexterity','dc':15},damage={'dice':2,'die':10,'damage_type':'fire'},on_success='half_damage',reset='rearm',adaptation='The whole party crosses together within the 15-foot Cone on the gallery-study route in either direction. The statue resets for each crossing instead of each combat turn. Searches and disarming take one exploration minute; carried light is required throughout. Detect Magic and Arcana study are outside this slice.',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'glyph','minimum_total':10},{'id':'plate','minimum_total':15}]},disarm=[{'id':'deface','method':'carried_item_class','requires_tier':'glyph','classes':['slashing_weapon','piercing_weapon','thieves_tools']},{'id':'wedge','method':'consume_item','requires_tier':'plate','item':'iron_spikes','quantity':1}],trigger_message=text('statue.fires'),warning={'tier':'plate','text':text('warning.statue_cross')}),
ent('trap.bmu.needle','Traps and the strongbox: container.bmu.strongbox and trap.bmu.needle; Revision 2 clarifications',srd_trap='Poisoned Needle',location=loc('study'),trigger={'kind':'lock','container':'container.bmu.strongbox'},targets='triggering_hero',save={'ability':'constitution','dc':11},damage={'dice':1,'die':10,'damage_type':'poison'},on_success='half_damage',reset='inert_after_trigger',condition={'condition':'poisoned','duration_rounds':600},adaptation='Exploration lock interaction targets the selected hero: armed picking triggers the needle before the lock check regardless of success, and failed disarming triggers it on that hero. Search, disarm and pick each take one minute with carried light throughout. After one trigger the needle is inert; ten-minute no-roll forcing bypasses it.',discovery={'skill':'perception','policy':'each_eligible_living_hero_best_total_repeatable','requires_light':True,'tiers':[{'id':'needle','minimum_total':15}]},disarm=[{'id':'disarm','method':'tool_check','requires_tier':'needle','tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15,'failure':'trigger_on_hero'}],trigger_message=text('box.needle_triggered'))]
c['containers'].append(ent('container.bmu.strongbox','Traps and the strongbox; Revision 2 clarifications: separate opening and optional contents',location=loc('study'),name=text('name.strongbox'),lock={'tool':'thieves_tools','ability':'dexterity','skill':'sleight_of_hand','dc':15},requires_light=True,trap='trap.bmu.needle',force={'method':'no_roll','adaptation':'Ten minutes of forcing abstracts Breaking Objects for a Small resilient iron box (AC 19, 10 HP); no weapon attacks are simulated and the needle is bypassed.','noise':{'encounter':'encounter.bmu.pens','warning':text('warning.force_box')}},contents={'gp':40,'items':['potion_of_healing']},contents_policy='take_action'))
c['caches'].append(ent('cache.bmu.pens','Traps and the strongbox: cache.bmu.pens; Revision 2 clarifications',location=loc('pens'),perception_dc=12,policy='first_lit_inspection_each_living_member_no_retry',gear_pool=['chain_shirt','shield','healers_kit'],selection='one_missing_usable_or_none_frozen_on_discovery',reward_note='First lit chart after resolution inspects once, including after partial report or abandonment; at most one useful missing item, no retry and no XP.'))
c['services'].append(ent('service.bmu.potions','Services: Temple potions',location='loc.bm.temple',item='potion_of_healing',price_gp=40,stock_policy='unlimited'))
stock=[{'item':x} for x in ['dagger','mace','spear','shortsword','scimitar','longsword','greatsword','shortbow','longbow','leather','studded_leather','chain_shirt','chain_mail','shield','thieves_tools','healers_kit']]
stock += [{'item':'iron_spikes_10','name':text('name.iron_spikes')},{'item':'torches_5','name':text('name.torch_pack')}]
c['shops'].append(ent('shop.bmu.dax','Services: Dax Brothers; Revision 2 clarifications: stock-only resale',location=loc('dax'),keeper='actor.bmu.wenna',markup_percent=120,rounding='ceil_whole_gp',stock=stock,stock_policy='unlimited',quality='dax',buys='srd_half_cost_floor_whole_gp',buys_scope='stock'))
recommend=allof(qs('quest.bm.survey','full','partial'),cf('fact.bm.temple_recommendation',False))
a=act('request_recommendation','loc.bm.temple','choice.request_recommendation',recommend,effects=[effect('set_campaign_fact',fact='fact.bm.temple_recommendation')],messages=[msg('mara.recommendation')],speaker='actor.bm.mara')
scene('temple_recommendation','loc.bm.temple',recommend,actions=[a],speaker='actor.bm.mara')
refuse=qs('quest.bm.survey','refused','abandoned')
a=act('ask_further_work','loc.bm.temple','choice.ask_further_work',refuse,messages=[msg('mara.no_recommendation')],speaker='actor.bm.mara')
scene('temple_no_recommendation','loc.bm.temple',refuse,actions=[a],speaker='actor.bm.mara')
a=act('buy_potion','loc.bm.temple','choice.buy_potion',cf('fact.bmu.admitted'),effects=[effect('use_service',service='service.bmu.potions')],speaker='actor.bm.mara')
scene('temple_potions','loc.bm.temple',cf('fact.bmu.admitted'),actions=[a],speaker='actor.bm.mara',greeting={'seen_flag':'flag.bmu.potions_greeting','text':text('mara.potions')})
for suffix,l in [('temple','loc.bm.temple'),('gate',loc('gate'))]:
    a=nav('read_recommendation_'+suffix,l,'choice.read_recommendation',cf('fact.bm.temple_recommendation'),kind='document',document='document.bmu.recommendation')
    scene('read_recommendation_'+suffix,l,cf('fact.bm.temple_recommendation'),actions=[a])
qa=act('ask_quality',loc('dax'),'choice.ask_quality',messages=[msg('wenna.quality')],speaker='actor.bmu.wenna')
ba=act('ask_buyback',loc('dax'),'choice.ask_buyback',messages=[msg('wenna.buyback')],speaker='actor.bmu.wenna')
dl=nav('leave_dax',loc('dax'))
scene('dax',loc('dax'),paragraphs=['wenna.welcome'],actions=[qa,ba,dl],speaker='actor.bmu.wenna')
gl=nav('leave_gate',loc('gate'))
scene('gate_no_letter',loc('gate'),cf('fact.bm.temple_recommendation',False),paragraphs=['ilvaren.no_letter'],actions=[gl],speaker='actor.bmu.ilvaren')
offer=allof(cf('fact.bm.temple_recommendation'),qs('quest.bmu.chart','unavailable'))
scene('gate_first_offer',loc('gate'),offer,paragraphs=['ilvaren.offer'],actions=[gl],speaker='actor.bmu.ilvaren',on_talk=[transition('quest.bmu.chart','unavailable','offered')])
accept=act('accept_commission',loc('gate'),'choice.accept_commission',allof(cf('fact.bm.temple_recommendation'),qs('quest.bmu.chart','offered')),effects=[transition('quest.bmu.chart','offered','active'),transition('quest.bmu.papers','unavailable','active'),effect('set_campaign_fact',fact='fact.bmu.admitted')],messages=[msg('ilvaren.warning_novice',{'op':'party_level_below','level':2}),msg('ilvaren.accepted')],speaker='actor.bmu.ilvaren')
scene('gate_offered',loc('gate'),allof(cf('fact.bm.temple_recommendation'),qs('quest.bmu.chart','offered')),paragraphs=['ilvaren.offer'],actions=[accept,gl],speaker='actor.bmu.ilvaren')
report_actions=[]
for state,lo,hi,label in [('full',6,6,'choice.report_full'),('partial',1,5,'choice.report_partial'),('abandoned',0,0,'choice.abandon')]:
    effects=[transition('quest.bmu.chart','active',state)]
    if state!='abandoned': effects.append(effect('claim_reward',event='reward.bmu.chart',variant=state))
    kw={'speaker':'actor.bmu.ilvaren'}
    if state!='full': kw['confirmation']=text('warning.partial' if state=='partial' else 'warning.abandon')
    report_actions.append(act('report_'+state,loc('gate'),label,allof(qs('quest.bmu.chart','active'),facts(observations,lo,hi)),effects=effects,messages=[msg('ilvaren.'+state),msg('ilvaren.breach',facts(['observation.bmu.chapel'],1,1)),msg('ending.'+state)],**kw))
scene('gate_active',loc('gate'),qs('quest.bmu.chart','active'),actions=report_actions+[gl],speaker='actor.bmu.ilvaren')
scene('gate_settled',loc('gate'),qs('quest.bmu.chart','full','partial','abandoned'),paragraphs=['ilvaren.repeat'],actions=[gl],speaker='actor.bmu.ilvaren')
delivery=allof(qs('quest.bmu.papers','active'),source('carried'))
a=act('deliver_papers',loc('gate'),'choice.deliver_papers',delivery,effects=[effect('consume_source',source='source.bmu.papers'),transition('quest.bmu.papers','active','delivered'),effect('claim_reward',event='reward.bmu.papers',variant='delivered')],messages=[msg('ilvaren.papers')],speaker='actor.bmu.ilvaren')
scene('gate_papers',loc('gate'),delivery,actions=[a],speaker='actor.bmu.ilvaren')
for r in rooms:
    req=[facts(['observation.bmu.'+r],0,0)]
    if r in ['ossuary','gallery','study','pens']: req.append(light(10))
    if r in ['ossuary','pens']: req.append(resolved(r))
    if r=='chapel': req.append(resolved('loyalists'))
    eff=[effect('learn',fact='observation.bmu.'+r)]
    messages=[msg('observation.'+r)]
    if r=='pens':
        eff.append(effect('inspect_cache',cache='cache.bmu.pens'))
        messages.append(msg('cache.found',{'op':'cache_revealed','cache':'cache.bmu.pens','value':True}))
    a=act('chart_'+r,loc(r),'choice.chart',allof(*req),duration=10,effects=eff,messages=messages,once=True)
    scene('chart_'+r,loc(r),allof(*req),actions=[a])
for e in ['ossuary','pens','loyalists']:
    r='chapel' if e=='loyalists' else e
    a=act('attack_'+e,loc(r),'choice.attack_'+e,es(e),effects=[effect('start_encounter',encounter='encounter.bmu.'+e)],confirmation=text('warning.attack_'+e))
    withdraw=nav('withdraw_'+e,loc(r),'choice.withdraw',es(e))
    acts=[a,withdraw]; paragraphs=[]; kw={}
    if e=='loyalists':
        depart=act('let_leave',loc(r),'choice.let_leave',es(e),effects=[effect('resolve_encounter',encounter='encounter.bmu.loyalists',method='departed')],messages=[msg('sefton.departing')],speaker='actor.bmu.sefton')
        acts=[depart,a,withdraw]; paragraphs=['sefton.first']; kw['speaker']='actor.bmu.sefton'
    scene('encounter_'+e,loc(r),es(e),paragraphs=paragraphs,actions=acts,**kw)
    act('resolve_'+e,loc(r),'choice.attack_'+e,es(e),effects=[effect('resolve_encounter',encounter='encounter.bmu.'+e,method='combat')],trigger='combat_resolved',encounter='encounter.bmu.'+e)
a=act('search_gallery',loc('gallery'),'choice.search_gallery',light(10),duration=10,effects=[effect('search_trap',trap='trap.bmu.statue')],messages=[msg('search.nothing',found('statue','glyph',False)),msg('search.glyph',found('statue','glyph')),msg('search.plate',found('statue','plate'))])
scene('gallery_search',loc('gallery'),light(10),actions=[a])
for method,tier,message in [('deface','glyph','statue.defaced'),('wedge','plate','statue.wedged')]:
    req=allof(light(10),armed('statue'),found('statue',tier))
    a=act(method,loc('gallery'),'choice.'+method,req,duration=10,effects=[effect('disarm_trap',trap='trap.bmu.statue',method=method)],messages=[msg(message,{'op':'trap_status','trap':'trap.bmu.statue','state':'disarmed'})])
    scene('gallery_'+method,loc('gallery'),req,actions=[a])
a=act('search_box',loc('study'),'choice.search_box',light(10),duration=10,effects=[effect('search_trap',trap='trap.bmu.needle')],messages=[msg('box.search_nothing',found('needle','needle',False)),msg('box.needle_found',found('needle','needle'))])
scene('study_search',loc('study'),light(10),actions=[a])
req=allof(light(10),armed('needle'),found('needle','needle'))
a=act('disarm_needle',loc('study'),'choice.disarm_needle',req,duration=10,effects=[effect('disarm_trap',trap='trap.bmu.needle',method='disarm')],messages=[msg('box.needle_disarmed',{'op':'trap_status','trap':'trap.bmu.needle','state':'disarmed'})])
scene('study_disarm',loc('study'),req,actions=[a])
for name,op,duration,success in [('pick_lock','pick_lock',10,'box.picked'),('force_box','force_container',100,'box.forced')]:
    req=allof(light(duration),opened(False))
    messages=[msg(success,opened()),msg('box.contents',opened())]
    if name=='pick_lock': messages.insert(0,msg('box.pick_failed',opened(False)))
    a=act(name,loc('study'),'choice.'+name,req,duration=duration,effects=[effect(op,container='container.bmu.strongbox')],messages=messages)
    scene('study_'+name,loc('study'),req,actions=[a])
req=allof(light(),source('available'))
scene('study_papers_visible',loc('study'),req,paragraphs=['papers.found'])
take=allof(req,qs('quest.bmu.papers','active'))
a=act('take_papers',loc('study'),'choice.take_papers',take,effects=[effect('take_source',source='source.bmu.papers')])
scene('study_take_papers',loc('study'),take,actions=[a])
def dump_yaml(value, indent=0):
    pad=' '*indent
    if isinstance(value, dict) and value:
        lines=[]
        for key,item in value.items():
            if isinstance(item,(dict,list)) and item:
                lines.append(pad+key+':')
                lines.append(dump_yaml(item,indent+2))
            else: lines.append(pad+key+': '+json.dumps(item,ensure_ascii=False))
        return '\n'.join(lines)
    if isinstance(value,list) and value:
        lines=[]
        for item in value:
            if isinstance(item,(dict,list)) and item:
                lines.append(pad+'-')
                lines.append(dump_yaml(item,indent+2))
            else: lines.append(pad+'- '+json.dumps(item,ensure_ascii=False))
        return '\n'.join(lines)
    return pad+json.dumps(value,ensure_ascii=False)
report='''# BM13 revision-3 run 01 generation report

Produced one raw adventure-candidate v3, package blackmarsh_undercastle version 2, campaign blackmarsh. No validator, evaluator, implementation, tests, prior candidate, development fixture, oracle, campaign plan or external provenance links were read or executed. No additional agents, commit or push were used. The shared filesystem is not OS isolation.

## Exposed model and settings

The context identifies this assistant as Codex based on GPT-6. The exact deployed model identifier, reasoning effort, temperature, seed and service tier were not exposed to this generator. No model override was requested or applied. This was the fresh run-01 delegated context; parent conversation history was not used as adventure input.

## Files read

The run prompt and packet manifest were read as trial controls. The packet directory file inventory was listed to locate nested paths. Exactly the following eleven packet files were read fully (schema in four chunks and catalog in three chunks); these are original paths inside the packet:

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

The three content-source declarations use original paths and manifest LF SHA-256 values verbatim. Bundled Python was used with -I only to serialize authored data; Only standard-library pathlib and json are imported; no repository imports. PyYAML was unavailable on the first serialization attempt, before output creation; a pure standard-library YAML emitter was substituted without validation. The helper is retained in this run directory. An initial oversized shell write failed at process creation due to Windows command length; the helper was then written in bounded chunks, without changing generation inputs or obtaining feedback.

## Authoring decisions and assumptions

- Version2 contracts govern conflicts with manuscript and catalog context. Guides4/5 supersede older purchase-greeting and grant-on-open patterns.
- Entry is imported loc.bm.harbor. Only the opening surface's castle site, harbor, temple, Mara and read-only survey states are imported. The opening inn and its rests remain owned by the existing package.
- entry_level 2 describes the intended quartet; no level guard restricts admission. Novices receive the reviewed warning before the acceptance line.
- One minute is 10 rounds; one hour is 600 rounds. Source duration and carried-light requirements are on relevant actions, with intrinsic primitives supplying selected-hero/tool/capacity and living-party checks.
- The recommendation is anchored at the own gate because documents require an own location. Acquisition is the campaign fact; portable availability and temple/gate navigation use the same document. Acquiring it emits only Mara's recommendation line.
- First-conversation potion dialogue uses a dedicated initially false greeting flag, untouched by authored prerequisites or effects. Purchases remain independently repeatable.
- Charting has observation, room encounter and applicable light prerequisites, with no active-chart-quest gate. The pens chart runs the cache primitive once even after settlement.
- Both searches remain repeatable after maximum discovery and after disarm or trigger. Successful-disarm messages use trap_status disarmed. Both SRD traps have separate nonempty exploration adaptations.
- Strongbox opening never takes contents. Its take_action policy delegates optional zero-time, atomic collection to ordinary backend loot controls. Contents copy is conditional on successful opening.
- Papers are initially revealed at their desk but their available-source visibility and found paragraph require carried light. Pickup also requires the active papers quest. Carried sources remain inventory-visible under the supplied primitive policy.
- Reports atomically transition the chart and claim its single reward event; abandonment only transitions, with no reward. Papers consumption, transition and reward are independent of chart status.
- Exact creature names are used as srd_ref values; no statistics or variants are invented. Encounter callbacks stay at canonical encounter locations; pens noise uses its declared study alternative and engine checkpoint handling.
- Dax declares stock-only resale and backend price derivation. Named bundles and dax quality use the supplied typed policies.
- Every top-level identified content entity has source evidence. Nested registry identifiers, tiers, methods and reward variants inherit their declaration's evidence because their schema has no evidence slot.

## Unrepresentable requirements and consumer boundaries

- The navigation types cannot move a party through a route. Withdraw choices dismiss without state effects; physical retreat uses the bidirectional one-minute return route. Literal one-click withdraw-and-travel needs a presentation consumer preserving route cost.
- No shop-open navigation or label slots exist for Buy, Sell and Dax quality, no document title slot exists, and no rest action primitive exists. Shop lists, quality labels, document headings and stair rest controls require generic consumers. No fake effects or new prose were added.
- Conditional removal of the force-box label's ellipsis when noise is no longer relevant has no alternate reviewed label or conditional-label field. Intrinsic noise confirmation only applies while the pens encounter is unresolved.
- Art, entrance-only public map masking, room pictures and dark-state visibility, map geometry, UI registration, portable journal controls, speaker/profile integration and normal player/save/reload journeys cannot be certified by a candidate. A pending site-map request records the visual integration boundary.
- There is no general living-party condition in the schema. Chart and other exploration interactions rely on consumer living-party eligibility; no unsupported predicate was invented.
- This candidate does not implement or verify SRD creature resolvers, optional decisions, Dax equipment mechanics, transaction atomicity, encounter outcomes or checkpoint restoration. It declares the supplied contracts and registry references. Campaign-scoped Accept defeat explicitly covers opening encounters without changing their identity.
- The packet excludes the canonical SRD PDF and runtime registry. Creature and trap declarations are grounded only in supplied reviewed contracts and schema; no independent PDF or implementation verification is claimed.

No repository validation or evaluator feedback was used. These are raw generation outputs, not a validation pass claim.

'''+notice+'\n'
with (OUT/'candidate.yaml').open('w',encoding='utf-8',newline='\n') as stream:
    stream.write('# '+notice+'\n')
    stream.write(dump_yaml(c)+'\n')
with (OUT/'generation-report.md').open('w',encoding='utf-8',newline='\n') as stream: stream.write(report)
