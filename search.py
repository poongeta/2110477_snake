import math

from game import is_dead, legal_moves, simulate

WIN = 10000
LOSS = -10000
DRAW = -5000


def terminal_score(state):
    others_alive = any(snake_id != state.me for snake_id in state.snakes)
    if is_dead(state, state.me):
        return LOSS if others_alive else DRAW
    if not others_alive and state.dead:
        return WIN
    return None


def closest_opponent(state):
    head_x, head_y = state.snakes[state.me].body[0]
    others = [snake_id for snake_id in state.snakes if snake_id != state.me]

    def distance(snake_id):
        x, y = state.snakes[snake_id].body[0]
        return abs(x - head_x) + abs(y - head_y)

    return min(others, key=distance, default=None)


def max_value(state, opponent, depth, a, b, evaluate, weights):
    score = terminal_score(state)
    if score is not None:
        return score
    if depth == 0:
        return evaluate(state, state.me, weights)
    v = -math.inf
    for my_move in legal_moves(state, state.me):
        v = max(v, min_value(state, opponent, my_move, depth, a, b, evaluate, weights))
        if v >= b:
            return v
        a = max(a, v)
    return v


def min_value(state, opponent, my_move, depth, a, b, evaluate, weights):
    replies = legal_moves(state, opponent) if opponent in state.snakes else [None]
    v = math.inf
    for opponent_move in replies:
        moves = {state.me: my_move}
        if opponent_move:
            moves[opponent] = opponent_move
        child = simulate(state, moves)
        v = min(v, max_value(child, opponent, depth - 1, a, b, evaluate, weights))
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
