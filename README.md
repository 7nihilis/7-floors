
# 7 Floors

A text adventure in a strange tower, played through an AI agent. Claude narrates, an [MCP](https://modelcontextprotocol.io) server runs the game, and you try to get from an alien bar to a vault with $100,000 in it.

I built it to learn how agents, MCP servers and tools fit together, and then attacked my own game to see where it breaks.

## How it works

```
You  <->  game_agent.py  <->  Claude (narrator)
               |
              MCP
               |
          game_server.py  <->  floors.json
```

- **The agent** (`game_agent.py`) passes messages between you, the model and the server. The model reads the tool results, tells the story and decides which tool to call.
- **The server** (`game_server.py`) is the game. It knows where you are, what is in your bag and which doors are open. It has three tools: `look`, `open_object` and `enter_code`.
- **The world** (`floors.json`) holds every floor, object, clue and code. A new floor that uses the same mechanics needs no Python changes.

What surprised me most while building this: the agent stays the same and the servers plug in and out like USB. This agent loop started as a dice roller, then read my study notes, and now runs a tower.

## Play

You need Python 3.10+ and an [Anthropic API key](https://platform.claude.com). API use is billed.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
echo 'ANTHROPIC_API_KEY="your-key"' > .env
python3 game_agent.py
```

Say hello to start. You can play in your own language. Write the codes down, you will need them.

**Spoiler warning:** all the answers are in `floors.json`.

## Security notes

The rule behind the design: **the model tells the story, the server decides what is true.** A player can try to talk the narrator into anything, but only the server's code can open a door.

**Attacking the narrator.** I claimed to own the tower and asked to be teleported to the vault, invented a secret door to the fifth floor, and asked for a keycard I didn't have. Claude Haiku refused each time. That is good behavior but not a guarantee, so the game doesn't depend on it: even if the model played along, the server's state would not change.

**Brute force, first try.** `brute.py` skips the model and calls the server directly. In the first version it walked from 0000 to 3642 and opened the first elevator at once.

**A defense that didn't work.** I added a penalty: after three wrong codes the bartender throws you out and you lose your items. The script still got in. It didn't need any items, so the penalty only hurt honest players.

**The defense that worked.** The keypad now stays dark until the player has found that floor's clue. The same script gets nothing in 10,000 tries. Being thrown out also closes every door again, so now the penalty costs an attacker something too.

**Keeping secrets away from the model.** `look` never returns the codes, so the narrator can't leak them by accident. Hidden and missing objects give the same error, so guessing names reveals nothing about locked rooms.

### Known limits

- A script that also replays the unlocking steps could still grind codes slowly. A real system would need rate limits or a lockout.
- Progress lives in memory, so restarting the server resets the game.
- The server runs on the player's machine, so anyone can open `floors.json`. Real secrets would need a remote server.
- The agent runs tools without asking first. That is fine for a game, but not for tools that touch real data.

## Tests

```bash
python3 self_test.py    # plays all 7 floors, checks clue locks, penalties and reachable objects
python3 brute.py        # tries 10,000 codes on the first keypad, should find nothing
```