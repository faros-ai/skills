// Only the private yearbook has these controls. A browser on another platform
// cannot use the handler the renderer found on the original computer.
function desktopDevice() {
  if (/^Mac/.test(navigator.platform) && !navigator.maxTouchPoints) return 'mac';
  if (/^Win/.test(navigator.platform)) return 'windows';
  return null;
}

function desktopIcon(download) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS(svg.namespaceURI, 'path');
  path.setAttribute('d', download
    ? 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5'
    : 'M4 3h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2ZM12 17v4m-4 0h8');
  svg.append(path);
  return svg;
}

function desktopLink(label, href) {
  const link = element('a', label);
  link.href = href;
  link.rel = 'noopener noreferrer';
  if (href === data.desktopDownload) link.target = '_blank';
  return link;
}

function chooseSession(sources) {
  dialogTitle.textContent = 'Open a session in Faros Desktop';
  const list = element('ul', '', 'desktop-choices');
  for (const source of sources) {
    const item = element('li');
    const link = desktopLink(source.label, source.desktop);
    link.append(element('span', '↗'));
    item.append(link);
    list.append(item);
  }
  dialogContent.replaceChildren(list, desktopLink('Download Faros Desktop', data.desktopDownload));
  dialog.showModal();
}

function desktopActions(sources) {
  const actions = element('div', '', 'desktop-actions');
  const device = desktopDevice();
  const installed = device && device === data.desktopPlatform;
  const download = desktopLink('Download Faros Desktop', data.desktopDownload);
  let open;
  if (!sources) {
    open = desktopLink('View my sessions in Faros Desktop', 'faros://dashboard?source=year_in_review');
  } else if (sources.length === 1) {
    open = desktopLink('Open this session in Faros Desktop', sources[0].desktop);
  } else {
    open = element('button', 'View ' + sources.length + ' sessions in Faros Desktop');
    open.type = 'button';
    open.setAttribute('aria-haspopup', 'dialog');
    open.addEventListener('click', () => chooseSession(sources));
  }

  const primary = installed ? open : download;
  const alternate = installed ? download : open;
  primary.className = 'desktop-button faros-button faros-button-primary';
  primary.prepend(desktopIcon(!installed));
  actions.append(primary);
  // A saved yearbook can outlive an install or uninstall. Offer the other
  // destination on return without racing the browser's app confirmation.
  if (device && primary.tagName === 'A') {
    alternate.className = 'desktop-retry';
    primary.addEventListener('click', () => {
      actions.append(alternate);
      fitStage(slides[active]);
    }, { once: true });
  }
  return actions;
}

const wrapActions = document.querySelector('#wrap .wrap-actions');
wrapActions.querySelector('[data-go="archive"]').before(desktopActions());
fitStage(document.querySelector('#wrap'));

let activeDesktopActions;
let desktopKey;
function updateDesktopActions() {
  const slide = slides[active];
  const index = selectedCardIndex(slide);
  const key = [active, selectedMonth, index].join('/');
  if (key === desktopKey && activeDesktopActions?.isConnected) return;
  desktopKey = key;
  activeDesktopActions?.remove();
  const sources = visibleSources(slide, index).filter(source => source.desktop);
  if (!sources.length) {
    activeDesktopActions = null;
    fitStage(slide);
    return;
  }
  activeDesktopActions = desktopActions(sources);
  const placement = active === archiveIndex ? monthDetail :
    (slide.querySelector('.story-carousel') || slide.querySelector('h2')?.parentElement);
  placement?.append(activeDesktopActions);
  fitStage(slide);
}
new MutationObserver(updateDesktopActions).observe(document.querySelector('#story'), {
  subtree: true, attributes: true, attributeFilter: ['hidden', 'aria-pressed']
});
updateDesktopActions();
