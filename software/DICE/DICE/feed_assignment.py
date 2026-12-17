"""Prepares every player's feed for one round when participants may be on different steps.

Role: groups a round's players by the step they see (their shuffled order, DICE/step_order.py),
loads each step's feed once per session, and assigns each player's condition by participant
so it stays consistent across steps whatever position a step lands in.
Not in this file: reading/preprocessing a CSV and building one player's feed (DICE/feed_data.py).
Key dependencies: DICE.feed_data, DICE.step_order.
See also: software/DICE/tests/test_feed_assignment.py.
"""
from typing import Any, Dict, List, Optional, Sequence

import pandas as pd

from .feed_data import (
    build_feed_template,
    build_player_feed,
    feed_conditions,
    preprocess_feed,
    read_feed,
    validate_commented_posts,
)
from .step_order import step_index_for_player

# Processed feeds keyed by session code, then step index. creating_session runs once per round,
# and with shuffling a step's feed is needed in several rounds; this keeps it to one download and
# one preprocessing per step. Keying by session code means one session never resets or reads
# another's feeds; dict operations on distinct keys are atomic, so no lock is needed. DataFrames
# are kept here, not in session.vars, which oTree pickles to the database.
_feed_cache: Dict[str, Dict[int, pd.DataFrame]] = {}


def clear_feed_cache(session_code: Optional[str]) -> None:
    """Drops one session's cached feeds; called around and after its creating_session rounds."""
    _feed_cache.pop(session_code, None)


def _processed_feed(session, step_index: int, step_config: Dict[str, Any]) -> pd.DataFrame:
    feeds = _feed_cache.setdefault(getattr(session, "code", None), {})
    if step_index not in feeds:
        raw_feed = read_feed(path=step_config["data_path"], delimiter=step_config["delimiter"])
        processed_feed = preprocess_feed(dataframe=raw_feed, step_config=step_config)
        validate_commented_posts(processed_feed, step_id=str(step_config.get("step_id") or ""))
        feeds[step_index] = processed_feed
    return feeds[step_index]


def condition_for_participant(conditions: Sequence[str], participant) -> Optional[str]:
    """Returns the participant's condition: conditions cycled by id_in_session.

    Same result as cycling through the players of a round in id order, so a session without
    shuffled steps gets exactly the assignment it always had.
    """
    if not conditions:
        return None
    return conditions[(participant.id_in_session - 1) % len(conditions)]


def prepare_feeds_for_round(subsession, steps: Sequence[Dict[str, Any]]) -> None:
    """Writes each player's feed for this round and the round-level FEED/feed_conditions."""
    groups: Dict[int, List[Any]] = {}
    for player in subsession.get_players():
        step_index = step_index_for_player(player, len(steps))
        if step_index is None or not steps[step_index].get("data_path"):
            continue
        groups.setdefault(step_index, []).append(player)

    if not groups:
        subsession.FEED = ""
        return

    round_conditions: List[str] = []
    replies_view = False
    channel_type = "Twitter"
    for step_index in sorted(groups):
        step_config = steps[step_index]
        channel_type = step_config.get("channel_type", "Twitter")
        processed_feed = _processed_feed(subsession.session, step_index, step_config)
        conditions = feed_conditions(processed_feed)
        round_conditions.extend(condition for condition in conditions if condition not in round_conditions)
        for player in groups[step_index]:
            condition = condition_for_participant(conditions, player.participant)
            replies_view = build_player_feed(processed_feed, condition, player) or replies_view

    # Kept for the oTree data export only. When a round mixes steps (shuffling), this is the last
    # step's template; pages pick the template per player (C_Feed.feed_template).
    subsession.FEED = build_feed_template(channel_type=channel_type, use_replies_view=replies_view)
    if round_conditions:
        subsession.feed_conditions = ", ".join(round_conditions)
