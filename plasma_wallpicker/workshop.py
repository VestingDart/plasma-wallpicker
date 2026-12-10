"""Searching the Wallpaper Engine Workshop through the Steam Web API.

The search needs your own, free Steam Web API key
(https://steamcommunity.com/dev/apikey). Downloading always goes through
Steam: you subscribe to an item, Steam downloads it into your library and
the picker finds it there. That only works if you own Wallpaper Engine.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from .i18n import _
from .wallpaper_engine import APP_ID

API_URL = "https://api.steampowered.com/IPublishedFileService/QueryFiles/v1/"
API_KEY_URL = "https://steamcommunity.com/dev/apikey"
TYPES = ("Video", "Scene", "Web")  # Workshop tags for what the KDE plugin can play
HIDDEN_TAGS = ("Application", "Mature", "Questionable")

# sort name -> Steam query_type (EPublishedFileQueryType)
SORTS = {
    "trend": 3,      # ranked by trend (uses "days")
    "popular": 9,    # most subscribed of all time
    "newest": 1,     # newest first
    "top": 0,        # best rated
}
TEXT_SEARCH = 12     # ranked by text search


@dataclass
class WorkshopItem:
    id: str
    title: str
    preview_url: str
    type: str                       # Video / Scene / Web (or "" if not tagged)
    subscriptions: int = 0
    file_size: int = 0
    score: float = 0.0
    tags: list[str] = field(default_factory=list)


@dataclass
class Page:
    items: list[WorkshopItem]
    total: int
    next_cursor: str | None         # None = no more pages


def query_params(key: str, text: str = "", sort: str = "trend", type_: str = "",
                 cursor: str = "*", per_page: int = 30) -> list[tuple[str, str]]:
    params = [
        ("key", key), ("appid", APP_ID), ("creator_appid", APP_ID),
        ("query_type", str(TEXT_SEARCH if text.strip() else SORTS.get(sort, 3))),
        ("cursor", cursor or "*"), ("numperpage", str(per_page)),
        ("return_tags", "true"), ("return_previews", "true"), ("return_vote_data", "true"),
        ("match_all_tags", "true"),
    ]
    if sort == "trend" and not text.strip():
        params.append(("days", "7"))
    if text.strip():
        params.append(("search_text", text.strip()))
    if type_ in TYPES:
        params.append(("requiredtags[0]", type_))
    for i, tag in enumerate(HIDDEN_TAGS):
        params.append((f"excludedtags[{i}]", tag))
    return params


def parse_page(data: dict) -> Page:
    resp = data.get("response", {}) if isinstance(data, dict) else {}
    items = []
    for d in resp.get("publishedfiledetails", []) or []:
        if d.get("result", 1) != 1 or d.get("banned"):
            continue
        tags = [t.get("tag", "") for t in d.get("tags", []) if isinstance(t, dict)]
        typ = next((t for t in tags if t in TYPES), "")
        votes = d.get("vote_data") or {}
        items.append(WorkshopItem(
            id=str(d.get("publishedfileid", "")),
            title=str(d.get("title") or d.get("publishedfileid", "")),
            preview_url=str(d.get("preview_url", "")),
            type=typ,
            subscriptions=int(d.get("subscriptions", 0) or 0),
            file_size=int(d.get("file_size", 0) or 0),
            score=float(votes.get("score", 0) or 0),
            tags=tags,
        ))
    cursor = resp.get("next_cursor")
    more = bool(cursor) and bool(resp.get("publishedfiledetails"))
    return Page(items, int(resp.get("total", len(items)) or 0), cursor if more else None)


class WorkshopError(Exception):
    pass


def search(key: str, text: str = "", sort: str = "trend", type_: str = "",
           cursor: str = "*", timeout: int = 20) -> Page:
    """One page of results. Raises WorkshopError with a readable message."""
    if not key.strip():
        raise WorkshopError(_("No Steam Web API key set."))
    url = API_URL + "?" + urllib.parse.urlencode(query_params(key.strip(), text, sort, type_, cursor))
    req = urllib.request.Request(url, headers={"User-Agent": "plasma-wallpicker"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise WorkshopError(_("Steam rejected the API key. Check it under “API key”.")) from e
        raise WorkshopError(_("Steam answered with error {code}.").format(code=e.code)) from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise WorkshopError(_("Steam cannot be reached. Are you online?")) from e
    except ValueError as e:
        raise WorkshopError(_("Unexpected answer from Steam.")) from e
    return parse_page(data)


def item_page(item_id: str, steam: bool) -> str:
    """Item page: in the Steam client (to subscribe there) or in the browser."""
    web = f"https://steamcommunity.com/sharedfiles/filedetails/?id={item_id}"
    return f"steam://url/CommunityFilePage/{item_id}" if steam else web


def browse_page(text: str, steam: bool) -> str:
    """Workshop search without API key: opens Steam's own search."""
    web = ("https://steamcommunity.com/workshop/browse/?" +
           urllib.parse.urlencode({"appid": APP_ID, "searchtext": text, "browsesort": "textsearch"}))
    return f"steam://openurl/{web}" if steam else web


def human_count(n: int) -> str:
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1e3 else str(n)
