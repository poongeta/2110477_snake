from collections import namedtuple

DIRS = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}
MAX_HEALTH = 100

Snake = namedtuple("Snake", "body health")
GameState = namedtuple("GameState", "width height food snakes me turn dead", defaults=(0, frozenset()))


def from_json(data):
    board = data["board"]
    snakes = {
        s["id"]: Snake(tuple((p["x"], p["y"]) for p in s["body"]), s["health"])
        for s in board["snakes"]
    }
    food = frozenset((p["x"], p["y"]) for p in board["food"])
    return GameState(board["width"], board["height"], food, snakes, data["you"]["id"], data["turn"])


def in_bounds(state, x, y):
    return 0 <= x < state.width and 0 <= y < state.height


def legal_moves(state, snake_id):
    body = state.snakes[snake_id].body
    hx, hy = body[0]
    moves = []
    for name, (dx, dy) in DIRS.items():
        spot = (hx + dx, hy + dy)
        if spot != body[1] and in_bounds(state, *spot):
            moves.append(name)
    return moves or ["up"]


def default_move(body):
    (hx, hy), (nx, ny) = body[0], body[1]
    for name, (dx, dy) in DIRS.items():
        if (hx - nx, hy - ny) == (dx, dy):
            return name
    return "up"


def simulate(state, moves):
    snakes = {}
    for sid, snake in state.snakes.items():
        dx, dy = DIRS[moves.get(sid) or default_move(snake.body)]
        hx, hy = snake.body[0]
        snakes[sid] = Snake(((hx + dx, hy + dy),) + snake.body[:-1], snake.health - 1)

    food = set(state.food)
    for sid, snake in snakes.items():
        head = snake.body[0]
        if head in state.food:
            snakes[sid] = Snake(snake.body + (snake.body[-1],), MAX_HEALTH)
            food.discard(head)

    dead = {sid for sid, s in snakes.items() if s.health <= 0 or not in_bounds(state, *s.body[0])}
    alive = [sid for sid in snakes if sid not in dead]
    hit = set()
    for sid in alive:
        head = snakes[sid].body[0]
        for other in alive:
            body = snakes[other].body
            if head in body[1:]:
                hit.add(sid)
            elif other != sid and head == body[0] and len(snakes[sid].body) <= len(body):
                hit.add(sid)
    dead |= hit

    alive_snakes = {sid: s for sid, s in snakes.items() if sid not in dead}
    return GameState(
        state.width, state.height, frozenset(food), alive_snakes, state.me, state.turn + 1, state.dead | dead
    )


def is_dead(state, snake_id):
    return snake_id in state.dead
