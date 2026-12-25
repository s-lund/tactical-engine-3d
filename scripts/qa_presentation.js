async (page) => {
  // Run via official Playwright MCP against scripts/qa.py's disposable services.
  const root = 'C:/Users/big10/projects/tactical-engine';
  const front = 'http://127.0.0.1:3041', back = 'http://127.0.0.1:8041';
  const out = root+'/tmp/visual-checks';
  const report = [];
  async function ready() {
    const credits = page.getByRole('button',{name:'Continue',exact:true});
    if (await credits.isVisible()) await credits.click();
    await page.waitForSelector('canvas[data-scene-ready="true"][data-playback="idle"]');
    const errors = await page.locator('canvas').getAttribute('data-asset-errors');
    if (errors !== '[]') throw Error('Asset errors: '+errors);
  }
  async function fixture(name, pose) {
    await page.goto(front+'/?check=sandbox'+(pose ? '&pose='+pose : ''));
    await ready();
    const result = await page.evaluate(async ({back,name})=>{
      const headers={'X-Game-Session':sessionStorage.getItem('tactical-session-v1')};
      const state=await fetch(back+'/game/state',{headers});
      headers['If-Match']=state.headers.get('X-State-Revision');
      headers['X-Game-Incarnation']=state.headers.get('X-Game-Incarnation');
      headers['X-Request-Id']=crypto.randomUUID();
      const response=await fetch(back+'/_qa/cases/'+name,{method:'POST',headers});
      if(!response.ok)throw Error(await response.text());
      return response.json();
    },{back,name});
    await page.reload(); await ready();
    return result;
  }
  await page.setViewportSize({width:1440,height:1000});
  for (const pose of ['idle','attack','defend','hit','downed']) {
    const name=pose==='downed'?'presentation-downed':'presentation-gallery';
    const state=await fixture(name,pose);
    await page.mouse.move(1100,620);await page.mouse.wheel(0,-150);
    await page.waitForFunction(()=>Number(document.querySelector('canvas')?.dataset.zoom)>24);
    for(let yaw=0;yaw<4;yaw++) {
      const file=`p-gallery-${pose}-yaw${yaw}.png`;
      await page.screenshot({path:out+'/'+file});
      report.push({file,pose,units:state.units.map(u=>({id:u.id,kind:u.kind,hp:u.hp})),canvas:await page.locator('canvas').evaluate(c=>c.dataset)});
      await page.keyboard.press('e');
      await page.waitForFunction(expected=>Number(document.querySelector('canvas')?.dataset.yaw)===expected,(3-yaw+4)%4);
    }
  }
  return {screenshots:report.length,poses:5,yaws:4,report};
}
