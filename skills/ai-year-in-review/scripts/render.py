"""Render a self-contained year review from counts and optional sourced story copy."""

import json
import re
from base64 import b64encode
from datetime import date, timedelta
from hashlib import sha256
from html import escape
from pathlib import Path
from typing import Any

from ai_type import CATALOG, classify
from desktop_app import desktop_platform
from faros_format import CLOUD_SOURCES, SOURCE_LABELS
from inventory import Inventory
from share import campaign_url, destination_url, promotion_title, share_page_url, share_totals

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
ROLES = {
    'cover': 'Private opening',
    'numbers': 'The year in numbers',
    'ai-type': 'Your AI type',
    'catchphrase': 'Your catchphrase',
    'tools': 'Your signature move',
    'hill': 'Your smallest hill',
    'critic': 'Your unofficial promotion',
    'craft': 'Annoyingly good',
    'privacy': 'Something you might have missed',
    'moves': 'Your biggest moves',
    'partner': 'Partner in crime',
    'cast': 'Supporting cast',
    'channel': 'Your next channel',
    'change': 'Look how far you’ve come',
    'wrap': 'That’s a wrap',
}
ART_ROLES = {'tools', 'craft', 'privacy', 'partner'}
LEGACY_ART = {'workbench', 'props'}
IMAGE_TYPES = {'.png': 'png', '.jpg': 'jpeg', '.jpeg': 'jpeg', '.webp': 'webp'}
ARROW_FORWARD = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-7-7 7 7-7 7"/></svg>'
ARCHIVE = '<button type="button" data-go="archive">Browse by month</button>'
SHARE = """<button class="faros-button faros-button-primary" type="button" id="share-wrap" aria-haspopup="dialog">
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3m-5 5 5-5 5 5M5 12H3v9h18v-9h-2"/></svg>
  Share my wrap</button>"""

# Small, generic editorial marks. They decorate a role rather than claiming
# anything about the reader or standing in for an actual source artifact.
CHAPTER_MARKS = {
    'numbers': '<circle cx="48" cy="42" r="24"/><path d="m34 62-5 25 19-11 19 11-5-25M48 26l4 10 11 1-8 7 2 11-9-6-9 6 2-11-8-7 11-1z"/>',
    'tools': '<path d="M48 12v72M12 48h72M23 23l50 50M73 23 23 73"/><circle cx="48" cy="48" r="15"/>',
    'hill': '<path d="M28 78V20m0 4c14-13 24 13 40 0v28c-16 13-26-13-40 0M18 79h53"/><circle cx="28" cy="17" r="5"/>',
    'privacy': '<path d="M48 77C21 59 17 46 21 35c5-14 20-13 27-1 7-12 22-13 27 1 4 11 0 24-27 42z"/>',
    'partner': '<circle cx="33" cy="35" r="13"/><circle cx="63" cy="35" r="13"/><path d="M11 78c1-14 9-23 22-23s21 9 22 23M41 78c1-14 9-23 22-23s21 9 22 23"/>',
    'change': '<path d="M18 65h49V29M51 43l16-16 16 16"/><circle cx="22" cy="65" r="8"/>',
}


def chapter_mark(key):
    drawing = CHAPTER_MARKS.get(key)
    if not drawing:
        return ''
    return f'<div class="chapter-mark" aria-hidden="true"><svg viewBox="0 0 96 96" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">{drawing}</svg></div>'


def paragraph(value, css='lede'):
    return f'<p class="{css}">{escape(value)}</p>'


def display_date(value):
    parsed = date.fromisoformat(value)
    return f'{parsed:%B} {parsed.day}, {parsed.year}'


def observed_range(counts):
    dates = sorted(day for day, value in counts['day_counts'].items() if value > 0)
    return (dates[0], dates[-1]) if dates else (None, None)


def recorded_period(counts):
    earliest, latest = observed_range(counts)
    if earliest is None:
        return 'No prompts found in the selected period'
    begin, end = date.fromisoformat(earliest), date.fromisoformat(latest)
    span = f'{begin:%b} {begin.day}'
    if begin != end:
        span += f' – {end:%b} {end.day}'
    return f'Activity on record · {span}, {end.year}'


def year_signal(counts, first, last):
    by_month: dict[int, int] = {}
    for day, value in counts['day_counts'].items():
        month = int(day[5:7])
        by_month[month] = by_month.get(month, 0) + value
    peak = max(by_month.values(), default=0) or 1
    bars = []
    values = []
    for month in range(1, 13):
        label = date(first.year, month, 1).strftime('%b')
        amount = by_month.get(month, 0)
        detail = f'{label}: {amount:,} prompts' if month <= last.month else f'{label}: outside the selected period'
        values.append(detail)
        bars.append(
            f'<div class="signal-month" title="{detail}"><i style="--share:{amount / peak:.6f};--bar-order:{month - 1}"></i><span>{label[0]}</span></div>'
        )
    return f"""<figure class="year-signal" aria-label="Recorded prompts by month. {escape('. '.join(values))}.">
      <figcaption><span>Prompts by month</span><span>{first.year}</span></figcaption>
      <div class="signal-bars" aria-hidden="true">{''.join(bars)}</div>
    </figure>"""


def calendar(counts, first, last):
    start = first - timedelta(days=first.weekday())
    weeks = (last - start).days // 7 + 1
    cells = []
    streak = counts.get('streak')
    earliest, latest = observed_range(counts)
    for index in range(weeks * 7):
        day = start + timedelta(days=index)
        iso = day.isoformat()
        count = counts['day_counts'].get(iso, 0)
        level = 0 if not count else 1 if count < 5 else 2 if count < 20 else 3
        classes = [f'level-{level}']
        if not first <= day <= last:
            classes.append('gap')
        elif not earliest or not earliest <= iso <= latest:
            classes.append('unobserved')
        if streak and streak[0] <= iso <= streak[1]:
            classes.append('streak')
        value = f'{count} retained prompts' if count else 'No prompt on record'
        cells.append(f'<i class="{" ".join(classes)}" title="{day:%B} {day.day} · {value}"></i>')
    ticks = ''
    for month in range(1, last.month + 1):
        day = date(first.year, month, 1)
        if day < first:
            continue
        ticks += f'<span style="grid-column:{(day - start).days // 7 + 1}">{day:%b}</span>'
    labels = [('sessions', 'Sessions'), ('prompts', 'Retained prompts'), ('days', 'Active days')]
    metrics = ''.join(f'<div><dd>{counts[key]:,}</dd><dt>{label}</dt></div>' for key, label in labels)
    legend = ''.join(f'<i class="level-{index}"></i>' for index in range(4))
    key = '<span class="streak-key"><i class="streak"></i>Daily streak</span>' if streak else ''
    if not earliest or earliest > first.isoformat() or latest < last.isoformat():
        key += '<span class="streak-key"><i class="unobserved"></i>No history on record</span>'
    return f"""<div class="session-panel" style="--weeks:{weeks}">
      <dl class="session-metrics">{metrics}</dl><figure class="activity">
       <figcaption>Prompts by day</figcaption><div class="activity-ticks" aria-hidden="true">{ticks}</div>
       <div class="activity-grid" aria-hidden="true">{''.join(cells)}</div>
       <div class="activity-legend" aria-hidden="true"><span>Fewer</span>{legend}<span>More</span>{key}</div>
      </figure></div>"""


def cards(slide):
    key = slide['id']
    panels, buttons = [], []
    for i, card in enumerate(slide['cards']):
        control = escape(card.get('selector', card['tag']))
        hidden = ' hidden' if i else ''
        active = 'true' if i == 0 else 'false'
        panels.append(f'''<article class="story-card" id="{key}-card-{i}" data-card{hidden}>
          {paragraph(card['tag'], 'micro')}<h3>{escape(card['title'])}</h3>{paragraph(card['body'])}</article>''')
        buttons.append(f'''<button type="button" data-card-pick="{i}" aria-pressed="{active}"
          aria-controls="{key}-card-{i}">{control}</button>''')
    count = len(panels)
    return f'''<div class="story-carousel" aria-label="{ROLES[key]}">
      <div class="cards-window">{''.join(panels)}</div>
      <div class="card-footer" style="--card-count:{count}"{' hidden' if count == 1 else ''}>
        <div class="card-select" role="group" aria-label="Choose a card">{''.join(buttons)}</div>
        <span class="card-position" aria-live="polite">1 / {count}</span>
      </div></div>'''


def artwork(spec, directory):
    if not isinstance(spec, dict):
        raise ValueError('Artwork needs a relative file, alt text, and kind')
    filename = text(spec.get('file'), 'Artwork filename', 180)
    alt = text(spec.get('alt'), 'Artwork description', 150)
    kind = spec.get('kind')
    if kind not in ('artifact', 'illustration'):
        raise ValueError('Artwork kind must be artifact or illustration')
    relative = Path(filename)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('Artwork must be inside the editorial JSON directory')
    root = directory.resolve()
    path = (root / relative).resolve()
    mime = IMAGE_TYPES.get(path.suffix.lower())
    if not path.is_relative_to(root) or not path.is_file() or not mime:
        raise ValueError('Artwork must be a local PNG, JPEG or WebP in the editorial JSON directory')
    with path.open('rb') as handle:
        payload = handle.read(2_000_001)
    signatures = {
        'png': payload.startswith(b'\x89PNG\r\n\x1a\n'),
        'jpeg': payload.startswith(b'\xff\xd8\xff'),
        'webp': payload.startswith(b'RIFF') and payload[8:12] == b'WEBP',
    }
    if len(payload) > 2_000_000 or not signatures[mime]:
        raise ValueError('Artwork must match its image format and be at most 2 MB')
    description = f'Illustration. {alt}' if kind == 'illustration' else alt
    data = b64encode(payload).decode('ascii')
    figure = f'''<figure class="folio-art" data-art-kind="{kind}">
      <img src="data:image/{mime};base64,{data}" alt="{escape(description)}" width="1200" height="900"></figure>'''
    return figure, sha256(payload).digest()


def headline(key, value, level=2):
    left, split, right = value.partition('|')
    heading = escape(left.strip())
    if split:
        heading += '<br><em>' + escape(right.strip()) + '</em>'
    return f'<h{level} id="{key}-title" tabindex="-1">{heading}</h{level}>'


def narrative_slide(slide, number, inventory, name):
    key = slide['id']
    counts = inventory['counts']
    first, last = date.fromisoformat(inventory['start']), date.fromisoformat(inventory['end'])
    head = headline(key, slide['title'], 1 if key == 'cover' else 2)
    body = ''.join(paragraph(value) for value in slide.get('body', []))
    label = paragraph(ROLES[key], 'folio-kicker')
    if key == 'cover':
        addressed = 'Fictional example' if inventory.get('synthetic') else 'Private review'
        scope = recorded_period(counts)
        content = f"""<div class="stage cover-stage"><div class="cover-copy">
          {paragraph(f'Year in review / {first.year}', 'folio-kicker')}{head}{body}
          {paragraph(f'{addressed} · {scope}', 'cover-scope')}
          <button class="faros-button faros-button-primary" data-go="next" type="button">Open review {ARROW_FORWARD}</button>
          <p class="scroll-fallback">Scroll down to explore your review.</p>
          </div><div class="signal-wrap">{year_signal(counts, first, last)}<i class="signal-burst" aria-hidden="true"></i></div></div>"""
    elif key == 'numbers':
        content = f"""<div class="stage metrics-stage"><div class="metrics-heading">{label}{head}</div>
          <div class="stats-receipt">{paragraph(recorded_period(counts), 'coverage-date')}
          {calendar(counts, first, last)}{body}</div></div>"""
    elif key == 'ai-type':
        profile = slide['profile']
        letters = ''.join(f'<span data-letter="{letter}">{letter}</span>' for letter in profile.code)
        traits = ''.join(
            f'<div><dt><span class="type-code" aria-hidden="true"><span data-letter="{letter}">{letter}</span></span>'
            f'{escape(CATALOG["traits"][letter])}</dt><dd>{escape(fact)}</dd></div>'
            for letter, fact in zip(profile.code, profile.evidence, strict=True)
        )
        content = f"""<div class="stage type-stage">
          <div class="type-intro">{label}
            <div class="type-code" aria-label="{profile.code}">{letters}</div>
            {head}{body}
            <button id="meet-types" type="button" aria-haspopup="dialog">Meet all 16 types {ARROW_FORWARD}</button>
          </div>
          <div class="type-notes"><dl>{traits}</dl></div>
        </div>"""
    elif key == 'catchphrase':
        content = f"""<blockquote class="stage quote-folio">{label}
          <div class="quote-ink" aria-hidden="true">“</div>{head}
          <div class="quote-caption"><span>{escape(name)}</span><div>{body}</div></div></blockquote>"""
    elif slide.get('figure'):
        content = f'<div class="stage art-stage"><div>{label}{head}{body}</div>{slide["figure"]}</div>'
    elif key == 'hill':
        content = f'<div class="stage principle-stage">{label}<div class="principle">{head}{body}</div></div>'
    elif key == 'critic':
        award = (ASSETS / 'artwork' / 'year-review-award.webp').read_bytes()
        award_image = b64encode(award).decode('ascii')
        content = f"""<div class="stage citation-stage">
         <img class="citation-art" src="data:image/webp;base64,{award_image}" alt="" width="900" height="800">
         <div class="citation-copy">{label}{head}{body}</div></div>"""
    elif key in {'moves', 'cast'}:
        css = 'moves-stage' if key == 'moves' else 'awards-stage'
        content = f'<div class="stage folio-carousel {css}"><div>{label}{head}</div>{cards(slide)}</div>'
    elif key == 'channel':
        rows = ''.join(
            '<li><strong data-label="Topic">'
            + escape(topic)
            + '</strong><span data-label="Result">'
            + escape(done)
            + '</span><span data-label="Open question">'
            + escape(open_item)
            + '</span></li>'
            for topic, done, open_item in slide.get('threads', [])
        )
        content = f"""<div class="stage channel-stage">{label}<div class="channel-card">
           <p class="channel-fiction">Fictional channel</p>{head}{body}<ul class="channel-threads">{rows}</ul></div></div>"""
    elif key == 'change':
        timeline = ''.join(
            f'<li>{paragraph(moment["label"], "folio-kicker")}{paragraph(moment["body"])}</li>'
            for moment in slide['moments']
        )
        content = f'<div class="stage change-stage">{label}{head}<ol class="change-timeline">{timeline}</ol></div>'
    elif key == 'wrap':
        metrics = [
            ('Sessions', counts['sessions']),
            ('Retained prompts', counts['prompts']),
            ('Days with activity', counts['days']),
        ]
        if counts.get('streak'):
            metrics.append(('Longest daily streak', counts['streak'][2]))
        tiles = ''.join(f'<div><dt>{term}</dt><dd>{val:,}</dd></div>' for term, val in metrics)
        primary = SHARE
        if inventory.get('synthetic'):
            install = escape(destination_url('install'))
            primary = f'<a class="faros-button faros-button-primary" href="{install}#install">Make my own wrap {ARROW_FORWARD}</a>'
        content = f"""<div class="stage wrap-folio"><div>{label}{head}{body}
          <div class="wrap-actions">{primary}{ARCHIVE}</div></div>
          <div class="keepsakes"><dl>{tiles}</dl></div></div>"""
    else:
        content = f'<article class="stage private-note">{label}{head}{body}</article>'
    backdrop = f'<div class="cover-year" aria-hidden="true">{first.year}</div>' if key == 'cover' else ''
    hidden = ' hidden' if number > 1 else ''
    return f'''<section class="slide folio-page folio-{key}" id="{key}" data-title="{ROLES[key]}"
      data-act="{number}" aria-labelledby="{key}-title"{hidden}>{backdrop}{chapter_mark(key)}{content}</section>'''


def text(value, label, size):
    if not isinstance(value, str) or not value.strip() or len(value) > size:
        raise ValueError(f'{label} needs text of at most {size} characters')
    return value


def validate(stories, available, artwork_directory):
    items = stories.get('slides', {})
    if not isinstance(items, dict):
        raise ValueError('Editorial slides must be an object keyed by role')
    result = {}
    images = set()
    compact = stories.get('version') == 2
    for key, slide in items.items():
        if key not in ROLES or key in {'numbers', 'ai-type', 'cover', 'wrap'} or not isinstance(slide, dict):
            raise ValueError(f'Invalid editorial role: {key}')
        text(slide.get('title'), f'{key} title', 68 if compact else 105)
        body = slide.get('body', [])
        maximum = 1 if compact else 3
        if not isinstance(body, list) or len(body) > maximum:
            raise ValueError(f'{key} body must be an array of up to {maximum} paragraphs')
        for line in body:
            text(line, f'{key} paragraph', 145 if compact else 330)
        if compact and body and key in {'moves', 'cast', 'change'}:
            raise ValueError(f'{key} uses card or moment copy on the slide')
        refs = slide.get('sources')
        if (
            not isinstance(refs, list)
            or not refs
            or any(not isinstance(ref, str) or ref not in available for ref in refs)
        ):
            raise ValueError(f'{key} must cite indexed session IDs')
        spec = slide.get('art')
        figure = ''
        if spec is not None:
            if key not in ART_ROLES:
                raise ValueError(f'Artwork is not supported on {key}')
            if compact or not isinstance(spec, str) or spec not in LEGACY_ART:
                figure, fingerprint = artwork(spec, artwork_directory)
                if fingerprint in images:
                    raise ValueError('Use a different image on each illustrated slide')
                images.add(fingerprint)
        if key in {'moves', 'cast'}:
            entries = slide.get('cards')
            if not isinstance(entries, list) or not 1 <= len(entries) <= 3:
                raise ValueError(f'{key} needs one to three cards')
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError(f'{key} cards must be objects')
                limits = (
                    [('tag', 20), ('title', 56), ('body', 120)]
                    if compact
                    else [('tag', 26), ('title', 85), ('body', 320)]
                )
                for field, size in limits:
                    text(entry.get(field), f'{key} card {field}', size)
                if 'selector' in entry:
                    text(entry['selector'], 'Card selector', 18)
                if 'sources' in entry:
                    selected = entry['sources']
                    if not isinstance(selected, list) or not selected or any(ref not in refs for ref in selected):
                        raise ValueError('Card sources must be cited by the enclosing slide')
        elif key == 'change':
            entries = slide.get('moments')
            if not isinstance(entries, list) or not 2 <= len(entries) <= 3:
                raise ValueError('Change needs two or three dated moments')
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError('Dated moments must be objects')
                text(entry.get('label'), 'Date label', 30)
                text(entry.get('body'), 'Dated moment', 85 if compact else 200)
        elif key == 'channel':
            rows = slide.get('threads')
            if not isinstance(rows, list) or not 2 <= len(rows) <= 3:
                raise ValueError('Fictional channel needs two or three rows')
            for row in rows:
                if not isinstance(row, list) or len(row) != 3:
                    raise ValueError('Channel rows need a topic, outcome and open question')
                for cell in row:
                    text(cell, 'Channel cell', 42 if compact else 90)
        elif not body:
            raise ValueError(f'{key} needs evidence-driven body copy')
        result[key] = {**slide, 'id': key, 'figure': figure}
    return result


def render(
    inventory: Inventory,
    name: str,
    editorial: dict[str, Any] | None = None,
    links: bool = False,
    artwork_directory: Path | None = None,
) -> str:
    editorial = editorial or {}
    counts = inventory['counts']
    first, last = date.fromisoformat(inventory['start']), date.fromisoformat(inventory['end'])
    index = {entry['id']: entry for entry in inventory['index']}
    stories = validate(editorial, index, artwork_directory or Path.cwd())
    providers = SOURCE_LABELS | {'synthetic': 'Fictional'}

    def receipt(ref):
        entry = index[ref]
        copies = entry.get('copies')
        sources = (
            (copy.get('source', entry['provider']) for copy in copies)
            if copies
            else (entry.get('source', entry['provider']),)
        )
        kinds = dict.fromkeys(providers[source] for source in sources)
        label = f'{" + ".join(kinds)} · {entry["first_day"]} · {ref}'
        source = {'label': label}
        desktop_id = entry.get('desktopSessionId', '')
        if (
            not inventory.get('synthetic')
            and isinstance(desktop_id, str)
            and re.fullmatch('[0-9a-f]{32}', desktop_id)
            and desktop_id[:12] == ref
        ):
            source['desktop'] = f'faros://session?id={desktop_id}&view=trail&source=year_in_review'
        if links and entry.get('file'):
            path = Path(entry['file']).expanduser()
            if path.is_absolute():
                source['url'] = path.as_uri()
        return source

    streak = counts.get('streak')
    count_copy = (
        f'Longest stretch · {streak[2]:,} {"day" if streak[2] == 1 else "days"} in a row.'
        if streak
        else 'Available transcripts drive these totals.'
    )
    catchphrase = stories.get('catchphrase')
    wrap_body = [f'“{catchphrase["title"].replace("|", " ")}”'] if catchphrase else []
    stories.update(
        {
            'cover': {
                'id': 'cover',
                'title': 'Your year in AI.' if name == 'Your' else f'{name}’s year in AI.',
                'body': [
                    'A private review of your readable AI transcripts.'
                    if not inventory.get('synthetic')
                    else 'Meet Riley. Every session, detail and result in this example is fictional.'
                ],
            },
            'numbers': {'id': 'numbers', 'title': 'Your year by the numbers.', 'body': [count_copy]},
            'wrap': {'id': 'wrap', 'title': f'That’s your {first.year}.', 'body': wrap_body},
        }
    )
    profile = classify(inventory)
    if profile:
        stories['ai-type'] = {
            'id': 'ai-type',
            'title': profile.name,
            'body': [profile.description],
            'profile': profile,
        }
    ordered = [stories[key] for key in ROLES if key in stories]
    notes = [
        'This example uses fictional session metadata and story copy.'
        if inventory.get('synthetic')
        else recorded_period(counts) + '. Deleted and unavailable history cannot be counted.',
        f'Selected window: {display_date(inventory["start"])} through {display_date(inventory["end"])} ({inventory["timezone"]}).',
        f'{counts["sessions"]:,} {"session" if counts["sessions"] == 1 else "sessions"}, {counts["prompts"]:,} retained {"prompt" if counts["prompts"] == 1 else "prompts"}, {counts["days"]:,} active {"day" if counts["days"] == 1 else "days"}. Sessions are grouped by first retained prompt.',
    ]
    notes.extend(
        f'{provider} · {report.get("sessions", counts["providers"].get(provider, 0)):,} readable {"session" if report.get("sessions", counts["providers"].get(provider, 0)) == 1 else "sessions"}'
        + (
            f' · {report["unreadable_files"]:,} unreadable {"file" if report["unreadable_files"] == 1 else "files"}'
            if report.get('unreadable_files')
            else ''
        )
        + (' · local location absent' if not report.get('found') else '')
        for provider, report in inventory['coverage'].items()
    )
    for account in inventory.get('profiles', []):
        label = account['label']
        count = account['sessions']
        location = f' · {account["path"]}' if links else ''
        breakdown = ', '.join(f'{source}: {number:,}' for source, number in account['providers'].items())
        notes.append(f'{label}{location} · {count:,} readable sessions ({breakdown}).')
    if len(inventory.get('profiles', [])) > 1:
        notes.append('Profile counts can overlap; total sessions are deduplicated by provider and ID.')
    if inventory.get('profiles') and not links:
        notes.append('Profile paths are in the private inventory and scan output; they are omitted here.')
    for provider, report in inventory['coverage'].items():
        if report.get('undated_user_records'):
            count = report['undated_user_records']
            notes.append(
                f'{provider} · {count:,} user {"record lacks" if count == 1 else "records lack"} usable timestamps and were excluded; duplicates may be counted.'
            )
        if report.get('partially_unreadable_files'):
            notes.append(
                f'{provider} · {report["partially_unreadable_files"]:,} partially unreadable files; some records were skipped.'
            )
        notes.extend(f'{provider} · {warning}.' for warning in report.get('collector_warnings', []))
    if not inventory.get('synthetic'):
        missing = [
            label
            for label, provider in CLOUD_SOURCES.values()
            if SOURCE_LABELS[provider] in inventory['coverage'] and label not in inventory['coverage']
        ]
        if missing:
            notes.append(f'Cloud archives not supplied for {" or ".join(missing)}.')
        if any(label in inventory['coverage'] for label, _ in CLOUD_SOURCES.values()):
            notes.append(
                'Cloud coverage reflects the imported files and may be incomplete. Exports can omit sessions or messages; each session ID counts once per provider, even if several sources have a copy.'
            )
    archive = []
    featured = editorial.get('months', {})
    if not isinstance(featured, dict):
        raise ValueError('Editorial months must be an object keyed by YYYY-MM')
    allowed_months = {date(first.year, month, 1).strftime('%Y-%m') for month in range(1, last.month + 1)}
    if set(featured) - allowed_months:
        raise ValueError(
            f'Editorial months outside the review window or invalid: {sorted(set(featured) - allowed_months)}'
        )
    for month in range(1, last.month + 1):
        point = date(first.year, month, 1)
        key = point.strftime('%Y-%m')
        card = featured.get(key, {})
        if not isinstance(card, dict):
            raise ValueError(f'Month {key} must be an object')
        sources = card.get('sources', [])
        if card:
            if (
                not isinstance(sources, list)
                or not sources
                or any(not isinstance(ref, str) or ref not in index for ref in sources)
            ):
                raise ValueError(f'Month {key} must cite indexed session IDs')
            if any(not index[ref]['first_day'][:7] <= key <= index[ref]['last_day'][:7] for ref in sources):
                raise ValueError(f'Month {key} must cite sessions whose date ranges overlap that month')
            text(card.get('title'), f'Month {key} title', 68 if editorial.get('version') == 2 else 105)
            text(card.get('body'), f'Month {key} summary', 145 if editorial.get('version') == 2 else 330)
        count = counts['months'].get(key, 0)
        archive.append(
            {
                'name': point.strftime('%B'),
                'count': count,
                'title': card.get('title', 'Activity on record' if count else 'No sessions started'),
                'summary': card.get('body', ''),
                'sources': [receipt(ref) for ref in sources],
            }
        )
    data: dict[str, Any] = {
        'notes': notes,
        'months': archive,
        'sources': {item['id']: [receipt(ref) for ref in item.get('sources', [])] for item in ordered},
    }
    fonts = (ASSETS / 'fonts.css').read_text(encoding='utf-8')
    license_text = (ASSETS / 'font-licenses.txt').read_text(encoding='utf-8').replace('--', '—')
    # Load each role's design independently, after the shared yearbook frame.
    chapter_styles = (*ROLES.keys(), 'archive')
    css = '\n'.join(
        (ASSETS / file).read_text(encoding='utf-8')
        for file in (
            'faros-tokens.css',
            'faros-recipes.css',
            'review.css',
            'yearbook.css',
            *(f'chapters/{role}.css' for role in chapter_styles),
        )
    )
    logo = b64encode((ASSETS / 'faros-logo.svg').read_bytes()).decode('ascii')
    js = (ASSETS / 'review.js').read_text(encoding='utf-8')
    if profile:
        data['aiType'] = profile.code
    if profile or not inventory.get('synthetic'):
        css += '\n' + (ASSETS / 'ai-types.css').read_text(encoding='utf-8')
        catalog = json.dumps(CATALOG, ensure_ascii=False).replace('<', '\\u003c')
        js += '\n' + (ASSETS / 'ai-types.js').read_text(encoding='utf-8').replace('__AI_TYPES__', catalog)
    preview = ''
    if not inventory.get('synthetic'):
        year, stats, link = share_totals(inventory)
        title = promotion_title(editorial)
        data['shareUrl'] = share_page_url(link, year, stats, title, profile)
        card = (ASSETS / 'share-card.html').read_text(encoding='utf-8').replace('__HEADING__', 'h3')
        controls = (ASSETS / 'share-controls.html').read_text(encoding='utf-8')
        preview = f'<template id="share-preview">{card}{controls}</template>'
        data['desktopPlatform'] = desktop_platform()
        data['desktopDownload'] = campaign_url('desktop', 'private_yearbook', first.year)
        for asset in ('share-card', 'share-controls', 'desktop-trails'):
            css += '\n' + (ASSETS / f'{asset}.css').read_text(encoding='utf-8')
            js += '\n' + (ASSETS / f'{asset}.js').read_text(encoding='utf-8')
    # Only the carousel spreads have cards that were checked, so only theirs can carry citations of their own.
    card_sources = {
        slide['id']: [
            [receipt(ref) for ref in card['sources']] if 'sources' in card else None for card in slide['cards']
        ]
        for slide in ordered
        if slide['id'] in {'moves', 'cast'} and any('sources' in card for card in slide['cards'])
    }
    if card_sources:
        data['cardSources'] = card_sources
    parts = {
        'FONTS': fonts,
        'CSS': css,
        'LOGO': logo,
        'JS': js,
        'PREVIEW': preview,
        'SLIDES': '\n'.join(narrative_slide(slide, i, inventory, name) for i, slide in enumerate(ordered, 1)),
        'DATA': json.dumps(data, ensure_ascii=False).replace('<', '\\u003c'),
        'TITLE': f'{escape(name)} · AI year in review {first.year}',
    }
    shell = (ASSETS / 'review.html').read_text(encoding='utf-8')
    page = re.sub(r'__([A-Z]+)__', lambda match: parts[match[1]], shell)
    return page.replace('</body>', f'<!-- Embedded font licenses\n{license_text}\n-->\n</body>')
