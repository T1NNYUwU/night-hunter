"""Schema-2 research logs: decoding the (gzipped) request body, validating the shape, and the
numbers stored beside each log."""

from __future__ import annotations

import gzip
import json
import zlib
from bisect import bisect_right

MAX_DECOMPRESSED = 20_000_000
GZIP_MAGIC = bytes([0x1F, 0x8B])


class LogError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status
        self.detail = detail


def decode_body(raw: bytes, content_encoding: str | None, limit: int = MAX_DECOMPRESSED):
    """JSON value of a request body; gunzips first when Content-Encoding says gzip or the body
    starts with the gzip magic bytes (a proxy or client may drop the header)."""
    if (content_encoding and content_encoding.strip().lower() == "gzip") or raw[:2] == GZIP_MAGIC:
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        try:
            raw = d.decompress(raw, limit + 1)
        except zlib.error:
            raise LogError(400, "bad gzip body")
        if len(raw) > limit or d.unconsumed_tail:
            raise LogError(413, "decompressed body too large")
    try:
        return json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        raise LogError(400, "body is not valid JSON")


def is_v2(record) -> bool:
    return isinstance(record, dict) and isinstance(record.get("run"), dict) and record["run"].get("schema") == 2


def validate_v2(log) -> dict:
    """Checks the parts the backend relies on. Raises LogError(422)."""
    if not is_v2(log):
        raise LogError(422, "not a schema-2 log")
    run = log["run"]
    for key in ("runId", "source", "mode", "condition"):
        if not isinstance(run.get(key), str) or not run[key]:
            raise LogError(422, f"run.{key} must be a non-empty string")
    if len(run["runId"]) > 64:
        raise LogError(422, "run.runId is longer than 64 characters")
    if not isinstance(run.get("night"), int) or isinstance(run.get("night"), bool):
        raise LogError(422, "run.night must be an integer")
    for key in ("hunter", "players", "events"):
        if not isinstance(log.get(key), list):
            raise LogError(422, f"{key} must be a list")
    outcome = log.get("outcome")
    if not isinstance(outcome, dict) or not isinstance(outcome.get("result"), str) or not outcome["result"]:
        raise LogError(422, "outcome.result must be a non-empty string")
    return log


def truth_mass_rows(log: dict) -> list[tuple[float, float]]:
    """(t, mass) per hunter row with a belief: the probability mass the belief's top nodes put on
    nodes where a living player is (player row with the nearest t <= hunter t + 0.05 per slot)."""
    by_slot: dict[str, list[dict]] = {}
    for p in log.get("players") or []:
        by_slot.setdefault(p.get("slot"), []).append(p)
    series = []
    for rows in by_slot.values():
        rows.sort(key=lambda r: r["t"])
        series.append((rows, [r["t"] for r in rows]))
    out = []
    for h in log.get("hunter") or []:
        belief = h.get("belief")
        if not belief:
            continue
        limit = h["t"] + 0.05
        alive = set()
        for rows, ts in series:
            i = bisect_right(ts, limit) - 1
            if i >= 0 and rows[i].get("state") != "down":
                alive.add(rows[i]["node"])
        out.append((h["t"], sum(p for node, p in belief.get("top") or [] if node in alive)))
    return out


def truth_mass(log: dict) -> float | None:
    """Mean of truth_mass_rows over the night."""
    masses = [m for _, m in truth_mass_rows(log)]
    return sum(masses) / len(masses) if masses else None


def roster_entries(payload: dict | None) -> list[dict]:
    """{pid, prior} of each logged player (random pseudonyms, logs from 2026-12-06 on), in slot order."""
    run = (payload or {}).get("run")
    roster = run.get("roster") if isinstance(run, dict) else None
    if not isinstance(roster, dict):
        return []
    return [e for _, e in sorted(roster.items()) if isinstance(e, dict) and isinstance(e.get("pid"), str)]


AFK_STILL_S = 90.0
NOT_PLAYING = {"noise", "down", "catch", "catch_try", "search"}  # events that happen without the player acting


def is_afk(log: dict) -> bool:
    """Nobody played this night: every player stood still for AFK_STILL_S in a row (time hidden or down
    does not count) and nobody picked up, hid, revived or used anything all night."""
    if any(e.get("kind") not in NOT_PLAYING for e in log.get("events") or []):
        return False
    by_slot: dict[str, list[dict]] = {}
    for p in log.get("players") or []:
        by_slot.setdefault(p.get("slot"), []).append(p)
    for rows in by_slot.values():
        rows.sort(key=lambda r: r["t"])
        still = longest = 0.0
        for a, b in zip(rows, rows[1:]):
            moved = abs(a["x"] - b["x"]) + abs(a["z"] - b["z"]) > 0.05
            still = 0.0 if moved or b.get("state") in ("hidden", "down") else still + b["t"] - a["t"]
            longest = max(longest, still)
        if longest < AFK_STILL_S:
            return False
    return bool(by_slot)


def compress(log: dict) -> bytes:
    return gzip.compress(json.dumps(log, separators=(",", ":")).encode(), mtime=0)


def decompress(gz: bytes) -> dict:
    return json.loads(gzip.decompress(gz))
