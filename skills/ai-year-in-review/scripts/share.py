"""Export share cards, captions, and a link from the versioned inventory."""

import json
import shutil
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import mkdtemp
from urllib.parse import urlencode, urlsplit, urlunsplit

from ai_type import CATALOG, AIType, classify
from inventory import Inventory

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
STAT_KEYS = ('sessions', 'prompts', 'days')


def destination_url(destination: str) -> str:
    return json.loads((ASSETS / 'distribution.json').read_text(encoding='utf-8'))[destination]


def campaign_url(destination, medium, year):
    page = destination_url(destination)
    return (
        page
        + '?'
        + urlencode({'utm_source': 'year_in_review', 'utm_medium': medium, 'utm_campaign': f'ai_year_in_review_{year}'})
    )


def share_totals(inventory: Inventory) -> tuple[int, list[int], str]:
    year = date.fromisoformat(inventory['start']).year
    counts = inventory['counts']
    stats = [counts['sessions'], counts['prompts'], counts['days']]
    if any(type(v) is not int or v < 0 for v in stats):
        raise ValueError('Invalid yearbook counts')
    return year, stats, campaign_url('install', 'share', year)


def share_fields(inventory, takeaway):
    year, stats, link = share_totals(inventory)
    counts = inventory['counts']
    months: Counter[int] = Counter()
    for stamp, number in counts.get('day_counts', {}).items():
        day = date.fromisoformat(stamp)
        if type(number) is not int or number < 0 or day.year != year:
            raise ValueError('Invalid dated prompt count')
        if number:
            months[day.month] += number
    streak = counts.get('streak')
    if takeaway == 'streak' and streak and type(streak[2]) is int and streak[2] > 0:
        n = streak[2]
        line = f'My longest stretch was {n:,} {"day" if n == 1 else "days"} in a row.'
    elif takeaway == 'active-months' and months:
        n = len(months)
        line = f'I worked with AI in {n} {"month" if n == 1 else "months"} this year.'
    elif months:
        peak = min(months, key=lambda m: (-months[m], m))
        month = date(year, peak, 1).strftime('%B')
        tied = sum(count == months[peak] for count in months.values()) > 1
        line = f'{month} tied for my busiest month with AI.' if tied else f'{month} was my busiest month with AI.'
    elif stats[0] > 0:
        line = f'My review covers {stats[0]:,} AI {"session" if stats[0] == 1 else "sessions"}.'
    else:
        line = 'My review has zero recorded sessions.'
    return year, line, stats, link


def share_page_url(
    install_url: str, year: int, stats: list[int], title: str | None, profile: AIType | None = None
) -> str:
    """Generate a public card URL locally, without making a request."""
    site = urlsplit(install_url)
    path = site.path.rstrip('/')
    if (site.scheme, site.netloc, path) == ('https', 'faros-ai.github.io', '/skills') and all(
        0 <= n < 10**16 for n in stats
    ):
        code = profile.code if profile else 'all'
        numbers = '/'.join(str(n) for n in stats)
        # Match URLSearchParams on the hosted card, including spaces, stars and tildes.
        query = urlencode({'title': title}, safe='*').replace('~', '%7E') if title else ''
        return urlunsplit(('https', 'htmler.faros.ai', f'/wrap/{year}/{code}/{numbers}', query, ''))
    # A self-hosted site must not send card data to Faros.
    if path.endswith('.html'):
        path = path.rsplit('/', 1)[0]
    fields = {'v': '1', 'year': str(year)}
    if title:
        fields['title'] = title
    page = 'share.html'
    if profile:
        fields['type'] = profile.code
        page = f'share-{profile.code}.html'
    # End with a number so chat apps cannot trim punctuation from the title.
    fields.update((key, str(value)) for key, value in zip(STAT_KEYS, stats, strict=True))
    return urlunsplit((site.scheme, site.netloc, f'{path}/{page}', '', urlencode(fields)))


def promotion_title(editorial):
    """Select only the visible title, not its supporting private evidence."""
    if editorial is None:
        return None
    slides = editorial.get('slides', {})
    if not isinstance(slides, dict):
        raise ValueError('Editorial slides must be an object keyed by role')
    promotion = slides.get('critic')
    if promotion is None:
        return None
    if not isinstance(promotion, dict):
        raise ValueError('Unofficial promotion must be an object')
    title = promotion.get('title')
    limit = 68 if editorial.get('version') == 2 else 105
    if not isinstance(title, str) or not title.strip() or len(title) > limit:
        raise ValueError(f'Unofficial promotion title needs text of at most {limit} characters')
    # Leave the entire title private if the public page cannot accept it.
    if '\ufffd' in title or any(unicodedata.category(char).startswith('C') for char in title):
        return None
    result = ' '.join(title.replace('|', ' ').split())
    return result or None


def export_title_card(title, year, link, destination):
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new('RGB', (1200, 630), '#f7f4ee')
    draw = ImageDraw.Draw(image)
    ink, red = '#211d36', '#cc2b31'

    def font(size, weight):
        face = ImageFont.truetype(str(ASSETS / 'share-geist.ttf'), size)
        if face.get_variation_axes():
            face.set_variation_by_axes([weight])
        return face

    # FreeType substitutes the font's missing glyph without raising an error.
    face = font(64, 700)
    missing = face.getmask('\U0010ffff')
    for char in set(title) - {' '}:
        glyph = face.getmask(char)
        if not glyph.getbbox() or (glyph.size == missing.size and bytes(glyph) == bytes(missing)):
            return False

    draw.rectangle((0, 0, 21, 630), fill=red)
    draw.text((62, 38), 'Faros', font=font(42, 750), fill=ink)
    draw.text((1138, 50), f'{year}  /  AI YEAR IN REVIEW', font=font(24, 600), fill=ink, anchor='ra')
    draw.line((62, 112, 1138, 112), fill=ink, width=2)
    draw.text((62, 150), 'MY UNOFFICIAL PROMOTION', font=font(26, 650), fill=red)

    # Fit by measured pixels, including unusually long unbroken words.
    for size in range(92, 27, -2):
        headline = font(size, 700)
        lines = ['']
        for word in title.split():
            candidate = (lines[-1] + ' ' + word).strip()
            if draw.textlength(candidate, font=headline) <= 1030:
                lines[-1] = candidate
            else:
                if lines[-1]:
                    lines.append('')
                for char in word:
                    if draw.textlength(lines[-1] + char, font=headline) > 1030:
                        lines.append('')
                    lines[-1] += char
        bbox = draw.multiline_textbbox((0, 0), '\n'.join(lines), font=headline, spacing=5)
        if bbox[3] - bbox[1] <= 270:
            break
    draw.multiline_text((62, 207 - bbox[1]), '\n'.join(lines), font=headline, fill=ink, spacing=5)
    draw.rectangle((21, 555, 1200, 630), fill=ink)
    visible = urlsplit(link)
    address = visible.netloc + visible.path.rstrip('/')
    draw.text((62, 576), 'Make your year in review', font=font(24, 650), fill='white')
    draw.text((1138, 576), address, font=font(23, 500), fill='white', anchor='ra')
    image.save(destination, format='PNG')
    return True


def draw_type(draw, font, profile: AIType, ink):
    # Match the four letter shapes on the HTML card using the bundled image renderer.
    tiles = {
        'P': ('#f7df8d', '1111'),
        'F': ('#f5befd', '0101'),
        'D': ('#bdefcc', '0110'),
        'I': ('#c1cefc', '1100'),
        'C': ('#f7df8d', '1001'),
        'R': ('#f5befd', '1010'),
        'S': ('#bdefcc', '1111'),
        'B': ('#c1cefc', '0011'),
    }
    for i, letter in enumerate(profile.code):
        left = 62 + i * 90
        color, corners = tiles[letter]
        # Leave a straight pixel between the two rounded corners on the C and D tiles.
        draw.rounded_rectangle(
            (left, 140, left + 84, 224), radius=41, fill=color, corners=tuple(bit == '1' for bit in corners)
        )
        draw.text((left + 42, 180), letter, font=font(60, 750), fill=ink, anchor='mm')
    size = 74
    while size > 36 and draw.textlength(profile.name, font=font(size, 680)) > 684:
        size -= 2
    draw.text((450, 180), profile.name, font=font(size, 680), fill=ink, anchor='lm')
    traits = ' · '.join(CATALOG['traits'][letter] for letter in profile.code)
    draw.text((62, 238), traits, font=font(23, 620), fill='#982632')


def export_share(inventory: Inventory, takeaway: str, output: Path, editorial=None) -> Path:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ModuleNotFoundError as exc:
        if exc.name != 'PIL':
            raise
        raise ValueError(
            'PNG export requires Pillow. Use the bundled launcher or run uv run --locked python scripts/year_review.py share from the checkout. The private HTML works without Pillow.'
        ) from None

    year, line, stats, link = share_fields(inventory, takeaway)
    title = promotion_title(editorial)
    profile = classify(inventory)
    url = share_page_url(link, year, stats, title, profile)
    output = output.expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise ValueError(f'Choose a new share directory: {output}')
    staging = Path(mkdtemp(prefix='.year-review-share-', dir=output.parent))
    try:
        image = Image.new('RGB', (1200, 630), '#f7f4ee')
        draw = ImageDraw.Draw(image)
        ink, red = '#211d36', '#cc2b31'

        def font(size, weight=500):
            face = ImageFont.truetype(str(ASSETS / 'share-geist.ttf'), size)
            if face.get_variation_axes():
                face.set_variation_by_axes([weight])
            return face

        draw.rectangle((0, 0, 21, 630), fill=red)
        draw.text((62, 38), 'Faros', font=font(42, 750), fill=ink)
        draw.text((1138, 50), f'{year}  /  AI YEAR IN REVIEW', font=font(24, 600), fill=ink, anchor='ra')
        draw.line((62, 112, 1138, 112), fill=ink, width=2)
        if profile:
            draw_type(draw, font, profile, ink)
        headline = font(28, 500) if profile else font(76, 680)
        lines = ['']
        for word in (profile.description if profile else line).split():
            trial = (lines[-1] + ' ' + word).strip()
            if lines[-1] and draw.textlength(trial, font=headline) > 1050:
                lines.append(word)
            else:
                lines[-1] = trial
        draw.multiline_text((62, 273 if profile else 139), '\n'.join(lines), font=headline, fill=ink, spacing=1)
        draw.line((62, 362, 1138, 362), fill=ink, width=2)
        for x, number, label in zip((62, 425, 793), stats, ('Sessions', 'Prompts', 'Active days')):
            size = 65
            while size > 22 and draw.textlength(f'{number:,}', font=font(size, 675)) > 327:
                size -= 4
            draw.text((x, 390), f'{number:,}', font=font(size, 675), fill=ink)
            draw.text((x, 476), label, font=font(27, 480), fill=ink)
        draw.rectangle((21, 555, 1200, 630), fill=ink)
        visible = urlsplit(link)
        address = visible.netloc + visible.path.rstrip('/')
        draw.text((62, 576), 'Make your year in review', font=font(24, 650), fill='white')
        draw.text((1138, 576), address, font=font(23), fill='white', anchor='ra')
        image.save(staging / 'year-in-review.png', format='PNG')
        counted = [
            f'{number:,} {noun if number == 1 else noun + "s"}'
            for number, noun in zip(stats, ('session', 'prompt', 'active day'))
        ]
        intro = f'My AI type is {profile.code} ({profile.name}). What’s yours?\n\n' if profile else ''
        caption = f'{intro}{line} My {year} AI year in review covered {counted[0]}, {counted[1]}, and {counted[2]}.\n\nMake yours: {link}\n'
        (staging / 'caption.txt').write_text(caption, encoding='utf-8')
        (staging / 'share-link.txt').write_text(url + '\n', encoding='utf-8')
        files = ['year-in-review.png', 'caption.txt', 'share-link.txt']
        if title:
            if export_title_card(title, year, link, staging / 'title.png'):
                files.append('title.png')
            (staging / 'title-caption.txt').write_text(
                f'My {year} AI Year in Review gave me a new title: {title}\n\nMake yours: {link}\n', encoding='utf-8'
            )
            files.append('title-caption.txt')
        # Reserve the output name before publishing files, including on concurrent reruns.
        output.mkdir()
        try:
            for name in files:
                (staging / name).replace(output / name)
        except BaseException:
            shutil.rmtree(output)
            raise
    finally:
        shutil.rmtree(staging)
    return output.resolve()
