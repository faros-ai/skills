#!/usr/bin/env python3
"""Make a yearbook and a shareable link from your AI sessions."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# A packaged launcher always uses the private user runtime. The source checkout uses its paired Core.
_python = Path(sys.executable)
_runtime = _python.parent.parent if _python.parent.name == 'bin' else _python.parent
CORE_SCRIPTS = (
    _runtime.parent / 'scripts' if _runtime.name == 'runtime' and (_runtime / '.faros-release').is_file() else None
)


def wrap_guide(text):
    return (
        text.replace("From this skill's directory", 'From the Year in Review directory')
        .replace('sh ./run ', 'sh ./run core ')
        .replace('.\\run.cmd ', '.\\run.cmd core ')
        .replace('sh ../ai-year-in-review/run collect-cloud', 'sh ./run collect-cloud')
    )


def main(checkout_core=None):
    core = checkout_core or CORE_SCRIPTS
    if len(sys.argv) >= 3 and sys.argv[1] == '--core-scripts':
        if not sys.argv[2].strip():
            print('Supply a nonempty scripts directory.', file=sys.stderr)
            return 1
        if core is None:
            core = Path(sys.argv[2])
        del sys.argv[1:3]
    if core is None:
        print(
            'Use the Year in Review run launcher, or scripts/year_review.py in a source checkout.',
            file=sys.stderr,
        )
        return 1
    if CORE_SCRIPTS is not None:
        sys.path.append(str(CORE_SCRIPTS))
        from skill_updates import dispatch

        status = dispatch(CORE_SCRIPTS.parent, sys.argv[1:], bundle=ROOT)
        if status is not None:
            return status
    worker = core / 'work_history.py'
    uses_history = sys.argv[1:2] in (['scan'], ['evidence'], ['plan'])
    if sys.argv[1:2] == ['collect-cloud']:
        return subprocess.run(
            [sys.executable, '-EsB', '-X', 'utf8', str(core / 'collect_cloud.py'), *sys.argv[2:]]
        ).returncode
    if not (core / 'faros_format.py').is_file() or (uses_history and not worker.is_file()):
        print(
            'Year in Review is missing required files. Reinstall the skill and try again.',
            file=sys.stderr,
        )
        return 1
    if sys.argv[1:2] == ['core']:
        core_args = sys.argv[2:]
        if core_args == ['guide']:
            print(wrap_guide((core.parent / 'SKILL.md').read_text(encoding='utf-8')))
            return 0
        if core_args[:1] in (['collect-claude-cloud'], ['collect-codex-cloud']):
            program = {'collect-claude-cloud': 'claude_cloud.py', 'collect-codex-cloud': 'codex_cloud.py'}[core_args[0]]
            return subprocess.run(
                [sys.executable, '-EsB', '-X', 'utf8', str(core / program), *core_args[1:]]
            ).returncode
        command = [sys.executable, '-EsB', '-X', 'utf8', str(core / 'cli.py'), *core_args]
        if core_args[:2] == ['packs', 'read']:
            result = subprocess.run(command, stdout=subprocess.PIPE, encoding='utf-8')
            sys.stdout.write(wrap_guide(result.stdout))
            return result.returncode
        return subprocess.run(command).returncode
    if uses_history:
        return subprocess.run([sys.executable, '-EsB', '-X', 'utf8', str(worker), *sys.argv[1:]]).returncode

    # Core's modules are found after this skill's own and Python's, so nothing beside Core can stand in for either.
    if core != CORE_SCRIPTS:
        sys.path.append(str(core))
    from faros_format import load, writer
    from inventory import load_inventory
    from render import render

    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_subparsers(dest='command', required=True)
    options.add_parser('update', help='Check for a new release or apply an approved update')
    options.add_parser('core', help='Explore your AI usage and past sessions')
    options.add_parser('collect-cloud', help='Attempt opted-in cloud collection')
    options.add_parser('scan', help='Find and count your AI sessions')
    options.add_parser('evidence', help='Read selected excerpts from your sessions')
    profile = options.add_parser('type', help='Explain your AI type from session counts and dates')
    profile.add_argument('--inventory', required=True, type=Path)
    options.add_parser('plan', help='Plan diverse evidence using private session metadata')
    build = options.add_parser('render', help='Create the private HTML report')
    build.add_argument('--inventory', required=True, type=Path)
    build.add_argument('--editorial', type=Path, help='Optional sourced story copy')
    build.add_argument('--name', default='Your')
    build.add_argument(
        '--include-source-links',
        action='store_true',
        help='Embed local transcript links and profile paths in the private report',
    )
    build.add_argument('--output', required=True, type=Path)
    demo = options.add_parser('demo', help='Generate the complete fictional sample')
    demo.add_argument('--output', required=True, type=Path)
    sharing = options.add_parser('share', help='Export public cards, captions, and a link')
    sharing.add_argument('--inventory', required=True, type=Path)
    sharing.add_argument('--takeaway', choices=('peak-month', 'streak', 'active-months'), default='peak-month')
    sharing.add_argument('--editorial', type=Path, help='Also export the unofficial promotion as a separate title card')
    sharing.add_argument('--output', required=True, type=Path, help='A new directory for share files')
    args = parser.parse_args()
    try:
        if args.command == 'render':
            name = args.name.strip()
            if not name or len(name) > 48:
                raise ValueError('The display label needs 1 to 48 characters.')
            editorial = load(args.editorial, (1, 2)) if args.editorial else None
            artwork_directory = args.editorial.expanduser().resolve().parent if args.editorial else None
            data = render(load_inventory(args.inventory), name, editorial, args.include_source_links, artwork_directory)
            print(f'Private review written to {writer(args.output, data)}')
        elif args.command == 'type':
            from ai_type import CATALOG, classify

            ai_type = classify(load_inventory(args.inventory))
            if ai_type:
                print(f'{ai_type.code} · {ai_type.name}\n{ai_type.description}')
                for letter, fact in zip(ai_type.code, ai_type.evidence, strict=True):
                    print(f'{letter} · {CATALOG["traits"][letter]}   {fact}')
            else:
                print('An AI type needs a complete inventory with 10 or more chats started across at least 5 days.')
        elif args.command == 'share':
            from share import export_share

            editorial = load(args.editorial, (1, 2)) if args.editorial else None
            share_dir = export_share(load_inventory(args.inventory), args.takeaway, args.output, editorial)
            print(f'Share files written to {share_dir}')
            print(f'Share link: {(share_dir / "share-link.txt").read_text(encoding="utf-8").strip()}')
            if editorial is not None and not (share_dir / 'title.png').is_file():
                if (share_dir / 'title-caption.txt').is_file():
                    print('The card font cannot display the whole title. The link and caption still include it.')
                elif editorial.get('slides', {}).get('critic'):
                    print('The title contains unsupported characters. It stays in your private yearbook only.')
                else:
                    print('No unofficial promotion was provided. No title card was created.')
        else:
            examples = ROOT / 'examples'
            data = render(
                load_inventory(examples / 'demo-inventory.json'),
                'Riley',
                load(examples / 'demo-editorial.json', (2,)),
                artwork_directory=examples,
            )
            print(f'Fictional demo written to {writer(args.output, data, private=False)}')
    except (OSError, ValueError, TypeError, KeyError, ImportError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
