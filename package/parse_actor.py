# package/parse_actor.py
from __future__ import annotations
from urllib.parse import urlparse
from agents import function_tool

@function_tool
def normalize_actor(user_input: str) -> str:
    s = user_input.strip()

    # Direct DID
    if s.startswith("did:"):
        return s

    # Full URL (profile link)
    if s.startswith("http://") or s.startswith("https://"):
        u = urlparse(s)
        # Expect: /profile/<handle-or-did>
        parts = [p for p in u.path.split("/") if p]
        if len(parts) >= 2 and parts[0] == "profile":
            return parts[1]  # could be did:... or handle
        raise ValueError(f"Unrecognized Bluesky URL path: {u.path}")

    # Otherwise treat as handle-ish
    return s if "." in s else f"{s}.bsky.social"
