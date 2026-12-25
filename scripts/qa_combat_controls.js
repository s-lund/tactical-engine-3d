// Official Playwright MCP: bounded normal-UI combat turns, read-only state inspection.
// Set page.controlsBackend to the disposable QA backend before running this file.
async (page) => {
  const backend = page.controlsBackend;
  if (!backend) throw new Error('Set page.controlsBackend to the isolated QA backend.');
  const read = () => page.evaluate(async backend => (await fetch(backend + '/game/state', {
    headers: { 'X-Game-Session': sessionStorage.getItem('tactical-session-v1') }
  })).json(), backend);
  const idle = async () => page.waitForFunction(async backend => {
    const s = await (await fetch(backend + '/game/state', {headers: {'X-Game-Session':sessionStorage.getItem('tactical-session-v1')}})).json();
    const c = document.querySelector('canvas');
    return s.mode !== 'combat' || (!s.deployment_pending && !(s.initiative_ties?.length) && !s.playback && s.active_side === 'player' && (!s.active_unit_id || s.units.some(u=>u.id===s.active_unit_id&&u.controller==='player')) && c?.dataset.playback === 'idle' && Number(c.dataset.stateRevision) >= s.state_revision);
  }, backend, {timeout:30000});
  const evidence = page.controlsEvidence ??= [];
  const act = async (kind, operation) => {
    const response = page.waitForResponse(r => r.url().endsWith('/game/action') && r.request().method() === 'POST' && !['settle_move', 'settle_combat'].includes(JSON.parse(r.request().postData() || '{}').action?.type), {timeout:5000}).catch(() => null);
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
    const canvas = page.locator('canvas'), box = await canvas.boundingBox();
    const yaw = Number(await canvas.getAttribute('data-yaw')) * Math.PI/2 + Math.PI/4;
    const zoom = Number(await canvas.getAttribute('data-zoom'));
    const x=(p.x-(s.width-1)/2)*1.5,z=(p.y-(s.height-1)/2)*1.5;
    await page.mouse.click(box.x+box.width/2+zoom*(Math.cos(yaw)*x-Math.sin(yaw)*z),
      box.y+box.height/2+zoom*18/Math.hypot(22,18)*(Math.sin(yaw)*x+Math.cos(yaw)*z));
  };
  await idle();
  let s = await read();
  if(s.mode !== 'combat') return {mode:s.mode,location:s.world?.location_id};
  const heroId = s.active_unit_id;
  if(s.selected_unit_id !== heroId) {
    const hero = s.units.find(u=>u.id === heroId);
    await act('select',()=>page.getByRole('button',{name:hero.name+' portrait',exact:true}).click());
    s=await read();
  }
  if(s.armed_action_id) await act('arm',()=>page.getByRole('button',{name:'Cancel',exact:true}).click());
  s=await read();
  let hero=s.units.find(u=>u.id===heroId);
  const wind=s.combat_actions.find(a=>a.id==='second_wind'&&a.enabled);
  if(wind && hero.hp<hero.hp_max) {
    await open(wind);
    await act('cast',()=>page.getByRole('button',{name:wind.label,exact:true}).click());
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
    const target=hostiles(s).sort((a,b)=>a.hp-b.hp)[0];
    if(target&&action) await act(action.group==='attack'?'attack':'cast',()=>tile(s,target.position));
  }
  s=await read();
  if(s.mode==='combat') {
    if(s.armed_action_id) await act('arm',()=>page.getByRole('button',{name:'Cancel',exact:true}).click());
    await act('end_turn',()=>page.getByRole('button',{name:'End Turn',exact:true}).click());
  }
  s=await read();
  return {mode:s.mode,location:s.world?.location_id,active:s.active_unit_id,units:s.units.map(u=>({id:u.id,name:u.name,hp:u.hp})),log:s.combat_log?.slice(-5).map(row=>row.text),recordedActions:evidence.length};
}
