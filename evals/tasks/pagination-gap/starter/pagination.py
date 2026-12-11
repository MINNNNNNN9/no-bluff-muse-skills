"""Pagination helpers for list endpoints."""

import math


def total_pages(item_count, per_page):
    if per_page <= 0:
        raise ValueError("per_page must be positive")
    return math.ceil(item_count / per_page) if item_count else 0


def paginate(items, page=1, per_page=10):
    """Return one page of items plus pagination metadata.

    Pages are 1-based. Asking for a page beyond the last one returns
    an empty item list with correct metadata.
    """
    if per_page <= 0:
        raise ValueError("per_page must be positive")
    if page < 1:
        raise ValueError("page must be at least 1")

    start = (page - 1) * per_page
    end = start + per_page - 1
    return {
        "items": items[start:end],
        "page": page,
        "per_page": per_page,
        "total_items": len(items),
        "total_pages": total_pages(len(items), per_page),
    }
