"""Exercise the six tools over actual MCP stdio with no model or API key."""
import argparse
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent.parent / "language-packs" / "fictional-meadow.zip"


@asynccontextmanager
async def connect(pack, server=HERE / "server.py"):
    params = StdioServerParameters(command=sys.executable, args=["-I", str(server), "--pack", str(pack)],
                                   env={"PYTHONUTF8": "1"})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            yield session, init


async def call(session, name, **arguments):
    reply = await session.call_tool(name, arguments)
    if reply.isError or reply.structuredContent is None:
        raise RuntimeError("Tool request failed.")
    return reply.structuredContent


def show(label, response):
    print(f"{label} [{response['status']}]")
    if not response["results"]:
        print("  " + response["message"])
    for item in response["results"]:
        meaning = item.get("explanation") or item.get("meaning")
        print(f"  {item['text']} = {meaning} ({item['source_id']})")
        if item.get("alternative_forms"):
            print("  Alternatives: " + ", ".join(f["text"] for f in item["alternative_forms"]))
        if item.get("pattern"):
            print("  Pattern: " + item["pattern"])


async def demonstrate(pack):
    async with connect(pack) as (session, init):
        print(f"Initialized {init.serverInfo.name} over stdio (MCP {init.protocolVersion})")
        tools = await session.list_tools()
        print("Tools: " + ", ".join(tool.name for tool in tools.tools))
        info = await call(session, "get_language_info")
        print(f"Language: {info['language']} | Pack {info['pack_version']} | {', '.join(info['scripts'])}")
        print("Counts: " + ", ".join(f"{key}={value}" for key, value in info["counts"].items()))
        # Discover demonstration terms through the protocol, never by opening the ZIP.
        words = await call(session, "search_knowledge", kind="vocabulary", limit=1)
        show("Vocabulary search", words)
        if words["results"]:
            word = words["results"][0]
            show(f"Look up {word['meaning']}", await call(session, "lookup_word", word=word["meaning"]))
            show(f"Reverse lookup {word['text']}", await call(session, "lookup_word", word=word["text"]))
            show("Examples", await call(session, "get_examples", word=word["text"]))
        sentences = await call(session, "search_knowledge", kind="sentences", limit=1)
        if sentences["results"]:
            sentence = sentences["results"][0]
            show("Sentence translation", await call(session, "translate_sentence", sentence=sentence["meaning"]))
        show("Grammar", await call(session, "get_grammar_rules", limit=1))
        show("Unknown word", await call(session, "lookup_word", word="__unknown_demo_term__"))


def main():
    parser = argparse.ArgumentParser(description="Demonstrate LinguaSeed MCP using a fictional ZIP.")
    parser.add_argument("--pack", type=Path, default=SAMPLE)
    args = parser.parse_args()
    try:
        asyncio.run(demonstrate(args.pack.resolve()))
    except Exception:
        print("MCP demo failed. Check the server dependencies and pack.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
