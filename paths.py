import heapq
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


def a_star(state, start, goals):
    if not goals:
        return None
    wait = turns_until_free(state)

    def guess(spot):
        x, y = spot
        return min(abs(x - goal_x) + abs(y - goal_y) for goal_x, goal_y in goals)

    best = {start: 0}
    queue = [(guess(start), 0, start)]
    while queue:
        _, steps, spot = heapq.heappop(queue)
        if spot in goals:
            return steps
        if steps > best[spot]:
            continue
        x, y = spot
        for step_x, step_y in DIRECTIONS.values():
            next_spot = (x + step_x, y + step_y)
            if not in_bounds(state, *next_spot) or wait.get(next_spot, 0) > steps + 1:
                continue
            if next_spot not in best or steps + 1 < best[next_spot]:
                best[next_spot] = steps + 1
                heapq.heappush(queue, (steps + 1 + guess(next_spot), steps + 1, next_spot))
    return None
