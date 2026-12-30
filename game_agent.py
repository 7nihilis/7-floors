import asyncio
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv
from mcp import Client, StdioServerParameters

BASE = Path(__file__).parent
load_dotenv(BASE / ".env")

MODEL = "claude-haiku-5-5"
SERVER = str(BASE / "game_server.py")
MAX_TURNS = 6  # model calls per player message

SYSTEM = """You are the grumpy, funny narrator of a text adventure in a strange tower. Rules:
- Call look at the start and after every floor change.
- The tools are the only truth. Never invent objects, items, codes or results.
- Include every clue and number from the tool texts, but do not solve puzzles or give hints unless asked.
- Only do what the player asks. Never enter a code the player did not give.
- Reply in the player's language, 2-4 sentences.
- Don't repeat the floor description after the first time."""


async def main():
    claude = anthropic.Anthropic()
    server = StdioServerParameters(command=sys.executable, args=[SERVER])

    async with Client(server) as mcp_client:
        tools = [
            {"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
            for t in (await mcp_client.list_tools()).tools
        ]
        messages = []
        print("Say hello to start, q to quit.\n")

        while True:
            text = input("You: ").strip()
            if text == "q":
                break
            if not text:
                continue
            messages.append({"role": "user", "content": text})

            for _ in range(MAX_TURNS):
                response = claude.messages.create(
                    model=MODEL,
                    max_tokens=2000,
                    system=SYSTEM,
                    messages=messages,
                    tools=tools,
                )
                # A cut-off reply may hold unanswered tool calls, so keep it out of the history.
                if response.stop_reason == "max_tokens":
                    print("[!] Reply was cut off.")
                    break
                messages.append({"role": "assistant", "content": response.content})

                for block in response.content:
                    if block.type == "text":
                        print("Narrator:", block.text)

                if response.stop_reason != "tool_use":
                    break

                results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue
                    try:
                        result = await mcp_client.call_tool(block.name, block.input)
                        output = "".join(c.text for c in result.content if c.type == "text")
                        is_error = bool(result.is_error)
                    except Exception:
                        output, is_error = "Tool failed.", True
                    print("  [tool]", block.name, block.input, "->", output)
                    results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                        "is_error": is_error,
                    })
                messages.append({"role": "user", "content": results})


asyncio.run(main())