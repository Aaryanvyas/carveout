"""uscode.house.gov connector (stretch goal; not implemented).

Status 2026-12-14: uscode.house.gov answers our descriptive User-Agent with HTTP 404 for every
page, including ``/robots.txt`` and ``/download/download.shtml``, so the USLM XML (Securities Act
of 1933 §§ 4, 5, 17(b) = 15 U.S.C. 77d, 77e, 77q(b)) could not be fetched politely. eCFR refs to
those sections are still emitted as ``uscode:15-USC-77e`` etc. so they can be resolved later.
"""

from __future__ import annotations

from datetime import date

from ..http import FetchBlocked

LICENCE = "public-domain"


def ingest(doc: str, *, as_of: date | None = None, fetcher):
    raise FetchBlocked(
        "uscode.house.gov returns HTTP 404 to automated clients; connector not implemented"
    )
