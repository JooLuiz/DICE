"""Builds the interactions table: one row per participant x step x post, no JSON.

Merges the per-round JSON lists (viewport, row height, likes, replies, reposts, promoted clicks)
and the scroll sequence by doc_id, in the order the posts were shown.
"""
from typing import Any, Dict, List

from .parsing import (
    as_flag,
    as_number,
    doc_key,
    index_by_doc_id,
    load_dict,
    load_list,
    parse_sequence,
    sum_by_doc_id,
    summarize_scroll_sequence,
)
from .table import Table
from .tables_core import sorted_players

INTERACTION_COLUMNS = [
    "participant_code",
    "participant_label",
    "step_id",
    "round_number",
    "feed_condition",
    "doc_id",
    "position_shown",
    "dwell_seconds",
    "row_height_px",
    "liked",
    "replied",
    "reply_text",
    "reposted",
    "repost_note",
    "is_promoted",
    "promoted_clicked",
    "first_seen_order",
    "times_in_scroll_sequence",
    "link_clicks",
]


STORIES_CHANNEL = "Stories"


def build_interactions_table(players: List[Dict[str, Any]], steps: Dict[str, Dict[str, Any]]) -> Table:
    rows: List[List[Any]] = []
    for player in sorted_players(players):
        step = steps.get(str(player.get("step_id") or ""), {})
        # stories.js logs every story in the scroll sequence, not only the viewed ones.
        rows.extend(_player_rows(player, has_scroll_log=step.get("channel_type") != STORIES_CHANNEL))
    return Table("interactions", list(INTERACTION_COLUMNS), rows)


def feed_items_in_order(raw_feed_items: Any) -> List[Dict[str, Any]]:
    """Returns feed_items_json values ordered by their display-position keys ('0', '1', ...)."""
    feed_items = load_dict(raw_feed_items)

    def position(key: str) -> Any:
        return (0, int(key)) if str(key).isdigit() else (1, str(key))

    return [feed_items[key] for key in sorted(feed_items, key=position) if isinstance(feed_items[key], dict)]


def _doc_order(player: Dict[str, Any], feed_items: List[Dict[str, Any]], tracked: List[Dict]) -> List[str]:
    """Shown order: player.sequence, else feed item order, then any tracked doc not yet listed."""
    order = parse_sequence(player.get("sequence"))
    if not order:
        order = [doc_key(item.get("doc_id")) for item in feed_items if doc_key(item.get("doc_id"))]
    for index in tracked:
        for key in index:
            if key not in order:
                order.append(key)
    return order


def _player_rows(player: Dict[str, Any], has_scroll_log: bool) -> List[List[Any]]:
    feed_items = feed_items_in_order(player.get("feed_items_json"))
    feed_by_doc = index_by_doc_id(feed_items)
    dwell = sum_by_doc_id(load_list(player.get("viewport_data")), "duration")
    heights = index_by_doc_id(load_list(player.get("rowheight_data")))
    likes = index_by_doc_id(load_list(player.get("likes_data")))
    replies = index_by_doc_id(load_list(player.get("replies_data")))
    reposts = index_by_doc_id(load_list(player.get("reposts_data")))
    promoted = index_by_doc_id(load_list(player.get("promoted_post_clicks")))
    order = _doc_order(player, feed_items, [dwell, likes, replies, reposts, promoted])
    scroll = summarize_scroll_sequence(player.get("scroll_sequence"), doc_ids=order) if has_scroll_log else {}
    no_scroll_data = ("", 0, 0) if has_scroll_log else ("", "", "")

    rows = []
    for position, doc_id in enumerate(order, start=1):
        reply = replies.get(doc_id, {})
        repost = reposts.get(doc_id, {})
        first_seen, views, link_clicks = scroll.get(doc_id, no_scroll_data)
        rows.append(
            [
                player["participant_code"],
                player["participant_label"],
                player.get("step_id") or "",
                player["round_number"],
                player.get("feed_condition") or "",
                as_number(doc_id),
                position,
                dwell.get(doc_id, ""),
                as_number(heights.get(doc_id, {}).get("height")),
                as_flag(likes.get(doc_id, {}).get("liked")),
                as_flag(reply.get("hasReply")) if reply else "",
                reply.get("reply") or "",
                as_flag(repost.get("reposted")) if repost else "",
                repost.get("repost_note") or "",
                _is_promoted(doc_id, feed_by_doc, promoted),
                as_flag(promoted[doc_id].get("clicked")) if doc_id in promoted else "",
                first_seen,
                views,
                link_clicks,
            ]
        )
    return rows


def _is_promoted(doc_id: str, feed_by_doc: Dict[str, Dict], promoted: Dict[str, Dict]) -> int:
    if doc_id in promoted:
        return 1
    return as_flag(feed_by_doc.get(doc_id, {}).get("sponsored")) or 0
