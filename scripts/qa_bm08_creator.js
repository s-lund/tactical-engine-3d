// Official Playwright MCP. Ordinary creator controls only; no gameplay API writes.
// Set page.bm08Build to one draft read from docs/focused-party-builds.json.
async (page) => {
  const draft = page.bm08Build;
  if (!draft) throw Error('Set page.bm08Build from the reviewed quartet contract first.');
  const button = name => page.getByRole('button', { name, exact: true });
  const combo = name => page.getByRole('combobox', { name, exact: true });
  const title = value => value.replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase()).replace(/\bOf\b/g, 'of').replace(/\bAnd\b/g, 'and');
  const heading = () => page.getByRole('heading', { level: 1 }).innerText();
  const next = () => button('Next').click();
  if (await heading() === 'Party') await button('Create character').click();
  await page.getByRole('heading', { level: 1, name: /^Create character —/ }).waitFor();
  if ((await heading()).endsWith('— Name')) { await page.getByRole('textbox', { name: 'Name', exact: true }).fill(draft.name); await next(); }
  if ((await heading()).endsWith('— Species')) {
    await combo('Species').selectOption(draft.species_id);
    // Clear a conflicting second language by choosing the other desired language first.
    if (await combo('Standard language 2').inputValue() === draft.languages[1]) {
      await combo('Standard language 2').selectOption(draft.languages[2]);
    }
    await combo('Standard language 1').selectOption(draft.languages[1]);
    await combo('Standard language 2').selectOption(draft.languages[2]);
    await next();
  }
  if ((await heading()).endsWith('— Class')) {
    await combo('Class').selectOption(draft.class_id);
    if (draft.fighting_style) await combo('Fighting Style').selectOption(draft.fighting_style);
    if (draft.divine_order) await combo('Divine Order').selectOption(draft.divine_order);
    const mastery = page.getByRole('group', { name: /^Weapon Mastery/ });
    if (await mastery.count()) {
      for (const input of await mastery.getByRole('checkbox').all()) if (await input.isChecked()) await input.uncheck();
      for (const weapon of draft.mastery_weapons) await mastery.getByRole('checkbox', { name: weapon.replaceAll('_', ' '), exact: true }).check();
    }
    await next();
  }
  if ((await heading()).endsWith('— Background')) {
    await button(title(draft.background_id)).click();
    await combo('+2').selectOption(draft.background_asi.plus2);
    await combo('+1').selectOption(draft.background_asi.plus1);
    await next();
  }
  if ((await heading()).endsWith('— Scores')) {
    // Free points before spending; each change uses the visible point-buy buttons.
    for (const [ability, target] of Object.entries(draft.scores)) {
      let score = Number(await page.getByLabel(`${ability} base score`, { exact: true }).innerText());
      while (score-- > target) await button(`Decrease ${ability}`).click();
    }
    for (const [ability, target] of Object.entries(draft.scores)) {
      let score = Number(await page.getByLabel(`${ability} base score`, { exact: true }).innerText());
      while (score++ < target) await button(`Increase ${ability}`).click();
    }
    await next();
  }
  if ((await heading()).endsWith('— Skills')) {
    while (await page.locator('input[type=checkbox]:checked:not(:disabled)').count()) await page.locator('input[type=checkbox]:checked:not(:disabled)').first().uncheck();
    for (const skill of draft.class_skills) await page.getByRole('checkbox', { name: title(skill), exact: true }).first().check();
    if (draft.rogue_language) await page.getByRole('combobox', { name: /^Thieves’ Cant — additional language/ }).selectOption(draft.rogue_language);
    for (const skill of draft.expertise_skills ?? []) await page.getByRole('checkbox', { name: title(skill), exact: true }).last().check();
    await next();
  }
  if ((await heading()).endsWith('— Equipment')) {
    await combo('Class package').selectOption(draft.class_equipment);
    await combo('Background package').selectOption(draft.background_equipment);
    await next();
  }
  if ((await heading()).endsWith('— Spells')) {
    for (const [field, tab, label] of [['cantrips', 'Cantrips', 'Cantrips'], ['prepared', 'Prepared spells', 'Prepared spells']]) {
      if (!draft[field]) continue;
      await page.getByRole('button', { name: new RegExp(`^${tab} \\d+/`) }).click();
      for (const input of await page.getByRole('checkbox').all()) if (await input.isChecked()) await input.uncheck();
      for (const id of draft[field]) await page.getByRole('checkbox', { name: new RegExp(`^${label}: ${title(id)}$`, 'i') }).check();
    }
    await next();
  }
  if ((await heading()).endsWith('— Confirm')) {
    const response = page.waitForResponse(r => r.url().endsWith('/characters') && r.request().method() === 'POST');
    await button('Create').click();
    const result = await response;
    if (!result.ok()) throw Error(await result.text());
    const record = await result.json();
    (page.bm08Created ??= []).push(record);
    return { name: record.name, id: record.id, class_id: record.class_id, hp: record.hp };
  }
  throw Error('Unexpected creator step: ' + await heading());
}
