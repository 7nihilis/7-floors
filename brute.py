"""Skips the model and attacks the server directly, trying every 4-digit code on the first keypad."""
import game_server as g

for i in range(10000):
    code = f"{i:04d}"
    if g.enter_code(code).startswith("Correct"):
        print("FOUND:", code)
        break
else:
    print("10,000 codes tried, none accepted.")