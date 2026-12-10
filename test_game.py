import math
import random
import time

from evaluate import alive_only, evaluate
from ga import cross_over, mutation, selection
from game import from_json, is_dead, simulate
from paths import a_star, flood_fill, turns_until_free
from search import Limits, WIN, choose_move, choose_move_timed, closest_opponent, min_value, search_root, terminal_score

V1_WEIGHTS = {"space": 1.0, "length": 10.0, "health": 0.1}
V2_WEIGHTS = {**V1_WEIGHTS, "food": 5.0}


def board(me, opponent=None, food=(), me_health=100, opponent_health=100, size=11):
    def snake(snake_id, body, health):
        return {"id": snake_id, "health": health, "body": [{"x": x, "y": y} for x, y in body]}

    snakes = [snake("me", me, me_health)]
    if opponent:
        snakes.append(snake("opp", opponent, opponent_health))
    data = {
        "turn": 0,
        "board": {"width": size, "height": size, "food": [{"x": x, "y": y} for x, y in food], "snakes": snakes},
        "you": snakes[0],
    }
    return from_json(data)


def test_chasing_own_tail_is_safe():
    state = board([(1, 1), (1, 2), (2, 2), (2, 1)])
    after = simulate(state, {"me": "right"})
    assert not is_dead(after, "me")
    assert after.snakes["me"].body == ((2, 1), (1, 1), (1, 2), (2, 2))


def test_chasing_tail_right_after_eating_kills():
    state = board([(1, 1), (1, 2), (2, 2), (2, 1), (2, 1)])
    assert is_dead(simulate(state, {"me": "right"}), "me")


def test_eating_grows_and_heals():
    state = board([(5, 5), (4, 5), (3, 5)], food=[(6, 5), (0, 0)], me_health=10)
    me = simulate(state, {"me": "right"}).snakes["me"]
    assert me.health == 100
    assert me.body == ((6, 5), (5, 5), (4, 5), (4, 5))
    assert simulate(state, {"me": "right"}).food == frozenset({(0, 0)})


def test_health_drops_and_starving_kills():
    state = board([(5, 5), (4, 5), (3, 5)], me_health=1)
    assert is_dead(simulate(state, {"me": "up"}), "me")
    state = board([(5, 5), (4, 5), (3, 5)], me_health=50)
    assert simulate(state, {"me": "up"}).snakes["me"].health == 49


def test_food_saves_a_starving_snake():
    state = board([(5, 5), (4, 5), (3, 5)], food=[(5, 6)], me_health=1)
    assert not is_dead(simulate(state, {"me": "up"}), "me")


def test_wall_kills():
    state = board([(0, 5), (1, 5), (2, 5)])
    assert is_dead(simulate(state, {"me": "left"}), "me")


def test_hitting_other_body_kills():
    state = board([(5, 5), (4, 5), (3, 5)], opponent=[(6, 4), (6, 5), (6, 6), (6, 7)])
    after = simulate(state, {"me": "right", "opp": "down"})
    assert is_dead(after, "me")
    assert not is_dead(after, "opp")


def test_head_to_head_longer_wins():
    state = board([(5, 5), (4, 5), (3, 5)], opponent=[(7, 5), (8, 5), (9, 5), (10, 5)])
    after = simulate(state, {"me": "right", "opp": "left"})
    assert is_dead(after, "me")
    assert not is_dead(after, "opp")


def test_head_to_head_equal_both_die():
    state = board([(5, 5), (4, 5), (3, 5)], opponent=[(7, 5), (8, 5), (9, 5)])
    after = simulate(state, {"me": "right", "opp": "left"})
    assert is_dead(after, "me")
    assert is_dead(after, "opp")
    assert after.snakes == {}


def test_starved_snake_body_does_not_block():
    state = board([(5, 5), (4, 5), (3, 5)], opponent=[(6, 4), (6, 5), (6, 6), (6, 7)], opponent_health=1)
    after = simulate(state, {"me": "right", "opp": "down"})
    assert not is_dead(after, "me")
    assert is_dead(after, "opp")


def test_simulate_leaves_old_state_alone():
    state = board([(5, 5), (4, 5), (3, 5)], food=[(6, 5)])
    simulate(state, {"me": "right"})
    assert state.snakes["me"].body == ((5, 5), (4, 5), (3, 5))
    assert state.food == frozenset({(6, 5)})
    assert state.dead == frozenset()


def test_missing_move_keeps_going_straight():
    state = board([(5, 5), (4, 5), (3, 5)])
    assert simulate(state, {}).snakes["me"].body[0] == (6, 5)


def test_search_avoids_losing_head_to_head():
    state = board([(5, 5), (4, 5), (3, 5)], opponent=[(7, 5), (8, 5), (9, 5), (10, 5)])
    assert choose_move(state, alive_only, {}) != "right"


POCKET_WALL = [(1, 4), (1, 3), (1, 2), (1, 1), (1, 0), (2, 0), (3, 0), (4, 0), (4, 1), (4, 2), (4, 3)]


def test_flood_fill_open_board_reaches_everything():
    state = board([(5, 5), (4, 5), (3, 5)])
    assert flood_fill(state, (5, 5)) == 120


def test_flood_fill_trapped_pocket():
    state = board([(0, 2), (0, 1), (0, 0)], opponent=POCKET_WALL, size=5)
    assert flood_fill(state, (0, 2)) == 2


def test_tail_frees_one_turn_later_after_eating():
    assert turns_until_free(board([(1, 1), (1, 2), (2, 2), (2, 1)]))[(2, 1)] == 1
    assert turns_until_free(board([(1, 1), (1, 2), (2, 2), (2, 1), (2, 1)]))[(2, 1)] == 2


def test_more_space_scores_higher():
    trapped = board([(0, 2), (0, 1), (0, 0)], opponent=POCKET_WALL, size=5)
    open_board = board([(0, 2), (0, 1), (0, 0)], opponent=[(4, 4), (3, 4), (2, 4)], size=5)
    assert evaluate(trapped, "me", V1_WEIGHTS) < evaluate(open_board, "me", V1_WEIGHTS)


def test_longer_scores_higher():
    shorter = board([(5, 5), (4, 5), (3, 5)], opponent=[(9, 9), (9, 8), (9, 7), (9, 6)])
    longer = board([(5, 5), (4, 5), (3, 5), (2, 5), (1, 5)], opponent=[(9, 9), (9, 8), (9, 7), (9, 6)])
    assert evaluate(shorter, "me", V1_WEIGHTS) < evaluate(longer, "me", V1_WEIGHTS)


def test_v1_search_picks_a_legal_move():
    state = board([(5, 5), (4, 5), (3, 5)], opponent=[(7, 5), (8, 5), (9, 5), (10, 5)], food=[(5, 6)])
    assert choose_move(state, evaluate, V1_WEIGHTS) in ("up", "down")


LONG_WALL = [(5, y) for y in range(8, -1, -1)] + [(x, 0) for x in range(6, 11)] + [(10, y) for y in range(1, 7)]
SHORT_WALL = [(5, y) for y in range(8, -1, -1)]


def test_a_star_goes_around_a_wall():
    state = board([(3, 4), (2, 4), (1, 4)], opponent=LONG_WALL, food=[(7, 4)])
    assert a_star(state, (3, 4), state.food) == 14


def test_a_star_passes_where_the_tail_frees_in_time():
    state = board([(3, 4), (2, 4), (1, 4)], opponent=SHORT_WALL, food=[(7, 4)])
    assert a_star(state, (3, 4), state.food) == 8


def test_a_star_unreachable_or_no_food():
    trapped = board([(0, 2), (0, 1), (0, 0)], opponent=POCKET_WALL, food=[(3, 3)], size=5)
    assert a_star(trapped, (0, 2), trapped.food) is None
    empty = board([(5, 5), (4, 5), (3, 5)])
    assert a_star(empty, (5, 5), empty.food) is None


def test_hungry_snake_prefers_closer_food():
    near = board([(5, 5), (4, 5), (3, 5)], food=[(7, 5)], me_health=20)
    far = board([(5, 5), (4, 5), (3, 5)], food=[(10, 10)], me_health=20)
    assert evaluate(near, "me", V2_WEIGHTS) > evaluate(far, "me", V2_WEIGHTS)


def test_full_snake_ignores_food_distance():
    near = board([(5, 5), (4, 5), (3, 5)], food=[(7, 5)])
    far = board([(5, 5), (4, 5), (3, 5)], food=[(10, 10)])
    assert evaluate(near, "me", V2_WEIGHTS) == evaluate(far, "me", V2_WEIGHTS)


def test_v2_search_eats_when_starving():
    state = board([(5, 5), (4, 5), (3, 5)], food=[(5, 6)], me_health=5)
    assert choose_move(state, evaluate, V2_WEIGHTS) == "up"


def test_root_alpha_gives_the_same_value_as_plain_search():
    state = board(
        [(5, 5), (4, 5), (3, 5), (2, 5)], opponent=[(7, 6), (8, 6), (9, 6), (9, 7)], food=[(5, 7), (1, 1)], me_health=40
    )
    opponent = closest_opponent(state)
    moves = ["up", "down", "right"]
    limits = Limits(time.perf_counter() + 60, state.turn, len(state.snakes["me"].body))
    for depth in (1, 2, 3):
        plain = max(
            min_value(state, opponent, move, depth, -math.inf, math.inf, evaluate, V2_WEIGHTS, limits) for move in moves
        )
        _, value = search_root(state, opponent, moves, depth, evaluate, V2_WEIGHTS, limits)
        assert value == plain


def test_later_death_and_quicker_win_score_higher():
    state = board([(0, 5), (1, 5), (2, 5)], opponent=[(5, 5), (6, 5), (7, 5)])
    dead_now = simulate(state, {"me": "left", "opp": "up"})
    dead_later = dead_now._replace(turn=dead_now.turn + 2)
    assert terminal_score(dead_now, state.turn) < terminal_score(dead_later, state.turn)
    won_now = dead_now._replace(snakes={"me": state.snakes["me"]}, dead=frozenset({"opp"}))
    won_later = won_now._replace(turn=won_now.turn + 2)
    assert terminal_score(won_now, state.turn) > terminal_score(won_later, state.turn) > WIN - 10
    assert terminal_score(dead_now) == terminal_score(dead_later)


def test_timed_search_stays_inside_the_budget():
    state = board(
        [(5, 5), (4, 5), (3, 5), (3, 4), (3, 3)], opponent=[(7, 7), (8, 7), (8, 8), (8, 9)], food=[(1, 1), (9, 2)]
    )
    start = time.perf_counter()
    move, depth = choose_move_timed(state, evaluate, V2_WEIGHTS, budget=0.1)
    assert time.perf_counter() - start < 0.2
    assert move in ("up", "down", "right")
    assert depth >= 2


def test_timed_search_goes_deeper_than_v2():
    state = board([(5, 5), (4, 5), (3, 5)], opponent=[(8, 8), (8, 7), (8, 6)], food=[(1, 9)])
    _, depth = choose_move_timed(state, evaluate, V2_WEIGHTS, budget=0.3)
    assert depth > 2


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)


def test_mutation_changes_one_gene_and_keeps_weights_positive():
    random.seed(0)
    parents = [[1.0, 10.0, 0.1, 5.0], [0.0, 0.0, 0.0, 0.0]]
    for _ in range(50):
        for parent, child in zip(parents, mutation(parents)):
            assert sum(a != b for a, b in zip(parent, child)) <= 1
            assert min(child) >= 0.0
    assert parents == [[1.0, 10.0, 0.1, 5.0], [0.0, 0.0, 0.0, 0.0]]


def test_cross_over_keeps_each_gene_in_place():
    random.seed(0)
    p1, p2 = [1, 2, 3, 4], [5, 6, 7, 8]
    for _ in range(20):
        for child in cross_over([p1, p2]):
            assert all(gene in (a, b) for gene, a, b in zip(child, p1, p2))


def test_selection_keeps_the_two_best_and_drops_duplicates():
    scores = {(1,): 0.5, (2,): 0.2, (3,): 0.9}
    best, parents = selection([[1], [2], [2], [3]], lambda pop: scores[tuple(pop)])
    assert best == (0.2, [2])
    assert parents == [[2], [1]]


def test_selection_still_returns_two_parents_when_all_are_the_same():
    best, parents = selection([[1], [1]], lambda pop: 0.5)
    assert parents == [[1], [1]]