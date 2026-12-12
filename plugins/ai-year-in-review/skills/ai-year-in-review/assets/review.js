const data = JSON.parse(document.querySelector('#review-data').textContent);
const slides = Array.from(document.querySelectorAll('.slide'));
const archiveIndex = slides.findIndex(slide => slide.id === 'months');
const lastChapter = archiveIndex - 1;
const outlineLabel = document.querySelector('#chapters').textContent;
const dialog = document.querySelector('#details-dialog');
const dialogTitle = document.querySelector('#dialog-title');
const dialogContent = document.querySelector('#dialog-content');
const previous = document.querySelector('#previous');
const next = document.querySelector('#next');
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const format = new Intl.NumberFormat('en-US');

let active = -1;
let selectedMonth = 0;
let returnChapter = 0;

function element(tag, value, className) {
  const result = document.createElement(tag);
  if (value) result.textContent = value;
  if (className) result.className = className;
  return result;
}

function sourceEntry(source) {
  if (!source.url) return element('span', source.label);
  const link = element('a', source.label);
  link.href = source.url;
  return link;
}

function fitStage(slide) {
  if (!slide || slide.hidden) return;
  const stage = slide.querySelector('.stage');
  const { paddingTop, paddingBottom } = getComputedStyle(slide);
  const available = slide.clientHeight - parseFloat(paddingTop) - parseFloat(paddingBottom) - 12;
  const scale = Math.min(1, Math.max(0, available) / Math.max(1, stage.offsetHeight));
  stage.style.setProperty('--stage-fit', scale);
}

function showChapter(index, { push = true, focus = true } = {}) {
  const bounded = Math.max(0, Math.min(slides.length - 1, index));
  if (active !== bounded) {
    const direction = bounded < active ? 'backward' : 'forward';
    if (active >= 0) {
      slides[active].hidden = true;
      slides[active].classList.remove('enter');
    } else {
      // The initial HTML shows the cover; a deep link may start elsewhere.
      for (const slide of slides) slide.hidden = true;
    }

    if (bounded === archiveIndex && active >= 0) returnChapter = active;
    active = bounded;
    const slide = slides[active];
    slide.dataset.direction = direction;
    slide.hidden = false;
    if (document.body.classList.contains('folio')) document.body.dataset.opening = slide.id === 'cover';
    if (!reduceMotion.matches) slide.classList.add('enter');
    const inArchive = active === archiveIndex;
    document.querySelector('#fraction').textContent = inArchive ? 'Archive' : String(active + 1).padStart(2, '0') + ' / ' + (lastChapter + 1);
    document.querySelector('.track').hidden = inArchive;
    document.querySelector('#progress-fill').style.width = 100 * (active + 1) / (lastChapter + 1) + '%';
    previous.disabled = active === 0;
    previous.setAttribute('aria-label', inArchive ? 'Return to the review' : 'Previous slide');
    next.disabled = active >= lastChapter;
    fitStage(slide);
    if (focus) slide.querySelector('h1, h2').focus({ preventScroll: true });
  }

  const hash = '#' + slides[active].id;
  if (push && location.hash !== hash) {
    // Sandboxed srcdoc viewers can reject URL changes. The slide still works.
    try { history.pushState({}, '', hash); } catch (error) {
      if (error.name !== 'SecurityError') throw error;
    }
  }
}

function chapterFromUrl() {
  return slides.findIndex(slide => '#' + slide.id === location.hash);
}

function openChapters() {
  const acts = slides.slice(0, archiveIndex);
  dialogTitle.textContent = outlineLabel;
  const list = element('ol', '', 'dialog-list');
  for (const [index, slide] of acts.entries()) {
    const item = element('li');
    const button = element('button', slide.dataset.title);
    button.type = 'button';
    if (index === active) button.setAttribute('aria-current', 'true');
    button.addEventListener('click', () => {
      dialog.close();
      showChapter(index);
    });
    item.append(button);
    list.append(item);
  }
  const archiveButton = element('button', 'Monthly archive');
  archiveButton.type = 'button';
  archiveButton.className = 'faros-button faros-button-outline';
  archiveButton.addEventListener('click', () => {
    dialog.close();
    showChapter(archiveIndex);
  });
  dialogContent.replaceChildren(list, archiveButton);
  dialog.showModal();
}

function selectedCardIndex(slide) {
  const pick = slide.querySelector('[data-card-pick][aria-pressed="true"]');
  return pick ? Number(pick.dataset.cardPick) : -1;
}

function visibleSources(slide, cardIndex) {
  if (active === archiveIndex) return data.months[selectedMonth].sources;
  return data.cardSources?.[slide.id]?.[cardIndex] ?? data.sources[slide.id] ?? [];
}

function openSources() {
  dialogTitle.textContent = 'Sources and coverage';
  const slide = slides[active];
  const rows = visibleSources(slide, selectedCardIndex(slide));
  const nodes = data.notes.map(note => element('p', note));
  if (slide.id === 'ai-type') nodes.unshift(typeRules());
  if (rows.length) {
    const list = element('ul');
    for (const source of rows) {
      const item = element('li');
      item.append(sourceEntry(source));
      list.append(item);
    }
    nodes.unshift(list);
  }
  dialogContent.replaceChildren(...nodes);
  dialog.showModal();
}

const monthTabs = document.querySelector('#month-tabs');
const monthDetail = document.querySelector('#month-detail');
const monthButtons = data.months.map(({name}, index) => {
  const button = element('button', name.slice(0, 3));
  button.type = 'button';
  button.setAttribute('aria-label', name);
  button.setAttribute('aria-controls', 'month-detail');
  button.addEventListener('click', () => showMonth(index));
  monthTabs.append(button);
  return button;
});

function showMonth(index) {
  selectedMonth = index;
  const { name, count, title, summary } = data.months[index];
  monthButtons.forEach((button, i) => button.setAttribute('aria-pressed', i === index));
  monthDetail.replaceChildren(
    element('p', name + ' · ' + format.format(count) + (count === 1 ? ' session' : ' sessions'), 'micro'),
    element('h3', title),
    ...(summary ? [element('p', summary)] : [])
  );
  if (active === archiveIndex) fitStage(slides[active]);
}

function selectCard(slide, index) {
  slide.querySelectorAll('[data-card]').forEach((card, current) => {
    card.hidden = current !== index;
  });
  slide.querySelectorAll('[data-card-pick]').forEach((button, current) => {
    button.setAttribute('aria-pressed', current === index);
  });
  slide.querySelector('.card-position').textContent = (index + 1) + ' / ' + slide.querySelectorAll('[data-card]').length;
  fitStage(slide);
}

function walkReview(direction) {
  const slide = slides[active];
  const selected = slide.querySelector('[data-card-pick][aria-pressed="true"]');
  if (selected) {
    const index = Number(selected.dataset.cardPick) + direction;
    if (index >= 0 && index < slide.querySelectorAll('[data-card]').length) {
      selectCard(slide, index);
      return;
    }
  }

  const target = active === archiveIndex ? returnChapter : active + direction;
  if (target < 0 || target > lastChapter) return;

  const cards = slides[target].querySelectorAll('[data-card]');
  if (cards.length && active !== archiveIndex) {
    selectCard(slides[target], direction > 0 ? 0 : cards.length - 1);
  }
  showChapter(target);
}

function previousChapter() {
  walkReview(-1);
}

function nextChapter() {
  if (active < lastChapter) walkReview(1);
}

previous.addEventListener('click', previousChapter);
next.addEventListener('click', nextChapter);
document.querySelector('#index-button').addEventListener('click', openChapters);
document.querySelector('#chapters').addEventListener('click', openChapters);
document.querySelector('#sources-button').addEventListener('click', openSources);
if (data.aiType) {
  document.querySelector('#meet-types').addEventListener('click', () => {
    dialogTitle.textContent = 'The 16 AI types';
    dialogContent.replaceChildren(typeDirectory(data.aiType));
    dialog.showModal();
  });
}
document.querySelectorAll('[data-card-pick]').forEach(button => {
  button.addEventListener('click', () => {
    selectCard(button.closest('.slide'), Number(button.dataset.cardPick));
  });
});
document.querySelectorAll('[data-go]').forEach(button => {
  button.addEventListener('click', () => {
    if (button.dataset.go === 'archive') showChapter(archiveIndex);
    else nextChapter();
  });
});

function restoreChapter() {
  if (dialog.open) dialog.close();
  showChapter(chapterFromUrl(), { push: false });
}
addEventListener('popstate', restoreChapter);
addEventListener('hashchange', restoreChapter);
dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
monthTabs.addEventListener('keydown', event => {
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
  const current = monthButtons.indexOf(document.activeElement);
  if (current < 0) return;
  event.preventDefault();
  const index = event.key === 'Home' ? 0 : event.key === 'End' ? monthButtons.length - 1 :
    (current + (event.key === 'ArrowRight' ? 1 : -1) + monthButtons.length) % monthButtons.length;
  showMonth(index);
  monthButtons[index].focus();
});
let swipeStart = null;
document.querySelector('#story').addEventListener('touchstart', event => {
  swipeStart = null;
  if (dialog.open || event.touches.length !== 1 || event.target.closest('button,a,input,textarea,select')) return;
  swipeStart = {x:event.touches[0].clientX, y:event.touches[0].clientY};
}, {passive:true});
document.querySelector('#story').addEventListener('touchend', event => {
  if (!swipeStart || event.changedTouches.length !== 1) return;
  const dx = event.changedTouches[0].clientX - swipeStart.x;
  const dy = event.changedTouches[0].clientY - swipeStart.y;
  swipeStart = null;
  if (Math.abs(dx) >= 60 && Math.abs(dx) > Math.abs(dy) * 1.5) walkReview(dx < 0 ? 1 : -1);
}, {passive:true});
addEventListener('resize', () => fitStage(slides[active]));
document.fonts.ready.then(() => fitStage(slides[active]));
document.querySelectorAll('.folio-art img').forEach(image => {
  image.addEventListener('load', () => fitStage(image.closest('.slide')));
});
addEventListener('keydown', event => {
  if (dialog.open || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.target.closest?.('#month-tabs')) return;
  if (event.key === 'ArrowRight' || event.key === 'ArrowLeft' || event.key === 'Home' || event.key === 'End') {
    event.preventDefault();
    const navigate = { ArrowRight: nextChapter, ArrowLeft: previousChapter, Home: () => showChapter(0), End: () => showChapter(lastChapter) };
    navigate[event.key]();
  }
});

showMonth(0);
showChapter(chapterFromUrl(), { push: false, focus: false });
document.documentElement.classList.add('review-ready');
fitStage(slides[active]);
