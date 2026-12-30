"""Plays the whole game by itself and checks the locks and penalties on the way."""
import game_server as g
from mcp.server.mcpserver.exceptions import ToolError


def open_everything():
    progress = True
    while progress:  # a newly opened object may unlock another one
        progress = False
        objects = g.FLOORS[g.state["floor"]]["objects"]
        for name in objects:
            if name in g.state["opened"]:
                continue
            try:
                g.open_object(name, objects[name].get("code", ""))
                progress = True
            except ToolError:
                pass  # locked or not visible yet, tried again on the next pass


while True:
    name = g.state["floor"]
    floor = g.FLOORS[name]
    assert g.enter_code(floor["code"]).startswith("The keypad is dark"), "keypad works without the clue!"

    open_everything()
    assert len([o for o in floor["objects"] if o in g.state["opened"]]) == len(floor["objects"]), "unreachable object!"

    if floor["prev"] is not None:
        g.state["falls"] = 0
        g.enter_code("0000")
        assert g.state["floor"] == floor["prev"], "the elevator did not drop!"
        g.enter_code(g.FLOORS[floor["prev"]]["code"])

    answer = g.enter_code(floor["code"])
    print(name, "->", answer)
    if "found $100,000" in answer:
        break
    assert g.state["floor"] != name, "the floor did not change!"

print("All checks passed.")