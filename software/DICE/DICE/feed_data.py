import json
import re
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from .feed_csv import read_csv_source
from .feed_media import to_direct_image_url


def build_feed_template(channel_type: str, use_replies_view: bool = False) -> str:
    suffix = "_Replies" if use_replies_view else ""
    return f"DICE/T_Feed_{channel_type}{suffix}.html"


def read_feed(path: str, delimiter: str) -> pd.DataFrame:
    if re.match(r"^https?://\S+", path):
        if "github" in path:
            return read_csv_source(path, delimiter)
        if "docs.google.com/spreadsheets" in path:
            sheet_id = path.split("/d/")[1].split("/")[0]
            gid = "0"
            if "gid=" in path:
                gid = path.split("gid=")[1].split("&")[0].split("#")[0]
            export_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
            return read_csv_source(export_url, delimiter)
        if "drive.google.com" in path:
            if "/uc?" in path:
                return read_csv_source(path, delimiter)
            file_id = path.split("/")[-2]
            download_url = f"https://drive.google.com/uc?id={file_id}"
            return read_csv_source(download_url, delimiter)
        raise ValueError("Unrecognized URL format")
    return read_csv_source(path, delimiter)


def is_url(value: Any) -> bool:
    return bool(re.match(r"^https?://", str(value)))


def preprocess_feed(dataframe: pd.DataFrame, step_config: Dict[str, Any]) -> pd.DataFrame:
    dataframe["datetime"] = pd.to_datetime(dataframe["datetime"], errors="coerce", format="%d.%m.%y %H:%M")
    missing_datetime_mask = dataframe["datetime"].isna()
    if missing_datetime_mask.any():
        dataframe.loc[missing_datetime_mask, "datetime"] = pd.to_datetime(
            dataframe.loc[missing_datetime_mask, "datetime"],
            errors="coerce",
        )

    dataframe["datetime"] = dataframe["datetime"].fillna(pd.Timestamp.now())
    dataframe["date"] = dataframe["datetime"].dt.strftime("%d %b").str.replace(" ", ". ")
    dataframe["date"] = dataframe["date"].str.lstrip("0")
    dataframe["formatted_datetime"] = dataframe["datetime"].dt.strftime("%I:%M %p · %b %d, %Y")

    dataframe["text"] = dataframe["text"].str.replace(
        r"\B(\#[a-zA-Z0-9_]+\b)",
        r'<span class="text-primary">\g<0></span>',
        regex=True,
    )
    dataframe["text"] = dataframe["text"].str.replace(
        r"\B(\$[a-zA-Z0-9_\.]+\b)",
        r'<span class="text-primary">\g<0></span>',
        regex=True,
    )
    dataframe["text"] = dataframe["text"].str.replace(
        r"\B(\@[a-zA-Z0-9_]+\b)",
        r'<span class="text-primary">\g<0></span>',
        regex=True,
    )
    dataframe["text"] = dataframe["text"].str.replace(
        r"(http|ftp|https):\/\/([\w_-]+(?:(?:\.[\w_-]+)+))([\w.,@?^=%&:\/~+#-]*[\w@?^=%&\/~+#-])",
        r'<a class="text-primary">\g<0></a>',
        regex=True,
    )

    dataframe["replies"] = dataframe["replies"].fillna(0).astype(int)
    dataframe["reposts"] = dataframe["reposts"].fillna(0).astype(int)
    dataframe["likes"] = dataframe["likes"].fillna(0).astype(int)
    dataframe["media"] = dataframe["media"].astype(str).str.replace(r"'|,|\[|\]", "", regex=True).str.strip()
    dataframe["media"] = dataframe["media"].apply(to_direct_image_url)
    dataframe["user_image"] = dataframe["user_image"].apply(to_direct_image_url)
    dataframe["pic_available"] = np.where(dataframe["media"].str.contains("http", na=False), True, False)
    dataframe["profile_pic_available"] = dataframe["user_image"].apply(is_url)
    dataframe["icon"] = dataframe["username"].str[:2].str.title()

    color_classes = ["p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8"]
    dataframe["color_class"] = np.random.choice(color_classes, size=len(dataframe))

    dataframe["user_description"] = dataframe["user_description"].str.replace("'", "")
    dataframe["user_description"] = dataframe["user_description"].str.replace('"', "")
    dataframe["user_description"] = dataframe["user_description"].fillna(" ")
    dataframe["user_followers"] = dataframe["user_followers"].map("{:,.0f}".format).str.replace(",", ".")

    condition_column = step_config.get("condition_col")
    if condition_column and condition_column in dataframe.columns and condition_column != "condition":
        dataframe.rename(columns={condition_column: "condition"}, inplace=True)

    if "sequence" not in dataframe.columns:
        dataframe["sequence"] = np.nan

    # A blank "sponsored" cell is read by pandas as NaN, and bool(float('nan')) is True in
    # Python -- without this coercion, every organic row would render as sponsored (templates
    # branch on `{{ if i.sponsored }}`). Coerce to a real boolean so blank/garbage cells are
    # always falsy, and default missing columns to "not sponsored" rather than erroring.
    if "sponsored" in dataframe.columns:
        dataframe["sponsored"] = pd.to_numeric(dataframe["sponsored"], errors="coerce").fillna(0).astype(bool)
    else:
        dataframe["sponsored"] = False

    return dataframe


def feed_conditions(processed_feed: pd.DataFrame) -> List[str]:
    """Returns the feed's conditions in first-appearance order ([] when it has none)."""
    if "condition" not in processed_feed.columns:
        return []
    return [str(condition) for condition in processed_feed["condition"].dropna().unique()]


def validate_commented_posts(processed_feed: pd.DataFrame, step_id: str) -> None:
    """Raises ValueError when a condition has more than one post marked commented_post=1.

    The replies view pins exactly one commented post to the top; with two or more, positions
    would collide, so such a feed is rejected at session creation instead of rendered wrongly.
    """
    if "commented_post" not in processed_feed.columns:
        return
    commented = pd.to_numeric(processed_feed["commented_post"], errors="coerce").fillna(0) == 1
    if "condition" in processed_feed.columns:
        counts = commented.groupby(processed_feed["condition"].astype(str)).sum()
    else:
        counts = pd.Series({"": commented.sum()})
    problems = [
        (f"condition '{condition}' has" if condition else "the feed has") + f" {int(count)} posts"
        for condition, count in counts.items()
        if count > 1
    ]
    if problems:
        raise ValueError(
            f"Step '{step_id}': {'; '.join(problems)} marked commented_post=1. "
            "Mark at most one post per condition."
        )


def build_player_feed(processed_feed: pd.DataFrame, condition: Optional[str], player) -> bool:
    """Writes one player's feed (feed_condition, feed_items_json, sequence) for this round.

    Posts with a `sequence` value keep that position; the others fill the remaining positions
    in random order. Returns True when the player's feed has exactly one commented post, i.e.
    it must be rendered with the replies view.
    """
    tweets = processed_feed.copy()
    player.feed_condition = condition
    if condition is not None:
        tweets = tweets[tweets["condition"].astype(str) == condition]

    commented_post_exists = False
    if "commented_post" in tweets.columns:
        # One reading for every check below and for uses_replies_view: "1"/1.0 -> 1, blank -> 0.
        tweets["commented_post"] = pd.to_numeric(tweets["commented_post"], errors="coerce").fillna(0).astype(int)
        commented_post_exists = (tweets["commented_post"] == 1).sum() == 1
        tweets.loc[tweets["commented_post"] == 1, "sequence"] = 1
    else:
        tweets["commented_post"] = 0

    tweets.loc[(tweets["sequence"] == 1) & (tweets["commented_post"] == 0), "sequence"] = np.where(
        commented_post_exists,
        np.nan,
        1,
    )

    ranks = np.arange(1, len(tweets) + 1)
    available_ranks = ranks[~np.isin(ranks, tweets["sequence"].dropna())]
    np.random.shuffle(available_ranks)
    missing_indices = tweets["sequence"].isnull()
    tweets.loc[missing_indices, "sequence"] = available_ranks[: sum(missing_indices)]

    tweets.sort_values(by="sequence", inplace=True)
    tweets.reset_index(drop=True, inplace=True)

    # default=str covers the raw "datetime" column (pandas Timestamp objects), which isn't
    # JSON-serializable; this mirrors the implicit str() Jinja already applies today when a
    # template renders {{ i.datetime }} directly (see T_Item_Mass_Media.html).
    player.feed_items_json = json.dumps(tweets.to_dict(orient="index"), default=str)
    if "doc_id" in tweets.columns:
        player.sequence = ", ".join(map(str, tweets["doc_id"].tolist()))
    else:
        player.sequence = ""
    return commented_post_exists


def uses_replies_view(feed_items: Dict[str, Any]) -> bool:
    """True when a stored feed has exactly one commented post (same rule as build_player_feed)."""
    commented = [item for item in feed_items.values() if _is_one(item.get("commented_post"))]
    return len(commented) == 1


def _is_one(value: Any) -> bool:
    try:
        return float(value) == 1
    except (TypeError, ValueError):
        return False
