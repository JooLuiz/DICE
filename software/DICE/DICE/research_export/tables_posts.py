"""Builds the posts table: what each step showed, once per step x condition x post.

Replaces the per-participant `feed_items_json` copies in the raw export.
"""
import json
from typing import Any, Dict, List, Sequence, Tuple

from .parsing import as_number, doc_key
from .table import Table
from .tables_core import sorted_players
from .tables_interactions import feed_items_in_order

# No position column: feed order is shuffled per participant (see interactions.position_shown).
FIXED_COLUMNS = ["step_id", "feed_condition", "doc_id"]
# Left out of the table: `sequence` is the per-participant shuffled rank (feed_data.py); the rest are
# rendering helpers derived from other columns, not post content.
EXCLUDED_POST_COLUMNS = {
    "doc_id",
    "sequence",
    "color_class",
    "icon",
    "pic_available",
    "profile_pic_available",
    "date",
    "formatted_datetime",
}


def build_posts_table(players: List[Dict[str, Any]], step_ids: Sequence[str] = ()) -> Table:
    """Returns one row per step x condition x post, steps in configured order (step_ids).

    With shuffled steps a step runs in different rounds for different participants, so rows are
    ordered by the step's configured position; steps missing from step_ids fall back to round.
    """
    step_rank = {step_id: index for index, step_id in enumerate(step_ids)}
    seen: set = set()
    extra_columns: List[str] = []
    records: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []

    for player in sorted_players(players):
        for position, item in enumerate(feed_items_in_order(player.get("feed_items_json")), start=1):
            key = (player.get("step_id"), player.get("feed_condition"), doc_key(item.get("doc_id")) or f"#{position}")
            if key in seen:
                continue
            seen.add(key)
            records.append((player, item))
            extra_columns.extend(
                column for column in item if column not in EXCLUDED_POST_COLUMNS and column not in extra_columns
            )

    # Stable sort: within a step and condition, posts keep the order they were first seen.
    records.sort(
        key=lambda record: (
            step_rank.get(str(record[0].get("step_id") or ""), len(step_rank) + record[0]["round_number"]),
            str(record[0].get("feed_condition") or ""),
        )
    )
    rows = []
    for player, item in records:
        row = [player.get("step_id") or "", player.get("feed_condition") or "", as_number(item.get("doc_id"))]
        row.extend(_cell(item.get(column)) for column in extra_columns)
        rows.append(row)
    return Table("posts", FIXED_COLUMNS + extra_columns, rows)


def _cell(value: Any) -> Any:
    if value is None or (isinstance(value, float) and value != value):  # None or NaN from pandas
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return int(value)
    return value
