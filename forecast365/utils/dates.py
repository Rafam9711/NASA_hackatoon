"""Utilidades para manipular fechas y horizontes."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Iterator


def daterange(start: date, end: date) -> Iterator[date]:
    curr = start
    while curr <= end:
        yield curr
        curr += timedelta(days=1)
