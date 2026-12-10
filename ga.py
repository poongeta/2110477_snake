import argparse
import csv
import json
import os
import random
import time

from tournament import RESULTS, play_with_retries, port_owner, read_game, start_bot, stop_bot

GENES = ["space", "length", "health", "food"]
START = [1.0, 10.0, 0.1, 5.0]
STEP = [0.5, 5.0, 0.05, 2.5]
RIVAL = "v2"
FIRST_PORT = 8001
SEED_OFFSET = 1000


def mutation(population):
    mutated = []
    for pop in population:
        child = list(pop)
        gene = random.randrange(len(child))
        child[gene] = round(max(0.0, child[gene] + random.uniform(-STEP[gene], STEP[gene])), 3)
        mutated.append(child)
    return mutated


def cross_over(population):
    cut = random.randrange(1, len(population[0]))
    p1, p2 = population[0], population[1]
    return [p1[:cut] + p2[cut:], p2[:cut] + p1[cut:]]


def selection(population, fitness):
    unique_pop = []
    for pop in population:
        if pop not in unique_pop:
            unique_pop.append(pop)
    find_fitness = [(fitness(pop), pop) for pop in unique_pop]
    find_fitness.sort()
    parents = [p for f, p in find_fitness[:2]]
    if len(parents) < 2:
        parents.append(list(parents[0]))
    return find_fitness[0], parents


def is_better(p1, p2):
    if len(p2) == 0 or p1[0] <= p2[0]:
        return True
    return False


def random_pop():
    return [round(random.uniform(0.0, 2 * start), 3) for start in START]


class Arena:
    def __init__(self, cli, games, port):
        self.cli = cli
        self.games = games
        self.players = [("ga", port), (RIVAL, port + 1)]
        self.folder = RESULTS / "ga"
        self.folder.mkdir(parents=True, exist_ok=True)
        self.cache = {}
        self.rival = None

    def __enter__(self):
        self.rival = start_bot(RIVAL, self.players[1][1], self.folder / f"{RIVAL}.log")
        return self

    def __exit__(self, *exc):
        stop_bot(self.rival)

    def fitness(self, weights):
        key = tuple(weights)
        if key not in self.cache:
            self.cache[key] = self.play(weights)
        return self.cache[key]

    def play(self, weights):
        os.environ["WEIGHTS"] = json.dumps(dict(zip(GENES, weights)))
        log = self.folder / "ga.log"
        port = self.players[0][1]
        bot = start_bot("ga", port, log)
        lost = 0.0
        try:
            for seed in range(SEED_OFFSET + 1, SEED_OFFSET + self.games + 1):
                log_path = self.folder / f"{seed}.jsonl"
                causes = play_with_retries(self.cli, self.players, seed, log_path)
                winner = read_game(log_path, ["ga", RIVAL], causes)["winner"]
                if winner == RIVAL:
                    lost += 1
                elif winner is None:
                    lost += 0.5
        finally:
            stop_bot(bot)
            bot.wait(timeout=30)
            for _ in range(40):
                if port_owner(port) is None:
                    break
                time.sleep(0.25)
        if "MOVE " not in log.read_text():
            raise RuntimeError("the GA bot logged no moves; another server may have answered its games")
        return round(lost / self.games, 3)


def main():
    parser = argparse.ArgumentParser(description="Tune the evaluation weights with a genetic algorithm.")
    parser.add_argument("--generations", type=int, default=15, help="number of generations (default %(default)s)")
    parser.add_argument("--games", type=int, default=20, help="games per individual against v2 (default %(default)s)")
    parser.add_argument("--seed", type=int, default=1, help="random seed for the GA (default %(default)s)")
    parser.add_argument("--cli", default="battlesnake", help="path to the Battlesnake rules CLI (default %(default)s)")
    parser.add_argument("--port", type=int, default=FIRST_PORT, help="port for the GA bot; v2 uses the next one (default %(default)s)")
    args = parser.parse_args()
    random.seed(args.seed)

    log_file = RESULTS / "ga_log.csv"
    with log_file.open("w", newline="") as file:
        csv.writer(file).writerow(["generation", "fitness", "win_rate", *GENES, "evaluated", "seconds"])

    population = [list(START), random_pop()]
    best_found = tuple()
    started = time.time()
    with Arena(args.cli, args.games, args.port) as arena:
        for generation in range(args.generations):
            mutated = mutation(population)
            cross_overed = cross_over(population)
            best_pop, population = selection(population + mutated + cross_overed, arena.fitness)
            if is_better(best_pop, best_found):
                best_found = best_pop
            fitness, weights = best_found
            seconds = round(time.time() - started)
            with log_file.open("a", newline="") as file:
                csv.writer(file).writerow([generation, fitness, round(1 - fitness, 3), *weights, len(arena.cache), seconds])
            print(f"generation {generation}: fitness {fitness} (win rate vs {RIVAL} {1 - fitness:.0%}) {weights} [{seconds}s]")
            if fitness == 0:
                break

    fitness, weights = best_found
    print("=====")
    print(f"best: {weights}, win rate vs {RIVAL} {1 - fitness:.0%} over {args.games} games")
    print("put this line in main.py:")
    print(f'    "v4": (evaluate, {json.dumps(dict(zip(GENES, weights)))}),')


if __name__ == "__main__":
    main()
