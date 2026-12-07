import math
import time
from collections import namedtuple

from game import MAX_HEALTH, is_dead, legal_moves, simulate

WIN = 10000
LOSS = -10000
DRAW = -5000
DECIDED = 1000
MAX_DEPTH = 30
EARLY_MEAL = 2.0

Limits = namedtuple("Limits", "deadline root_turn root_length")


class OutOfTime(Exception):
    pass


def terminal_score(state, root_turn=None):
    others_alive = any(snake_id != state.me for snake_id in state.snakes)
    turns = 0 if root_turn is None else state.turn - root_turn
    if is_dead(state, state.me):
        return (LOSS if others_alive else DRAW) + turns
    if not others_alive and state.dead:
        return WIN - turns
    return None


def leaf_value(state, evaluate, weights, limits):
    score = evaluate(state, state.me, weights)
    if limits:
        me = state.snakes[state.me]
        if len(me.body) > limits.root_length:
            score += EARLY_MEAL * (MAX_HEALTH - me.health)
    return score


def closest_opponent(state):
    head_x, head_y = state.snakes[state.me].body[0]
    others = [snake_id for snake_id in state.snakes if snake_id != state.me]

    def distance(snake_id):
        x, y = state.snakes[snake_id].body[0]
        return abs(x - head_x) + abs(y - head_y)

    return min(others, key=distance, default=None)


def max_value(state, opponent, depth, a, b, evaluate, weights, limits=None):
    if limits and time.perf_counter() > limits.deadline:
        raise OutOfTime
    score = terminal_score(state, limits and limits.root_turn)
    if score is not None:
        return score
    if depth == 0:
        return leaf_value(state, evaluate, weights, limits)
    v = -math.inf
    for my_move in legal_moves(state, state.me):
        v = max(v, min_value(state, opponent, my_move, depth, a, b, evaluate, weights, limits))
        if v >= b:
            return v
        a = max(a, v)
    return v


def min_value(state, opponent, my_move, depth, a, b, evaluate, weights, limits=None):
    replies = legal_moves(state, opponent) if opponent in state.snakes else [None]
    v = math.inf
    for opponent_move in replies:
        moves = {state.me: my_move}
        if opponent_move:
            moves[opponent] = opponent_move
        child = simulate(state, moves)
        v = min(v, max_value(child, opponent, depth - 1, a, b, evaluate, weights, limits))
        if v <= a:
            return v
        b = min(b, v)
    return v


def choose_move(state, evaluate, weights, depth=2):
    opponent = closest_opponent(state)
    moves = legal_moves(state, state.me)
    best_move = moves[0]
    best_value = -math.inf
    for my_move in moves:
        v = min_value(state, opponent, my_move, depth, -math.inf, math.inf, evaluate, weights)
        if v > best_value:
            best_value = v
            best_move = my_move
    return best_move


def search_root(state, opponent, moves, depth, evaluate, weights, limits):
    best_move = moves[0]
    a = -math.inf
    for my_move in moves:
        v = min_value(state, opponent, my_move, depth, a, math.inf, evaluate, weights, limits)
        if v > a:
            a = v
            best_move = my_move
    return best_move, a


def choose_move_timed(state, evaluate, weights, budget=0.4):
    limits = Limits(time.perf_counter() + budget, state.turn, len(state.snakes[state.me].body))
    opponent = closest_opponent(state)
    moves = legal_moves(state, state.me)
    best_move = moves[0]
    reached = 0
    for depth in range(1, MAX_DEPTH + 1):
        try:
            best_move, value = search_root(state, opponent, moves, depth, evaluate, weights, limits)
        except OutOfTime:
            break
        reached = depth
        moves = [best_move] + [move for move in moves if move != best_move]
        if value >= WIN - DECIDED or value <= LOSS + DECIDED:
            break
    return best_move, reached
