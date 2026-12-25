// Official Playwright MCP helper for explicit R3 diagnostic UI checks.
// Existing ?check= demos set up fixtures; every subsequent mutation is a UI intent.
async page => {
  if (!page.r3 || !/^http:\/\/127\.0\.0\.1:\d+$/.test(page.reliabilityBackend || '') || page.reliabilityBackend.endsWith(':8000'))
    throw Error('Load the journey helper against the disposable R3 services first.');
  const read = page.r3.read;
  const idle = async () => {
    const end=Date.now()+30000;
    while(Date.now()<end) {
      const s=await read();
      const c=await page.locator('canvas').evaluate(el=>({...el.dataset}));
      if(!s.playback && c.playback==='idle' && Number(c.stateRevision)>=s.state_revision) return s;
      await page.waitForTimeout(100);
    }
    throw Error('Playback did not settle');
  };
  const close = async () => {
    const b=page.getByRole('button',{name:'Close panel',exact:true});
    if(await b.isVisible())await b.click();
  };
  const action = async id => {
    const s=await read(), a=s.combat_actions.find(a=>a.id===id);
    if(!a?.enabled)throw Error('Action unavailable: '+id+' '+a?.reason);
    if(a.group!=='attack') {
      const category=a.group!=='spell'?'Actions':a.category==='spell'?'Spells':'Abilities';
      const tab=page.getByRole('button',{name:new RegExp('^'+category+' \\d+$')});
      if(await tab.getAttribute('aria-expanded')!=='true')await tab.click();
      if(category==='Spells')await page.getByRole('combobox',{name:'Spell level filter'}).selectOption('all');
    }
    await page.getByRole('button',{name:a.label,exact:true}).click();
    return idle();
  };
  const tile = async (p, options={}, settle=true) => {
    await close();
    await page.waitForTimeout(250);
    const s=await read(), canvas=page.locator('canvas'), box=await canvas.boundingBox();
    const yaw=Number(await canvas.getAttribute('data-yaw'))*Math.PI/2+Math.PI/4;
    const zoom=Number(await canvas.getAttribute('data-zoom'));
    const x=(p.x-(s.width-1)/2)*1.5,z=(p.y-(s.height-1)/2)*1.5;
    await page.mouse.click(box.x+box.width/2+zoom*(Math.cos(yaw)*x-Math.sin(yaw)*z),
      box.y+box.height/2+zoom*18/Math.hypot(22,18)*(Math.sin(yaw)*x+Math.cos(yaw)*z),options);
    return settle ? idle() : read();
  };
  const select = async id => {
    const s=await read(), u=s.units.find(u=>u.id===id);
    await page.getByRole('button',{name:u.name+' portrait',exact:true}).click();
    return idle();
  };
  page.r3f={idle,action,tile,select,close};
  return {ready:true,fixture:page.url()};
}
