// Load with official Playwright MCP after setting page.reliabilityBackend.
// Gameplay mutations are UI clicks only. Call r3.world(id), r3.checkpoint(label),
// and r3.capture(label); use qa_reliability_combat.js for one Initiative turn.
async (page) => {
  const backend = page.reliabilityBackend;
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(backend || '') || backend.endsWith(':8000'))
    throw Error('Use disposable loopback QA services');
  const health = await page.request.get(backend + '/_qa/health');
  if (!health.ok() || !(await health.json()).token) throw Error('QA ownership endpoint missing');
  if (page.reliabilityResponseRecorder) page.off('response', page.reliabilityResponseRecorder);
  page.r3Responses ??= [];
  page.reliabilityResponseRecorder = async response => {
    if (!response.url().startsWith(backend+'/') || response.request().method()!=='POST') return;
    const entry={url:response.url(),status:response.status(),request:response.request().postData()};
    try { entry.body=await response.json(); }
    catch (error) { entry.readError=String(error); }
    page.r3Responses.push(entry);
  };
  page.on('response',page.reliabilityResponseRecorder);
  const read = async (path='/game/state') => page.evaluate(async ({backend,path}) => {
    const response=await fetch(backend+path,{headers:{'X-Game-Session':sessionStorage.getItem('tactical-session-v1')}});
    if(!response.ok) throw Error('Read failed: '+response.status);
    return response.json();
  },{backend,path});
  const evidence = page.reliabilityJourney ??= {steps:[],captures:[],comparisons:[]};
  const world = async id => {
    const state=await read(), action=state.world?.actions.find(a=>a.id===id);
    if(!action?.enabled) throw Error('Unavailable world action: '+id);
    const response=page.waitForResponse(r=>r.url().endsWith('/game/action') && r.request().method()==='POST' &&
      JSON.parse(r.request().postData()||'{}').action?.action_id===id);
    await page.getByRole('button',{name:action.label,exact:true}).click();
    const result=await response;
    if(!result.ok()) throw Error(await result.text());
    evidence.steps.push({id,label:action.label,state:await result.json()});
  };
  const capture = async label => {
    const snapshot={label,state:await read(),resources:await read('/_qa/resources')};
    evidence.captures.push(snapshot);
    return snapshot;
  };
  const checkpoint = async label => {
    const before=await capture(label+' before');
    if(before.state.mode!=='explore') throw Error('Checkpoint comparison requires exploration');
    const saved=page.waitForResponse(r=>r.url().endsWith('/saves') && r.request().method()==='POST');
    await page.getByRole('button',{name:'Save',exact:true}).click();
    const response=await saved;
    if(!response.ok()) throw Error(await response.text());
    const record=await response.json();
    await page.getByRole('button',{name:'Menu',exact:true}).click();
    await page.getByRole('button',{name:'Load game',exact:true}).click();
    const loading=page.waitForResponse(r=>r.url().endsWith('/saves/'+record.id+'/load') && r.request().method()==='POST');
    // The exact title comes from the save just created, never a guessed row.
    const escaped=record.title.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
    await page.getByRole('button',{name:new RegExp('^'+escaped+' ')})
      .filter({hasText:record.updated_at}).click();
    const loaded=await loading;
    if(!loaded.ok()) throw Error(await loaded.text());
    const after=await capture(label+' after');
    const stable=value=>JSON.stringify(value, function(key,item) {
      return item && typeof item==='object' && !Array.isArray(item)
        ? Object.fromEntries(Object.entries(item).sort(([a],[b])=>a.localeCompare(b))) : item;
    });
    const checks={resources:stable(before.resources)===stable(after.resources)};
    for(const field of ['inventory','flags','currency','party_xp','party_level','equipment','quests','party_conditions'])
      checks[field]=stable(before.state.world[field])===stable(after.state.world[field]);
    checks.party=stable(before.state.party)===stable(after.state.party);
    checks.advancement=stable(before.state.advancement)===stable(after.state.advancement);
    evidence.comparisons.push({label,save:record,checks});
    if(Object.values(checks).some(v=>!v)) throw Error('Checkpoint mismatch: '+JSON.stringify(checks));
    return checks;
  };
  const exportEvidence = async path => {
    const pending=page.waitForEvent('download');
    await page.evaluate(data=>{
      const anchor=document.createElement('a');
      const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
      anchor.href=url;
      anchor.download='reliability-journey.json';
      anchor.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
    },{journey:evidence,creator:page.r3Creator ?? [],combat:page.reliabilityEvidence ?? [],responses:page.r3Responses ?? []});
    await (await pending).saveAs(path);
  };
  page.r3={read,world,capture,checkpoint,exportEvidence};
  return {ready:true,recordedSteps:evidence.steps.length};
}
