// Only the exported card URL enters this flow. The yearbook may be a private file URL.
function shareOptions(url, { year, title, totals, code, typeName }) {
  const subject = 'My ' + year + ' in AI';
  const intro = code ? 'My AI type is ' + code + ' (' + typeName + '). What’s yours?' : '';
  const summary = subject + ' · ' + totals;
  const text = [intro, title, summary].filter(Boolean).join('\n\n');
  const post = text.length > 240 ? [intro, summary].filter(Boolean).join('\n\n') : text;
  const link = encodeURIComponent(url);
  const message = encodeURIComponent(text + '\n\n' + url);
  return {
    device: { title: subject, text, url },
    destinations: {
      x: 'https://x.com/intent/tweet?text=' + encodeURIComponent(post) + '&url=' + link,
      linkedin: 'https://www.linkedin.com/sharing/share-offsite/?url=' + link,
      whatsapp: 'https://wa.me/?text=' + message,
      email: 'mailto:?subject=' + encodeURIComponent(subject) + '&body=' + message,
    },
  };
}

// The private yearbook can preview a public URL without loading it or sending any data.
function shareFragment(url) {
  const parsed = new URL(url);
  if (parsed.hash) return parsed.hash;
  const [, route, year, code, sessions, prompts, days] = parsed.pathname.split('/');
  if (parsed.origin !== 'https://htmler.faros.ai' || route !== 'wrap') return '';
  const fields = new URLSearchParams({v: '1', year, sessions, prompts, days});
  if (code !== 'all') fields.set('type', code);
  if (parsed.searchParams.has('title')) fields.set('title', parsed.searchParams.get('title'));
  return '#' + fields;
}

function openShare() {
  const url = data.shareUrl;
  const preview = document.querySelector('#share-preview').content.cloneNode(true);
  const card = renderShareCard(preview, shareFragment(url));
  if (card) {
    const { destinations, device } = shareOptions(url, card);
    preview.querySelector('#open-card').href = url;
    for (const link of preview.querySelectorAll('[data-share]')) {
      link.href = destinations[link.dataset.share];
    }
    const fallback = preview.querySelector('.share-fallback');
    const address = fallback.querySelector('input');
    function selectLink() {
      fallback.hidden = false;
      address.value = url;
      address.focus();
      address.select();
    }
    const copy = preview.querySelector('#copy-link');
    const label = copy.querySelector('span');
    let reset;
    copy.addEventListener('click', async () => {
      clearTimeout(reset);
      label.textContent = 'Copy link';
      try {
        await navigator.clipboard.writeText(url);
        fallback.hidden = true;
        label.textContent = 'Link copied';
        reset = setTimeout(() => { label.textContent = 'Copy link'; }, 2500);
      } catch {
        selectLink();
      }
    });
    const more = preview.querySelector('#share-device');
    if (navigator.share && (!navigator.canShare || navigator.canShare(device))) {
      more.hidden = false;
      more.addEventListener('click', async () => {
        try {
          await navigator.share(device);
        } catch (error) {
          if (error.name !== 'AbortError') selectLink();
        }
      });
    }
  } else {
    preview.querySelector('.share-actions').hidden = true;
    preview.querySelector('.share-destinations').hidden = true;
  }
  dialogTitle.textContent = 'Share my wrap';
  dialogContent.replaceChildren(preview);
  dialog.showModal();
}

document.querySelector('#share-wrap').addEventListener('click', openShare);
