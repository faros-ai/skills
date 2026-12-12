"""Describe the year's conversation habits using only the existing session inventory."""

import json
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from inventory import Inventory

CATALOG = json.loads((Path(__file__).resolve().parents[1] / 'assets/ai-types.json').read_text(encoding='utf-8'))


@dataclass(frozen=True)
class AIType:
    code: str
    evidence: tuple[str, str, str, str]

    @property
    def name(self) -> str:
        return CATALOG['types'][self.code]['name']

    @property
    def description(self) -> str:
        return CATALOG['types'][self.code]['description']


def classify(inventory: Inventory) -> AIType | None:
    """Version 1. Ties resolve to P, I, R and B. Never infer a code from incomplete totals."""
    rows = inventory.get('index', [])
    counts = inventory['counts']
    n = len(rows)
    if n < 10 or n != counts['sessions']:
        return None
    starts: Counter[str] = Counter()
    iterative = returning = prompts = 0
    try:
        daily = counts['day_counts']
        if not isinstance(daily, dict) or any(type(value) is not int or value < 0 for value in daily.values()):
            return None
        days = sorted((value for value in daily.values() if value), reverse=True)
        for row in rows:
            first, last, turns = row['first_day'], row['last_day'], row['inputs']
            if type(turns) is not int or turns < 1 or not daily[first] or not daily[last]:
                return None
            if date.fromisoformat(first) > date.fromisoformat(last) or (first != last and turns < 2):
                return None
            starts[first] += 1
            prompts += turns
            iterative += turns >= 4
            returning += first != last
    except (KeyError, ValueError, TypeError):
        return None
    if len(starts) < 5 or len(days) != counts['days'] or prompts != counts['prompts'] or sum(days) != prompts:
        return None

    parallel = sum(amount >= 2 for amount in starts.values())
    fifth = (len(days) + 4) // 5
    peak = sum(days[:fifth])
    period = 'day' if fifth == 1 else f'{fifth:,} of {len(days):,} active days'
    percentage = f'{peak / prompts:.0%}'
    if percentage == '50%' and peak * 2 < prompts:
        percentage = 'just under 50%'
    code = (
        ('P' if parallel * 2 >= len(starts) else 'F')
        + ('I' if iterative * 2 >= n else 'D')
        + ('R' if returning * 5 >= n else 'C')
        + ('B' if peak * 2 >= prompts else 'S')
    )
    return AIType(
        code,
        (
            f'You started two or more chats on {parallel:,} of {len(starts):,} days with new chats.',
            f'{iterative:,} of {n:,} chats had at least four prompts.',
            f'{returning:,} of {n:,} chats continued on another day.',
            f'Your busiest {period} accounted for {percentage} of your prompts.',
        ),
    )
