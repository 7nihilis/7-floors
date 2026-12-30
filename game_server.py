import json
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

BASE = Path(__file__).parent
FLOORS = json.loads((BASE / "floors.json").read_text(encoding="utf-8"))
MAX_DROP = 3

state: dict[str, Any] = {
    "floor": "aliens_bar",
    "bag": [],
    "opened": [],
    "seen": [],
    "wrong": 0,
    "falls": 0,
}

mcp = MCPServer(name="7-floors", log_level="WARNING")


def penalty() -> str:
    """Punishes a wrong code. Not a tool: the model cannot call it."""
    floor = FLOORS[state["floor"]]
    if floor["prev"] is not None:
        state["falls"] += 1
        steps = min(state["falls"], MAX_DROP)
        for _ in range(steps):
            if floor["prev"] is None:
                break
            state["floor"] = floor["prev"]
            floor = FLOORS[state["floor"]]
        return f"Wrong code. The elevator drops {steps} floor(s)."

    state["wrong"] += 1
    if state["wrong"] < 3:
        return "Wrong code. The bartender is watching you."

    state["wrong"] = 0
    state["opened"] = []
    state["bag"] = []
    return "Wrong code. The bartender throws you out. You lost everything."


@mcp.tool()
def look() -> str:
    """Describes the current floor, the visible objects and the player's bag."""
    floor = FLOORS[state["floor"]]
    visible = []
    for name, obj in floor["objects"].items():
        if obj["inside"] is None or obj["inside"] in state["opened"]:
            visible.append(name)

    # Only selected fields are returned. The floor's code must never reach the model.
    result = {
        "objects": visible,
        "bag": state["bag"],
        "keypad": f"needs a {len(floor['code'])}-digit code",
    }
    if state["floor"] not in state["seen"]:
        state["seen"].append(state["floor"])
        result["description"] = floor["description"]
    return json.dumps(result, ensure_ascii=False)


@mcp.tool()
def open_object(target: str, code: str = "") -> str:
    """Opens a room, case or vault on the current floor. Use the exact object name from look. If it asks for a code, call again with the player's code."""
    floor = FLOORS[state["floor"]]
    obj = floor["objects"].get(target)

    # Missing and hidden objects give the same error, so hidden ones are not revealed.
    not_found = f"Object {target} not found. Call look and use an exact name from its list."
    if obj is None:
        raise ToolError(not_found)
    if obj["inside"] is not None and obj["inside"] not in state["opened"]:
        raise ToolError(not_found)
    if obj["needs"] is not None and obj["needs"] not in state["bag"]:
        raise ToolError("Object is locked.")
    if obj.get("code") is not None and target not in state["opened"]:
        if code.strip() == "":
            raise ToolError(f"{target} needs a {len(obj['code'])}-digit code. Ask the player for it.")
        if code.strip() != obj["code"]:
            return penalty()

    if target not in state["opened"]:
        state["opened"].append(target)
    text = obj["text"]
    if obj["gives"] is not None and obj["gives"] not in state["bag"]:
        state["bag"].append(obj["gives"])
        text += f" (Added to the bag: {obj['gives']})"
    return text


@mcp.tool()
def enter_code(code: str) -> str:
    """Enters a code on this floor's elevator keypad, or on the vault in the vault room."""
    floor = FLOORS[state["floor"]]

    # The keypad only works after the clue has been found. This is what stops brute force.
    if floor["clue"] not in state["opened"]:
        return "The keypad is dark. Explore this floor first."
    if code.strip() != floor["code"]:
        return penalty()
    if floor["next_needs"] is not None and floor["next_needs"] not in state["bag"]:
        raise ToolError("The elevator needs a special card.")
    if floor["next"] == "WIN":
        return "You opened the vault and found $100,000! The game is over."
    state["floor"] = floor["next"]
    return f"Correct code. The elevator moves to {state['floor']}."


if __name__ == "__main__":
    mcp.run()
