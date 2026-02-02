# package/blue_sky.py
from __future__ import annotations

import os
import httpx
from atproto import Client, models
from agents import function_tool

PUBLIC_APPVIEW = "https://public.api.bsky.app"
BSKY_HANDLE = os.getenv("BSKY_HANDLE")
BSKY_APP_PASSWORD = os.getenv("BSKY_APP_PASSWORD")

bsky_client = Client()
bsky_client.login(BSKY_HANDLE, BSKY_APP_PASSWORD)

@function_tool
async def get_latest_post(actor: str) -> dict:
    """
    Fetch the *first* feed item from an actor feed (posts OR reposts),
    returning text + uri + cid for the underlying post record.
    """
    url = f"{PUBLIC_APPVIEW}/xrpc/app.bsky.feed.getAuthorFeed"
    params = {"actor": actor, "limit": 1}

    async with httpx.AsyncClient(timeout=20) as http:
        r = await http.get(url, params=params)
        r.raise_for_status()
        data = r.json()

    feed = data.get("feed", [])
    if not feed:
        return {"actor": actor, "post": None}
        
    post_obj = feed[0].get("post", {}) or {}
    record = post_obj.get("record") or {}
        
    text = (record.get("text") or "").strip() 
    uri = post_obj.get("uri")
    cid = post_obj.get("cid")
    
    if uri and cid:
        return {"actor": actor, "post": {"text": text, "uri": uri, "cid": cid}}
        
    return { "actor": actor, "post": None }


@function_tool
def create_quote_post(text: str, quoted_uri: str, quoted_cid: str) -> dict:
    """
    Create a quote post that embeds another post (quoted_uri + quoted_cid).
    """
    embed = models.AppBskyEmbedRecord.Main(
        record=models.ComAtprotoRepoStrongRef.Main(
            uri=quoted_uri,
            cid=quoted_cid,
        )
    )

    res = bsky_client.send_post(text=text, embed=embed)
    return {"uri": res.uri, "cid": res.cid}


@function_tool
def create_reply_post(text: str, parent_uri: str, parent_cid: str) -> dict:
    """
    Create a direct reply to a post. (Root=Parent is OK for top-level posts.)
    """
    reply_ref = models.AppBskyFeedPost.ReplyRef(
        root=models.ComAtprotoRepoStrongRef.Main(uri=parent_uri, cid=parent_cid),
        parent=models.ComAtprotoRepoStrongRef.Main(uri=parent_uri, cid=parent_cid),
    )
    res = bsky_client.send_post(text=text, reply_to=reply_ref)
    return {"uri": res.uri, "cid": res.cid}


@function_tool
async def hydrate_post_thread(uri: str) -> dict:
    """
    Hydrate a post thread view (similar to what clients use) to inspect embeds.
    """
    url = f"{PUBLIC_APPVIEW}/xrpc/app.bsky.feed.getPostThread"
    params = {"uri": uri, "depth": 0, "parentHeight": 0}

    async with httpx.AsyncClient(timeout=20) as http:
        r = await http.get(url, params=params)
        r.raise_for_status()
        return r.json()


@function_tool(strict_mode=False)
def quote_embed_looks_unavailable(thread_json: dict) -> bool:
    """
    Best-effort detection for quote embed being unavailable (detached / notFound / blocked).
    If this returns True, your quote post may show "Removed by author" in clients.
    """
    thread = thread_json.get("thread") or {}
    ttype = (thread.get("$type") or "").lower()
    if "notfound" in ttype or "blocked" in ttype:
        return True

    post = thread.get("post") or {}
    embed = post.get("embed") or {}

    # If there's no embed, or it's not a record-embed, then it's not a “quote post card”.
    etype = (embed.get("$type") or "").lower()
    if "app.bsky.embed.record" not in etype:
        return True

    rec = embed.get("record") or {}
    rtype = (rec.get("$type") or "").lower()

    # record view can be notFound/blocked
    if "notfound" in rtype or "blocked" in rtype:
        return True

    # sometimes the view nests the actual record under 'record'
    inner = rec.get("record")
    if isinstance(inner, dict):
        itype = (inner.get("$type") or "").lower()
        if "notfound" in itype or "blocked" in itype:
            return True

    return False
