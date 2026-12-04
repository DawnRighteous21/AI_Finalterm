from collections import deque


class TacticalExternalBot:
    name = "TacticalExternalBot"

    DIRS = (
        ("MOVE_UP", 0, -1),
        ("MOVE_DOWN", 0, 1),
        ("MOVE_LEFT", -1, 0),
        ("MOVE_RIGHT", 1, 0),
    )

    def choose_action(self, state, player_id):
        me = state.tanks[player_id]
        opp_id = 1 - player_id
        opp_tank = state.tanks[opp_id]
        opp_base = state.bases[opp_id]
        legal = {
            a.value if hasattr(a, "value") else str(a)
            for a in state.legal_actions(player_id)
        }

        if "FIRE" in legal:
            if self._aligned_clear(state, me, opp_tank.x, opp_tank.y):
                return "FIRE"
            if self._aligned_to_base(state, me, opp_base.x, opp_base.y):
                return "FIRE"

        goals = self._firing_lanes(state, opp_base.x, opp_base.y)
        move = self._bfs_first_step(state, me, goals, legal, opp_base)
        if move is not None:
            return move

        if "FIRE" in legal and self._faces_wall_toward(
            state, me, opp_base.x, opp_base.y
        ):
            return "FIRE"

        return "STAY"

    def _firing_lanes(self, state, bx, by):
        lanes = set()
        for _, dx, dy in self.DIRS:
            cx, cy = bx + dx, by + dy
            walls_seen = 0
            while state.in_bounds(cx, cy):
                if (cx, cy) in state.walls:
                    walls_seen += 1
                    if walls_seen > 1:
                        break
                else:
                    lanes.add((cx, cy, -dx, -dy))
                cx += dx
                cy += dy
        return lanes

    def _bfs_first_step(self, state, me, goals, legal, opp_base):
        start = (me.x, me.y, me.facing.dx, me.facing.dy)
        if start in goals:
            return None

        queue = deque()
        visited = {(me.x, me.y)}
        for act, dx, dy in self.DIRS:
            if act not in legal:
                continue
            nx, ny = me.x + dx, me.y + dy
            if (nx, ny, dx, dy) in goals:
                return act
            visited.add((nx, ny))
            queue.append((nx, ny, act))

        while queue:
            cx, cy, first_act = queue.popleft()
            for _, dx, dy in self.DIRS:
                nx, ny = cx + dx, cy + dy
                if not state.in_bounds(nx, ny) or (nx, ny) in visited:
                    continue
                if (nx, ny) in state.walls:
                    continue
                if any(b.hp > 0 and b.x == nx and b.y == ny for b in state.bases):
                    continue
                if (nx, ny, dx, dy) in goals:
                    return first_act
                visited.add((nx, ny))
                queue.append((nx, ny, first_act))

        best_act = None
        best_d = 10**9
        for act, dx, dy in self.DIRS:
            if act not in legal:
                continue
            d = abs(me.x + dx - opp_base.x) + abs(me.y + dy - opp_base.y)
            if d < best_d:
                best_d = d
                best_act = act
        return best_act

    @staticmethod
    def _aligned_clear(state, tank, tx, ty):
        dx, dy = tank.facing.dx, tank.facing.dy
        if dx == 0 and (tank.x != tx or (ty - tank.y) * dy <= 0):
            return False
        if dy == 0 and (tank.y != ty or (tx - tank.x) * dx <= 0):
            return False
        cx, cy = tank.x + dx, tank.y + dy
        while (cx, cy) != (tx, ty):
            if (cx, cy) in state.walls:
                return False
            cx += dx
            cy += dy
        return True

    @staticmethod
    def _aligned_to_base(state, tank, bx, by):
        dx, dy = tank.facing.dx, tank.facing.dy
        if dx == 0 and (tank.x != bx or (by - tank.y) * dy <= 0):
            return False
        if dy == 0 and (tank.y != by or (bx - tank.x) * dx <= 0):
            return False
        walls = 0
        cx, cy = tank.x + dx, tank.y + dy
        while (cx, cy) != (bx, by):
            if (cx, cy) in state.walls:
                walls += 1
                if walls > 1:
                    return False
            cx += dx
            cy += dy
        return True

    @staticmethod
    def _faces_wall_toward(state, tank, tx, ty):
        nx, ny = tank.x + tank.facing.dx, tank.y + tank.facing.dy
        if (nx, ny) not in state.walls:
            return False
        return (abs(nx - tx) + abs(ny - ty)) < (abs(tank.x - tx) + abs(tank.y - ty))
