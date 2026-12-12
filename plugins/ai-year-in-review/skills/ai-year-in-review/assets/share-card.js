function renderShareCard(root, fragment) {
  const byId = id => root.querySelector('#' + id);
  const fields = new URLSearchParams(fragment.slice(1));
  const year = fields.get('year') ?? '';
  const title = fields.get('title') ?? '';
  const code = fields.get('type') ?? '';
  const keys = ['sessions', 'prompts', 'days'];
  const counts = keys.map(key => fields.get(key) ?? '');
  const valid = fields.get('v') === '1'
    && /^[1-9]\d{0,3}$/.test(year)
    && counts.every(count => /^(0|[1-9]\d*)$/.test(count))
    && (!title || (title.trim() !== '' && Array.from(title).length <= 105 && !/\p{C}/u.test(title)));

  byId('year').textContent = valid ? year : '';
  byId('year').hidden = !valid;
  const profile = valid && Object.hasOwn(aiTypes.types, code) ? aiTypes.types[code] : null;
  const badge = byId('share-code');
  badge.hidden = !profile;
  badge.textContent = '';
  if (profile) badge.append(typeBadge(code));
  byId('share-title').textContent = profile?.name || (valid && title ? title : 'My year in AI');
  byId('share-traits').hidden = !profile;
  byId('share-traits').textContent = profile ? typeTraits(code) : '';
  byId('share-description').textContent = profile?.description ?? '';
  byId('share-description').hidden = !profile;
  byId('share-promotion').hidden = !profile || !title;
  byId('share-promotion').textContent = profile && title ? '“' + title + '”' : '';
  byId('empty').hidden = valid;
  byId('stats').hidden = !valid;
  const numbers = new Intl.NumberFormat('en-US');
  keys.forEach((key, index) => {
    byId(key).textContent = valid ? numbers.format(BigInt(counts[index])) : '';
  });
  if (!valid) return;
  const totals = ['session', 'prompt', 'active day'].map((unit, i) =>
    byId(keys[i]).textContent + ' ' + unit + (counts[i] === '1' ? '' : 's'));
  return { year, title, totals: totals.join(' · '), code: profile ? code : '', typeName: profile?.name };
}
