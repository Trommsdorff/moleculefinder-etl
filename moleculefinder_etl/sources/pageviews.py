"""Wikipedia pageviews as the free demand proxy for build order + popularity."""
from __future__ import annotations
import datetime as dt
from ..config import WIKIMEDIA_PAGEVIEWS
from . import upstream


def monthly_average(article_title: str, months: int = 12) -> int:
    """Trailing-N-month average monthly pageviews for an en.wikipedia article."""
    end = dt.date.today().replace(day=1)
    start = (end - dt.timedelta(days=31 * months)).replace(day=1)
    title = article_title.replace(" ", "_")
    url = (f"{WIKIMEDIA_PAGEVIEWS}/en.wikipedia/all-access/user/"
           f"{title}/monthly/{start:%Y%m%d}/{end:%Y%m%d}")
    body = upstream.fetch(f"wikipedia page views {article_title}", url, timeout=30, missing=(404,))
    items = (body or {}).get("items", [])
    if not items:
        return 0
    return round(sum(i["views"] for i in items) / len(items))
