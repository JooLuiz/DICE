"""Draws and looks up the order in which each participant sees the journey steps.

Role: steps marked shuffle swap positions at random among the positions of the other
shuffled steps; unmarked steps always stay at their own position. The order is drawn
independently per participant at session creation, mirroring how feed posts without a fixed
`sequence` are placed (DICE/feed_data.py).
Not in this file: normalizing the shuffle flag (DICE/journey_config.py) and preparing feeds.
Key dependencies: none (oTree objects are duck-typed).
See also: software/DICE/tests/test_step_order.py.
"""
import random
from typing import Any, Dict, List, Mapping, Optional, Sequence

# participant.vars keys. ORDER_INDEX_KEY drives the lookup (step indexes, independent of the
# step_id text); ORDER_LABEL_KEY is the readable value exported as step_order.
ORDER_INDEX_KEY = "journey_step_order_index"
ORDER_LABEL_KEY = "journey_step_order"

ONE_SHUFFLED_STEP_MESSAGE = (
    "Only one step is marked 'Shuffle this step's position'. Mark two or more steps to "
    "shuffle them among themselves, or none to keep the order as listed."
)


def validate_shuffle_selection(steps: Sequence[Mapping[str, Any]]) -> None:
    """Raises ValueError when exactly one step is marked shuffle (it could never move)."""
    if sum(1 for step in steps if step.get("shuffle")) == 1:
        raise ValueError(ONE_SHUFFLED_STEP_MESSAGE)


def draw_step_order(steps: Sequence[Mapping[str, Any]], rng=random) -> List[int]:
    """Returns one step index per position.

    Unmarked steps keep their own index; the indexes of marked steps are shuffled uniformly
    among the marked positions.
    """
    order = list(range(len(steps)))
    shuffled_positions = [index for index, step in enumerate(steps) if step.get("shuffle")]
    shuffled_indexes = list(shuffled_positions)
    rng.shuffle(shuffled_indexes)
    for position, step_index in zip(shuffled_positions, shuffled_indexes):
        order[position] = step_index
    return order


def format_step_order(steps: Sequence[Mapping[str, Any]], order: Sequence[int]) -> str:
    """Returns the step ids in the order shown, e.g. 'step_1, step_4, step_2'."""
    return ", ".join(str(steps[index].get("step_id") or "") for index in order)


def assign_step_orders(players, steps: Sequence[Mapping[str, Any]], rng=random) -> None:
    """Stores a freshly drawn order on each player's participant (round 1 only).

    Every participant gets an order, even without shuffled steps (then it is the listed order),
    so the exported step_order column is always filled.
    """
    for player in players:
        order = draw_step_order(steps, rng=rng)
        participant_vars = player.participant.vars
        participant_vars[ORDER_INDEX_KEY] = order
        participant_vars[ORDER_LABEL_KEY] = format_step_order(steps, order)


def _participant_order(player, step_count: int) -> Optional[List[int]]:
    participant_vars = getattr(player.participant, "vars", None) or {}
    order = participant_vars.get(ORDER_INDEX_KEY)
    if isinstance(order, list) and len(order) == step_count:
        return order
    return None


def step_index_for_player(player, step_count: int) -> Optional[int]:
    """Returns the index of the step this player's participant sees in this round.

    None past the last step. Falls back to the listed order for participants without a stored
    order (e.g. sessions created before step shuffling existed).
    """
    round_number = player.round_number
    if not 1 <= round_number <= step_count:
        return None
    order = _participant_order(player, step_count)
    return order[round_number - 1] if order else round_number - 1


def step_config_for_player(player, steps: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Returns the step this player's participant sees in this round, or None past the end."""
    step_index = step_index_for_player(player, len(steps))
    return None if step_index is None else steps[step_index]


def step_order_label(participant) -> str:
    """Returns the exported step_order value for a participant ('' when none was stored)."""
    participant_vars = getattr(participant, "vars", None) or {}
    return str(participant_vars.get(ORDER_LABEL_KEY) or "")
