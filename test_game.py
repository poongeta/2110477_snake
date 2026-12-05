from evaluate import evaluate
from game import from_json, is_dead, simulate
from search import choose_move


def board(me, opp=None, food=(), me_health=100, opp_health=100, size=11):
    def snake(sid, body, health):
        return {"id": sid, "health": health, "body": [{"x": x, "y": y} for x, y in body]}

    snakes = [snake("me", me, me_health)]
    if opp:
        snakes.append(snake("opp", opp, opp_health))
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
    state = board([(5, 5), (4, 5), (3, 5)], opp=[(6, 4), (6, 5), (6, 6), (6, 7)])
    after = simulate(state, {"me": "right", "opp": "down"})
    assert is_dead(after, "me")
    assert not is_dead(after, "opp")


def test_head_to_head_longer_wins():
    state = board([(5, 5), (4, 5), (3, 5)], opp=[(7, 5), (8, 5), (9, 5), (10, 5)])
    after = simulate(state, {"me": "right", "opp": "left"})
    assert is_dead(after, "me")
    assert not is_dead(after, "opp")


def test_head_to_head_equal_both_die():
    state = board([(5, 5), (4, 5), (3, 5)], opp=[(7, 5), (8, 5), (9, 5)])
    after = simulate(state, {"me": "right", "opp": "left"})
    assert is_dead(after, "me")
    assert is_dead(after, "opp")
    assert after.snakes == {}


def test_starved_snake_body_does_not_block():
    state = board([(5, 5), (4, 5), (3, 5)], opp=[(6, 4), (6, 5), (6, 6), (6, 7)], opp_health=1)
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
    state = board([(5, 5), (4, 5), (3, 5)], opp=[(7, 5), (8, 5), (9, 5), (10, 5)])
    assert choose_move(state, evaluate, {}) != "right"


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
