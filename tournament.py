import argparse
import csv
import json
import os
import re
import statistics
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).parent
RESULTS = HERE / "results"
FIRST_PORT = 8100
RETRIES = 5
RETRY_WAIT = 60
CAUSES = {
    "wall-collision": "wall",
    "snake-self-collision": "self",
    "snake-collision": "body",
    "head-collision": "head",
    "out-of-health": "starved",
}
ELIMINATED = re.compile(r"^(\S+) \S+: Health: -?\d+, Eliminated: ([\w-]+), Turn: \d+")


def port_owner(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}", timeout=1) as response:
            return json.load(response).get("author")
    except OSError:
        return None


def stop_bot(bot):
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(bot.pid)], capture_output=True)
    else:
        bot.terminate()


def start_bot(version, port, log_path):
    owner = port_owner(port)
    if owner is not None:
        raise RuntimeError(f"port {port} is already used by a snake server ({owner}); stop it before running a tournament")
    env = {**os.environ, "VERSION": version, "PORT": str(port), "PYTHONUNBUFFERED": "1"}
    with log_path.open("w") as log:
        bot = subprocess.Popen([sys.executable, "main.py"], cwd=HERE, env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        owner = port_owner(port)
        if owner == version:
            return bot
        if owner is not None:
            stop_bot(bot)
            raise RuntimeError(f"port {port} answered as {owner}, expected {version}")
        time.sleep(0.25)
    stop_bot(bot)
    raise RuntimeError(f"bot {version} did not start on port {port}")


def play_game(cli, players, seed, log_path):
    if seed % 2 == 0:
        players = players[::-1]
    command = [cli, "play", "-r", str(seed), "-o", str(log_path), "-v"]
    for name, port in players:
        command += ["-n", name, "-u", f"http://127.0.0.1:{port}"]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"game {seed} failed:\n{result.stderr[-2000:]}")
    causes = {}
    for line in result.stdout.splitlines():
        match = ELIMINATED.match(line)
        if match:
            name, cause = match.groups()
            causes[name] = CAUSES.get(cause, cause)
    return causes


def play_with_retries(cli, players, seed, log_path):
    for attempt in range(1, RETRIES + 1):
        try:
            return play_game(cli, players, seed, log_path)
        except RuntimeError as error:
            if attempt == RETRIES:
                raise
            reason = str(error).strip().splitlines()[-1]
            print(f"game {seed} failed (attempt {attempt}/{RETRIES}), retrying in {RETRY_WAIT}s: {reason}")
            time.sleep(RETRY_WAIT)


def read_game(log_path, names, causes):
    lines = [json.loads(line) for line in log_path.read_text().splitlines() if line.strip()]
    states = [line for line in lines if "board" in line]
    result = lines[-1]
    winner = None if result.get("isDraw") else result.get("winnerName")
    game = {"winner": winner}
    for name in names:
        seen = [(state["turn"], snake) for state in states for snake in state["board"]["snakes"] if snake["name"] == name]
        last_turn, last = seen[-1]
        alive = name == winner
        if alive:
            death = None
        elif name in causes:
            death = causes[name]
        elif last["health"] <= 1:
            death = "starved"
        else:
            death = "unknown"
        times = [int(snake["latency"]) for _, snake in seen if snake["latency"]]
        game[name] = {"turns": states[-1]["turn"] if alive else last_turn, "death": death, "times": times}
    return game


def read_depths(log_path):
    return [int(line.split()[-1]) for line in log_path.read_text().splitlines() if " depth " in line]


def summarize(games, me, rival, depths):
    wins = sum(game["winner"] == me for game in games)
    losses = sum(game["winner"] == rival for game in games)
    draws = len(games) - wins - losses
    mine = [game[me] for game in games]
    times = [ms for side in mine for ms in side["times"]]
    return {
        "date": datetime.now().isoformat(timespec="seconds"),
        "version": me,
        "rival": rival,
        "games": len(games),
        "wins": wins,
        "losses": losses,
        "draws": draws,
        "win_rate": round(wins / len(games), 3),
        "avg_turns": round(statistics.mean(side["turns"] for side in mine), 1),
        "rival_avg_turns": round(statistics.mean(game[rival]["turns"] for game in games), 1),
        "starved": sum(side["death"] == "starved" for side in mine),
        "collided": sum(side["death"] not in (None, "starved") for side in mine),
        "wall": sum(side["death"] == "wall" for side in mine),
        "self": sum(side["death"] == "self" for side in mine),
        "body": sum(side["death"] == "body" for side in mine),
        "head": sum(side["death"] == "head" for side in mine),
        "median_ms": statistics.median(times) if times else "",
        "max_ms": max(times) if times else "",
        "avg_depth": round(statistics.mean(depths), 2) if depths else "",
    }


def save_row(row):
    lock = RESULTS / "summary.lock"
    for _ in range(600):
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL)
            break
        except FileExistsError:
            time.sleep(0.1)
    else:
        raise RuntimeError(f"{lock} is still locked; delete it if no tournament is saving results")
    try:
        write_row(row)
    finally:
        os.close(handle)
        lock.unlink()


def write_row(row):
    summary = RESULTS / "summary.csv"
    rows = []
    fields = list(row)
    if summary.exists():
        with summary.open(newline="") as file:
            reader = csv.DictReader(file)
            rows = list(reader)
            fields = list(reader.fieldnames) + [field for field in row if field not in reader.fieldnames]
    rows.append(row)
    with summary.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Play one bot version against another and record the results.")
    parser.add_argument("version", help="version to test, e.g. v2")
    parser.add_argument("rival", help="version to play against, e.g. v0")
    parser.add_argument("--games", type=int, default=100, help="number of games (default %(default)s)")
    parser.add_argument("--cli", default="battlesnake", help="path to the Battlesnake rules CLI (default %(default)s)")
    parser.add_argument("--port", type=int, default=FIRST_PORT, help="port for the tested bot; the rival uses the next one (default %(default)s)")
    args = parser.parse_args()
    if args.version == args.rival:
        parser.error("version and rival must be different")

    folder = RESULTS / f"{args.version}_vs_{args.rival}"
    folder.mkdir(parents=True, exist_ok=True)
    players = [(args.version, args.port), (args.rival, args.port + 1)]
    bots = []
    games = []
    try:
        for name, port in players:
            bots.append(start_bot(name, port, folder / f"{name}.log"))
        for seed in range(1, args.games + 1):
            log_path = folder / f"{seed}.jsonl"
            causes = play_with_retries(args.cli, players, seed, log_path)
            game = read_game(log_path, [args.version, args.rival], causes)
            games.append(game)
            wins = sum(g["winner"] == args.version for g in games)
            print(f"game {seed}/{args.games}: winner {game['winner'] or 'draw'} ({wins} wins so far)")
    finally:
        for bot in bots:
            stop_bot(bot)

    depths = read_depths(folder / f"{args.version}.log")
    if "MOVE " not in (folder / f"{args.version}.log").read_text():
        raise RuntimeError(f"{args.version} logged no moves; another server may have answered its games")
    row = summarize(games, args.version, args.rival, depths)
    save_row(row)
    for key, value in row.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()