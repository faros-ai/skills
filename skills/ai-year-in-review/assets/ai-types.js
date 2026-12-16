// Both pages embed this catalog. A link can select a code but cannot supply a name or a description.
const aiTypes = __AI_TYPES__;

function typeElement(tag, text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}

function typeBadge(code) {
  const badge = typeElement('span');
  badge.className = 'type-code';
  badge.setAttribute('aria-label', code);
  for (const letter of code) {
    const tile = typeElement('span', letter);
    tile.dataset.letter = letter;
    badge.append(tile);
  }
  return badge;
}

function typeRules() {
  const rules = typeElement('details');
  rules.className = 'type-rules';
  rules.append(typeElement('summary', 'How the letters work'));
  const list = typeElement('ol');
  for (const line of [
    'Parallel if you started two or more chats on at least half the days you opened new chats. Otherwise, Focused.',
    'Iterative if at least half your chats had four or more prompts. Otherwise, Direct.',
    'Returning if at least one in five chats spanned multiple days. Otherwise, Contained.',
    'Bursty if your busiest fifth of active days, rounded up, held at least half your prompts. Otherwise, Steady.',
  ]) list.append(typeElement('li', line));
  rules.append(list, typeElement('p', 'It takes 10 chats started across at least 5 days to get a code. Your type describes the history in this wrap and can change next year.'));
  return rules;
}

function typeTraits(code) {
  return Array.from(code, key => aiTypes.traits[key]).join(' · ');
}

function typeDirectory(current) {
  const guide = typeElement('div');
  guide.className = 'type-guide';
  guide.append(typeRules());
  for (const code of [current, ...Object.keys(aiTypes.types).filter(key => key !== current)]) {
    const entry = aiTypes.types[code];
    const details = typeElement('details');
    const summary = typeElement('summary');
    summary.append(typeBadge(code), typeElement('strong', entry.name));
    details.append(summary, typeElement('b', typeTraits(code)), typeElement('p', entry.description));
    details.open = code === current;
    guide.append(details);
  }
  return guide;
}
