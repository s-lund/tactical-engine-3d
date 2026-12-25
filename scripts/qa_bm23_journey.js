// Install operator helpers with Playwright MCP browser_run_code_unsafe.
// Set page.bm08Backend first; install qa_bm23_combat.js separately as h.turn.
// All gameplay goes through visible controls. HTTP is read-only.
async (page) => {
  const backend = page.bm08Backend;
  if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(backend || '') || backend.endsWith(':8000'))
    throw Error('Use a disposable loopback QA backend.');
  const health = await page.request.get(backend + '/_qa/health');
  if (!health.ok() || !(await health.json()).token) throw Error('QA ownership endpoint missing.');
  async function state(page) {
    const id = await page.evaluate(() => sessionStorage.getItem('tactical-session-v1'));
    const response = await page.request.get(backend + '/campaigns/active', {headers: {'X-Game-Session': id || ''}});
    if (!response.ok()) throw Error(await response.text());
    return response.json();
  }
  async function settle(page) {
    await page.waitForTimeout(250);
    const deadline = Date.now() + 25000;
    while (Date.now() < deadline) {
      const s = await state(page);
      if (!s?.combat?.playback) { await page.waitForTimeout(250); return; }
      await page.waitForTimeout(100);
    }
    throw Error('Playback did not settle.');
  }
  async function click(page, name, {exact=true, within=null, nth=0}={}) {
    await (within ? page.locator(within) : page).getByRole('button', {name, exact}).nth(nth).click({timeout:10000});
    await settle(page);
  }
  async function select(page, label, value) {
    await page.getByLabel(label, {exact:true}).selectOption(value);
    await settle(page);
  }
  async function ui(page) {
    return page.evaluate(() => ({
      header:document.querySelector('.campaign-header')?.innerText,
      controls:[...document.querySelectorAll('[aria-label="Scene controls"] button')].map(b=>(b.disabled?'[x] ':'')+b.textContent),
      now:document.querySelector('[aria-label="Just now"]')?.innerText,
      dialogs:[...document.querySelectorAll('dialog[open]')].map(d=>d.innerText),
      buttons:[...document.querySelectorAll('button')].filter(b=>b.offsetParent).map(b=>(b.disabled?'[x] ':'')+(b.getAttribute('aria-label')||b.textContent)).slice(0,90),
      alerts:[...document.querySelectorAll('p[role="alert"]')].map(e=>e.textContent),
    }));
  }
  async function tile(page, x, y) {
    const s = (await state(page)).combat;
    if (!s) throw Error('No active arena.');
    const canvas = page.locator('canvas').first();
    await canvas.waitFor({state:'visible'});
    await page.waitForFunction(()=>document.querySelector('canvas')?.dataset.sceneReady==='true');
    // Panels resize the canvas; use its settled actual yaw and zoom.
    await page.waitForTimeout(350);
    const box = await canvas.boundingBox(), zoom = Number(await canvas.getAttribute('data-zoom'));
    const yaw = Number(await canvas.getAttribute('data-yaw')) * Math.PI/2 + Math.PI/4;
    const wx=(x-(s.width-1)/2)*1.5, wz=(y-(s.height-1)/2)*1.5;
    await page.mouse.click(box.x+box.width/2+zoom*(Math.cos(yaw)*wx-Math.sin(yaw)*wz),
      box.y+box.height/2+zoom*18/Math.hypot(22,18)*(Math.sin(yaw)*wx+Math.cos(yaw)*wz));
    await settle(page);
  }
  async function go(page, destination) {
    const exit = (await state(page)).view.exits.find(e=>e.destination===destination);
    if (!exit) throw Error('Destination is not offered: '+destination);
    await click(page, exit.label.text);
  }
  function summary(s) {
    if (!s) return null;
    return {id:s.id,revision:s.revision,location:s.view.location,mode:s.view.mode,
      rounds:s.view.elapsed_rounds,gp:s.view.currency_gp,
      party:s.party.map(p=>({name:p.record.name,level:p.record.class_level,xp:p.record.xp,
        hp:p.unit.hp,max:p.unit.hp_max,drain:p.unit.hp_max_reduction,slots:[p.unit.spell_slots_1,p.unit.spell_slots_2]})),
      combat:s.combat?{round:s.combat.round_number,active:s.combat.active_unit_id,
        log:s.combat.combat_log?.slice(-4).map(l=>l.text)}:null};
  }
  page.bm23 = {...page.bm23,state,settle,click,select,ui,tile,go,summary};
  return summary(await state(page));
}
