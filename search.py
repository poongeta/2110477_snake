import math

WIN = 10000
LOSS = -10000
DRAW = -5000


def terminal_score(state):
    me_dead = state.is_dead(state.my_id)
    opp_dead = state.opp_id is not None and state.is_dead(state.opp_id)
    if me_dead and opp_dead:
        return DRAW
    if me_dead:
        return LOSS
    if opp_dead:
        return WIN
    return None


def max_value(state, depth, a, b, evaluate, version):
    score = terminal_score(state)
    if score is not None:
        return score
    if depth == 0:
        return evaluate(state, version)
    v = -math.inf
    for my_move in state.legal_moves(state.my_id):
        v = max(v, min_value(state, my_move, depth, a, b, evaluate, version))
        if v >= b:
            return v
        a = max(a, v)
    return v


def min_value(state, my_move, depth, a, b, evaluate, version):
    v = math.inf
    for opp_move in state.legal_moves(state.opp_id):
        child = state.simulate(my_move, opp_move)
        v = min(v, max_value(child, depth - 1, a, b, evaluate, version))
        if v <= a:
            return v
        b = min(b, v)
    return v


def choose_move(state, evaluate, version, depth=2):
    moves = state.legal_moves(state.my_id)
    best_move = moves[0]
    best_value = -math.inf
    for my_move in moves:
        v = min_value(state, my_move, depth, -math.inf, math.inf, evaluate, version)
        if v > best_value:
            best_value = v
            best_move = my_move
    return best_move
