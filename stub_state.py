DIRS = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}


class StubState:
    def __init__(self, width, height, snakes, my_id, opp_id, dead=None):
        self.width = width
        self.height = height
        self.snakes = snakes
        self.my_id = my_id
        self.opp_id = opp_id
        self.dead = dead if dead is not None else set()

    @staticmethod
    def from_json(data):
        board = data["board"]
        snakes = {s["id"]: [(p["x"], p["y"]) for p in s["body"]] for s in board["snakes"]}
        my_id = data["you"]["id"]
        opp_id = next((sid for sid in snakes if sid != my_id), None)
        return StubState(board["width"], board["height"], snakes, my_id, opp_id)

    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def legal_moves(self, snake_id):
        if snake_id is None:
            return [None]
        body = self.snakes[snake_id]
        hx, hy = body[0]
        moves = []
        for name, (dx, dy) in DIRS.items():
            nx, ny = hx + dx, hy + dy
            if len(body) > 1 and (nx, ny) == body[1]:
                continue
            if self.in_bounds(nx, ny):
                moves.append(name)
        return moves or ["up"]

    def simulate(self, my_move, opp_move):
        snakes = {sid: list(body) for sid, body in self.snakes.items()}
        for sid, move in ((self.my_id, my_move), (self.opp_id, opp_move)):
            if sid is None or move is None:
                continue
            dx, dy = DIRS[move]
            hx, hy = snakes[sid][0]
            snakes[sid] = [(hx + dx, hy + dy)] + snakes[sid][:-1]
        dead = set(self.dead)
        for sid, body in snakes.items():
            head = body[0]
            if not self.in_bounds(*head):
                dead.add(sid)
                continue
            for oid, other in snakes.items():
                if head in other[1:]:
                    dead.add(sid)
                if oid != sid and head == other[0]:
                    dead.add(sid)
        return StubState(self.width, self.height, snakes, self.my_id, self.opp_id, dead)

    def is_dead(self, snake_id):
        return snake_id in self.dead


def stub_evaluate(state, version):
    return 0
