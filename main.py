# Welcome to
# __________         __    __  .__                               __
# \______   \_____ _/  |__/  |_|  |   ____   ______ ____ _____  |  | __ ____
#  |    |  _/\__  \\   __\   __\  | _/ __ \ /  ___//    \\__  \ |  |/ // __ \
#  |    |   \ / __ \|  |  |  | |  |_\  ___/ \___ \|   |  \/ __ \|    <\  ___/
#  |________/(______/__|  |__| |____/\_____>______>___|__(______/__|__\\_____>
#
# This file can be a nice home for your Battlesnake logic and helper functions.
#
# To get you started we've included code to prevent your Battlesnake from moving backwards.
# For more info see docs.battlesnake.com

import json
import os
import random
import typing

from evaluate import alive_only, evaluate
from game import from_json
from search import choose_move, choose_move_timed

VERSION = os.environ.get("VERSION", "v0")
DEPTH = 2
SAFETY_MS = 100
VERSIONS = {
    "v0": (alive_only, {}),
    "v1": (evaluate, {"space": 1.0, "length": 10.0, "health": 0.1}),
    "v2": (evaluate, {"space": 1.0, "length": 10.0, "health": 0.1, "food": 5.0}),
    "v3": (evaluate, {"space": 1.0, "length": 10.0, "health": 0.1, "food": 5.0}),
    "v4": (evaluate, {"space": 0.238, "length": 16.949, "health": 0.153, "food": 2.405}),
}
if "WEIGHTS" in os.environ:
    VERSIONS["ga"] = (evaluate, json.loads(os.environ["WEIGHTS"]))
TIMED = {"v3", "v4"}
COLORS = {"v0": "#888888", "v1": "#3399ff", "v2": "#ff6600", "v3": "#9933cc", "v4": "#cc0066", "ga": "#00999f", "starter": "#33cc33"}


# info is called when you create your Battlesnake on play.battlesnake.com
# and controls your Battlesnake's appearance
# TIP: If you open your Battlesnake URL in a browser you should see this data
def info() -> typing.Dict:
    print("INFO")

    return {
        "apiversion": "1",
        "author": VERSION,
        "color": COLORS.get(VERSION, "#888888"),
        "head": "default",  # TODO: Choose head
        "tail": "default",  # TODO: Choose tail
    }


# start is called when your Battlesnake begins a game
def start(game_state: typing.Dict):
    print("GAME START")


# end is called when your Battlesnake finishes a game
def end(game_state: typing.Dict):
    print("GAME OVER\n")


# move is called on every turn and returns your next move
# Valid moves are "up", "down", "left", or "right"
# See https://docs.battlesnake.com/api/example-move for available data
def random_move(game_state: typing.Dict) -> typing.Dict:

    is_move_safe = {"up": True, "down": True, "left": True, "right": True}

    # We've included code to prevent your Battlesnake from moving backwards
    my_head = game_state["you"]["body"][0]  # Coordinates of your head
    my_neck = game_state["you"]["body"][1]  # Coordinates of your "neck"

    if my_neck["x"] < my_head["x"]:  # Neck is left of head, don't move left
        is_move_safe["left"] = False

    elif my_neck["x"] > my_head["x"]:  # Neck is right of head, don't move right
        is_move_safe["right"] = False

    elif my_neck["y"] < my_head["y"]:  # Neck is below head, don't move down
        is_move_safe["down"] = False

    elif my_neck["y"] > my_head["y"]:  # Neck is above head, don't move up
        is_move_safe["up"] = False

    # TODO: Step 1 - Prevent your Battlesnake from moving out of bounds
    # board_width = game_state['board']['width']
    # board_height = game_state['board']['height']

    # TODO: Step 2 - Prevent your Battlesnake from colliding with itself
    # my_body = game_state['you']['body']

    # TODO: Step 3 - Prevent your Battlesnake from colliding with other Battlesnakes
    # opponents = game_state['board']['snakes']

    # Are there any safe moves left?
    safe_moves = []
    for move, isSafe in is_move_safe.items():
        if isSafe:
            safe_moves.append(move)

    if len(safe_moves) == 0:
        print(f"MOVE {game_state['turn']}: No safe moves detected! Moving down")
        return {"move": "down"}

    # Choose a random move from the safe ones
    next_move = random.choice(safe_moves)

    # TODO: Step 4 - Move towards food instead of random, to regain health and survive longer
    # food = game_state['board']['food']

    print(f"MOVE {game_state['turn']}: {next_move}")
    return {"move": next_move}


def move(game_state: typing.Dict) -> typing.Dict:
    if VERSION == "starter":
        return random_move(game_state)
    state = from_json(game_state)
    score, weights = VERSIONS[VERSION]
    if VERSION in TIMED:
        timeout_ms = game_state.get("game", {}).get("timeout", 500)
        budget = min(timeout_ms - SAFETY_MS, 100) / 1000
        next_move, depth = choose_move_timed(state, score, weights, budget)
    else:
        next_move = choose_move(state, score, weights, DEPTH)
        depth = DEPTH
    print(f"MOVE {game_state['turn']}: {next_move} depth {depth}")
    return {"move": next_move}


# Start server when `python main.py` is run
if __name__ == "__main__":
    from server import run_server

    run_server({"info": info, "start": start, "move": move, "end": end})