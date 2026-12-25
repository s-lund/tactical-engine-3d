// BM23: ordinary UI turn driver derived from BM08; operator chooses the encounter strategy.
// Target active threats before turned enemies; accept Shield using the lowest offered slot.
// Set page.bm08Backend to the disposable QA backend. All gameplay uses visible controls.
async (page) => {
  const backend = page.bm08Backend;
  if (!backend) throw new Error('Set page.bm08Backend to the isolated QA backend.');
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(backend) || backend.endsWith(':8000'))
    throw new Error('BM08 journeys require disposable loopback QA services.');
  const health = await page.request.get(backend + '/_qa/health');
  if (!health.ok() || !(await health.json()).token) throw new Error('QA ownership endpoint missing.');
  const readEnvelope = () => page.evaluate(async backend => (await fetch(backend + '/campaigns/active', {
    headers: { 'X-Game-Session': sessionStorage.getItem('tactical-session-v1') }
  })).json(), backend);
  const read = async () => { const s = await readEnvelope(); return s.combat ?? {mode:s.view.mode, world:{location_id:s.view.location}, units:[]}; };
  const idle = async () => {
    const deadline=Date.now()+30000;
    while(Date.now()<deadline) {
      const s=await read();
      if(s.mode!=='combat') return;
      if(s.initiative_ties?.length) {
        await page.getByRole('button',{name:'Confirm turn order',exact:true}).click();
        await page.waitForTimeout(150);
        continue;
      }
      if(s.pending_decision) {
        const option = s.pending_decision.label === 'Shield'
          ? s.pending_decision.options.find(o=>o.label==='Use level-1 slot') || s.pending_decision.options.find(o=>o.label==='Use level-2 slot')
          : s.pending_decision.options.find(o=>o.id==='skip');
        if(!option) throw Error('Operator decision required: '+s.pending_decision.label);
        await page.getByRole('button',{name:option.label,exact:true}).click();
        await page.waitForTimeout(150);
        continue;
      }
      const c=await page.locator('canvas').evaluate(el=>({...el.dataset}));
      if(!s.deployment_pending && !s.initiative_ties?.length && !s.playback &&
         s.units.some(u=>u.id===s.active_unit_id&&u.controller==='player') &&
         c.playback==='idle' && Number(c.stateRevision)>=s.state_revision) return;
      await page.waitForTimeout(100);
    }
    throw Error('Combat did not settle to a player turn within 30 seconds');
  };
  const evidence = page.bm08CombatEvidence ??= [];
  const act = async (kind, operation) => {
    const response = page.waitForResponse(r => r.url().endsWith('/combat') && r.request().method() === 'POST' && !['settle_move', 'settle_combat'].includes(JSON.parse(r.request().postData() || '{}').action?.type), {timeout:5000}).catch(() => null);
    await operation();
    const result = await response;
    if (!result) { if ((await read()).mode !== 'combat') return; throw Error('No UI response for ' + kind); }
    if (result.status() !== 200) throw Error(await result.text());
    evidence.push({expected:kind, action: JSON.parse(result.request().postData()), state: await result.json()});
    await idle();
  };
  const open = async action => {
    if (action.group === 'attack') return;
    const category = action.group !== 'spell' ? 'Actions' : action.category === 'spell' ? 'Spells' : 'Abilities';
    const tab = page.getByRole('button', {name: new RegExp('^' + category + ' \\d+$')});
    if (await tab.getAttribute('aria-expanded') !== 'true') await tab.click();
    if (category === 'Spells') await page.getByRole('combobox', {name:'Spell level filter',exact:true}).selectOption('all');
  };
  const close = async () => { const button = page.getByRole('button',{name:'Close panel',exact:true}); if(await button.count()) await button.click(); };
  const tile = async (s,p) => {
    // Opening/closing a panel changes the canvas height and camera zoom.
    // Allow its ResizeObserver and the next R3F frames to publish that layout.
    await page.waitForTimeout(250);
    const canvas = page.locator('canvas'), box = await canvas.boundingBox();
    const yaw = Number(await canvas.getAttribute('data-yaw')) * Math.PI/2 + Math.PI/4;
    const zoom = Number(await canvas.getAttribute('data-zoom'));
    const x=(p.x-(s.width-1)/2)*1.5,z=(p.y-(s.height-1)/2)*1.5;
    await page.mouse.click(box.x+box.width/2+zoom*(Math.cos(yaw)*x-Math.sin(yaw)*z),
      box.y+box.height/2+zoom*18/Math.hypot(22,18)*(Math.sin(yaw)*x+Math.cos(yaw)*z));
  };
  let setup = await read();
  if (setup.deployment_pending) {
    await page.getByRole('button', {name:'Confirm formation',exact:true}).click();
    await page.waitForFunction(async backend => !(await (await fetch(backend + '/campaigns/active', {
      headers:{'X-Game-Session':sessionStorage.getItem('tactical-session-v1')}
    })).json()).combat?.deployment_pending, backend);
  }
  for (let i=0; i<4; i++) {
    setup=await read();
    if (!setup.initiative_ties?.length) break;
    const response=page.waitForResponse(r=>r.url().endsWith('/combat') && r.request().method()==='POST' && JSON.parse(r.request().postData()||'{}').action?.type==='initiative_order');
    await page.getByRole('button',{name:'Confirm turn order',exact:true}).click();
    if (!(await response).ok()) throw new Error('Initiative order rejected');
  }
  await idle();
  let s = await read();
  if(s.mode !== 'combat') return {mode:s.mode,location:s.world?.location_id};
  // A queued enemy settlement can advance between the idle poll and readback.
  // Never try to select an enemy portrait or act for the next player implicitly.
  if (!s.units.some(u=>u.id===s.active_unit_id && u.controller==='player') || s.playback)
    return {mode:s.mode,waitingForEnemy:true,active:s.active_unit_id};
  const heroId = s.active_unit_id;
  if(s.selected_unit_id !== heroId) {
    const hero = s.units.find(u=>u.id === heroId);
    await act('select',()=>page.getByRole('button',{name:hero.name+' portrait',exact:true}).click());
    s=await read();
  }
  if(s.armed_action_id) await act('arm',()=>page.getByRole('button',{name:'Cancel',exact:true}).click());
  s=await read();
  let hero=s.units.find(u=>u.id===heroId);
  for(const id of ['stand','retrieve_weapon']) {
    const recovery=s.combat_actions.find(a=>a.id===id&&a.enabled);
    if(recovery) {
      await open(recovery);
      await act('cast',()=>page.getByRole('button',{name:recovery.label,exact:true}).click());
      s=await read();
    }
  }
  const light=s.world?.actions.find(a=>a.id.startsWith('light:ignite:')&&a.enabled);
  if(light) {
    const panel=page.locator('details').filter({has:page.locator('summary',{hasText:'Light and supplies'})});
    if(await panel.getAttribute('open')===null) await panel.locator('summary').click();
    await act('light',()=>page.getByRole('button',{name:light.label,exact:true}).click());
    s=await read();
  }
  const innate=s.combat_actions.find(a=>a.id==='innate_sorcery'&&a.enabled);
  if(innate && !hero.conditions.includes('innate_sorcery')) {
    await open(innate);
    await act('cast',()=>page.getByRole('button',{name:innate.label,exact:true}).click());
    s=await read();
  }
  const wind=s.combat_actions.find(a=>a.id==='second_wind'&&a.enabled);
  if(wind && hero.hp<hero.hp_max) {
    await open(wind);
    await act('cast',()=>page.getByRole('button',{name:wind.label,exact:true}).click());
    s=await read();
  }
  const injured=s.units.filter(u=>u.controller==='player' && u.hp<=u.hp_max/2).sort((a,b)=>a.hp-b.hp)[0];
  const heal=['healing_word','divine_spark_heal','cure_wounds'].map(id=>s.combat_actions.find(a=>a.id===id&&a.enabled)).find(Boolean);
  if(injured && heal) {
    await open(heal);
    await act('arm',()=>page.getByRole('button',{name:heal.label,exact:true}).click());
    await close();
    s=await read();
    if(s.attackable_unit_ids.some(t=>t.unit_id===injured.id))
      await act('cast',()=>tile(s,injured.position));
    else await act('arm',()=>page.getByRole('button',{name:'Cancel',exact:true}).click());
    s=await read();
  }
  const preferences=['magic_missile','guiding_bolt','fire_bolt','sacred_flame'];
  let action=preferences.map(id=>s.combat_actions.find(a=>a.id===id&&a.enabled)).find(Boolean)
    || s.combat_actions.find(a=>a.group==='attack'&&a.enabled);
  const hostiles=s=>s.attackable_unit_ids.map(a=>s.units.find(u=>u.id===a.unit_id)).filter(u=>u&&u.controller==='ai'&&u.hp>0&&!u.bystander);
  if(action) {
    await open(action);
    await act('arm',()=>page.getByRole('button',{name:action.label,exact:true}).click());
    await close();
    s=await read();
    if(!hostiles(s).length) {
      await act('arm',()=>page.getByRole('button',{name:'Cancel',exact:true}).click());
      s=await read(); hero=s.units.find(u=>u.id===heroId);
      const enemies=s.units.filter(u=>u.controller==='ai'&&u.hp>0&&!u.bystander);
      const distance=(a,b)=>Math.max(Math.abs(a.x-b.x),Math.abs(a.y-b.y));
      const destination=[...s.reachable_tiles].sort((a,b)=>Math.min(...enemies.map(e=>distance(a,e.position)))-Math.min(...enemies.map(e=>distance(b,e.position)))||distance(a,hero.position)-distance(b,hero.position))[0];
      if(destination) await act('move',()=>tile(s,destination));
      s=await read();
      action=s.combat_actions.find(a=>a.id===action.id&&a.enabled);
      if(action) { await open(action); await act('arm',()=>page.getByRole('button',{name:action.label,exact:true}).click()); await close(); }
      s=await read();
    }
    const target=hostiles(s).sort((a,b)=>Number(a.conditions.includes('incapacitated'))-Number(b.conditions.includes('incapacitated'))||a.hp-b.hp)[0];
    if(target&&action) await act(action.group==='attack'?'attack':'cast',()=>tile(s,target.position));
  }
  s=await read();
  if(s.mode==='combat') {
    if(s.armed_action_id) await act('arm',()=>page.getByRole('button',{name:'Cancel',exact:true}).click());
    const surge=s.combat_actions.find(a=>a.id==='action_surge'&&a.enabled);
    if(surge && !s.units.find(u=>u.id===heroId)?.action_available) {
      await open(surge);
      await act('cast',()=>page.getByRole('button',{name:surge.label,exact:true}).click());
      return {mode:'combat',active:heroId,log:['Action Surge; continue this same turn.']};
    }
    await act('end_turn',()=>page.getByRole('button',{name:'End Turn',exact:true}).click());
  }
  s=await read();
  return {mode:s.mode,location:s.world?.location_id,active:s.active_unit_id,units:s.units.map(u=>({id:u.id,name:u.name,hp:u.hp})),log:s.combat_log?.slice(-5).map(row=>row.text),recordedActions:evidence.length};
}
