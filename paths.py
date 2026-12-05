from collections import deque

from game import DIRECTIONS, in_bounds


def turns_until_free(state):
    wait = {}
    for snake in state.snakes.values():
        length = len(snake.body)
        for index, spot in enumerate(snake.body):
            wait[spot] = max(wait.get(spot, 0), length - index)
    return wait


def flood_fill(state, start):
    wait = turns_until_free(state)
    seen = {start}
    queue = deque([(start, 0)])
    count = 0
    while queue:
        (x, y), steps = queue.popleft()
        for step_x, step_y in DIRECTIONS.values():
            spot = (x + step_x, y + step_y)
            if spot in seen or not in_bounds(state, *spot) or wait.get(spot, 0) > steps + 1:
                continue
            seen.add(spot)
            count += 1
            queue.append((spot, steps + 1))
    return count
