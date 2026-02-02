# main.py

from agents import Agent, Runner, ModelSettings
import argparse
import json
import asyncio

from package.blue_sky import get_latest_post, create_quote_post, create_reply_post, hydrate_post_thread, quote_embed_looks_unavailable
from package.parse_actor import normalize_actor


agent = Agent(
    name="Bible Bobbert",
    instructions=(
        "You are a Bible verse bot that responds to Bluesky posts with relevant Bible verses.\n"
        "Your workflow:\n"
        "1. When given a Bluesky actor (handle, DID, or profile URL), first call normalize_actor(user_input) to normalize it, then call get_latest_post(actor) with the normalized actor to fetch their latest post.\n"
        "2. If no post is found (post is None), inform the user.\n"
        "3. Extract the post text, uri, and cid from the result.\n"
        "4. Select ONE Bible verse that best fits the post text. Return ONLY valid JSON (no markdown, no extra keys, no commentary) in exactly this shape:\n"
        "{\n"
        '  "verse": "<BOOK CHAPTER:VERSE - \\"quote\\">"\n'
        "}\n"
        "The verse value must include the reference and the quote.\n"
        "5. Create a quote post using create_quote_post(text=verse, quoted_uri=uri, quoted_cid=cid).\n"
        "6. Verify the quote embed by calling hydrate_post_thread(uri) with the created quote's uri, then check with quote_embed_looks_unavailable(thread_json).\n"
        "7. If the quote embed looks unavailable (quote_embed_looks_unavailable returns True) or if hydration fails, create a fallback reply using create_reply_post(text=verse, parent_uri=quoted_uri, parent_cid=quoted_cid).\n"
        "8. Return a final JSON summary with: actor, target (uri, cid, text), verse, quote (uri, cid), fallback_used (boolean), and reply (uri, cid or null)."
    ),
    tools=[normalize_actor, get_latest_post, create_quote_post, create_reply_post, hydrate_post_thread, quote_embed_looks_unavailable],
)


async def main(user: str):
    # Pass the user input directly to the agent to orchestrate the workflow
    prompt = f"Process this Bluesky user: {user}"
    
    try:
        result = await Runner.run(agent, input=prompt, max_turns=5)
    except Exception as e:
        print("Runner failed:", e)
        raise
    else:
        print("FINAL:", result.final_output)
    
    # Try to extract JSON from the final output
    raw = result.final_output.strip()
    
    # guard against a potential leading/trailing text
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1:
        raw = raw[start:end+1]
        try:
            obj = json.loads(raw)
            # Print the structured result if it's valid JSON
            print(json.dumps(obj, indent=2))
        except json.JSONDecodeError:
            # If JSON parsing fails, just print the raw output
            print(result.final_output)
    else:
        # If no JSON found, print the raw output
        print(result.final_output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Quote-reply latest Bluesky post with a Bible verse")
    parser.add_argument("-u", "--user", required=True, help="Handle, DID, or bsky.app profile URL")
    args = parser.parse_args()
    asyncio.run(main(args.user))