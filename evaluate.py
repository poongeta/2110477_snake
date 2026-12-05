from game import MAX_HEALTH
from paths import a_star, flood_fill


def alive_only(state, snake_id, weights):
    return 0.0


def evaluate(state, snake_id, weights):
    me = state.snakes[snake_id]
    other_lengths = [len(snake.body) for other_id, snake in state.snakes.items() if other_id != snake_id]
    space = flood_fill(state, me.body[0])
    length = len(me.body) - max(other_lengths, default=0)
    score = weights["space"] * space + weights["length"] * length + weights["health"] * me.health
    if "food" in weights:
        distance = a_star(state, me.body[0], state.food)
        if distance is None:
            distance = state.width + state.height
        hunger = (MAX_HEALTH - me.health) / MAX_HEALTH
        score -= weights["food"] * hunger * distance
    return score
