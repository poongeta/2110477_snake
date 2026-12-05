from collections import namedtuple

DIRECTIONS = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}
MAX_HEALTH = 100

Snake = namedtuple("Snake", "body health")
GameState = namedtuple("GameState", "width height food snakes me turn dead", defaults=(0, frozenset()))


def from_json(data):
    board = data["board"]
    snakes = {
        snake["id"]: Snake(tuple((point["x"], point["y"]) for point in snake["body"]), snake["health"])
        for snake in board["snakes"]
    }
    food = frozenset((point["x"], point["y"]) for point in board["food"])
    return GameState(board["width"], board["height"], food, snakes, data["you"]["id"], data["turn"])


def in_bounds(state, x, y):
    return 0 <= x < state.width and 0 <= y < state.height


def legal_moves(state, snake_id):
    body = state.snakes[snake_id].body
    head_x, head_y = body[0]
    moves = []
    for name, (step_x, step_y) in DIRECTIONS.items():
        spot = (head_x + step_x, head_y + step_y)
        if spot != body[1] and in_bounds(state, *spot):
            moves.append(name)
    return moves or ["up"]


def default_move(body):
    (head_x, head_y), (neck_x, neck_y) = body[0], body[1]
    for name, step in DIRECTIONS.items():
        if (head_x - neck_x, head_y - neck_y) == step:
            return name
    return "up"


def simulate(state, moves):
    snakes = {}
    for snake_id, snake in state.snakes.items():
        step_x, step_y = DIRECTIONS[moves.get(snake_id) or default_move(snake.body)]
        head_x, head_y = snake.body[0]
        new_head = (head_x + step_x, head_y + step_y)
        snakes[snake_id] = Snake((new_head,) + snake.body[:-1], snake.health - 1)

    food = set(state.food)
    for snake_id, snake in snakes.items():
        head = snake.body[0]
        if head in state.food:
            snakes[snake_id] = Snake(snake.body + (snake.body[-1],), MAX_HEALTH)
            food.discard(head)

    dead = {
        snake_id
        for snake_id, snake in snakes.items()
        if snake.health <= 0 or not in_bounds(state, *snake.body[0])
    }
    alive = [snake_id for snake_id in snakes if snake_id not in dead]
    hit = set()
    for snake_id in alive:
        head = snakes[snake_id].body[0]
        for other_id in alive:
            other_body = snakes[other_id].body
            if head in other_body[1:]:
                hit.add(snake_id)
            elif other_id != snake_id and head == other_body[0] and len(snakes[snake_id].body) <= len(other_body):
                hit.add(snake_id)
    dead |= hit

    alive_snakes = {snake_id: snake for snake_id, snake in snakes.items() if snake_id not in dead}
    return GameState(
        state.width, state.height, frozenset(food), alive_snakes, state.me, state.turn + 1, state.dead | dead
    )


def is_dead(state, snake_id):
    return snake_id in state.dead
