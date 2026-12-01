"""Боты: маршруты, углы и укрытия, пики, стрейф, гранаты, общая информация."""
import math
import random
from collections import deque

from combat import Gunner
from grenades import FIRE_KINDS, FLASH, HE, INCENDIARY, MOLOTOV, SMOKE, preview
from shop import BY_NAME
from vision import can_see, cast

TILE = 32
SPEED, PEEK_SPEED = 122, 95
BODY = 11
BOT_VIEW = 380
AROUND = ((1, 0), (-1, 0), (0, 1), (0, -1))


def distance_field(grid, goal):
    """Расстояние в клетках от каждой свободной клетки до цели."""
    dist = {goal: 0}
    queue = deque([goal])
    while queue:
        c, r = queue.popleft()
        for dc, dr in AROUND:
            n = (c + dc, r + dr)
            if n not in dist and 0 <= n[1] < len(grid) and 0 <= n[0] < len(grid[0]) and not grid[n[1]][n[0]]:
                dist[n] = dist[(c, r)] + 1
                queue.append(n)
    return dist


_fields = {}


def field_to(grid, goal):
    key = (id(grid), goal)
    if key not in _fields:
        _fields[key] = distance_field(grid, goal)
    return _fields[key]


def center(cell):
    return (cell[0] + .5) * TILE, (cell[1] + .5) * TILE


def cell_of(x, y):
    return int(x // TILE), int(y // TILE)


def is_free(grid, x, y):
    return all(not grid[int((y + oy) // TILE)][int((x + ox) // TILE)]
               for ox in (-BODY, BODY) for oy in (-BODY, BODY))


def sees_point(grid, a, b):
    d = math.dist(a, b)
    return d < 1 or cast(grid, a[0], a[1], math.atan2(b[1] - a[1], b[0] - a[0]), d) >= d


def watch_point(grid, cell, danger, steps=9):
    """Откуда ждать врага: несколько шагов по пути в сторону danger."""
    field = field_to(grid, danger)
    seen = cell
    here = cell
    for _ in range(steps):
        here = min(((here[0] + dc, here[1] + dr) for dc, dr in AROUND),
                   key=lambda n: field.get(n, 10 ** 6))
        if sees_point(grid, center(cell), center(here)):
            seen = here
    return center(seen)


def has_cover(grid, cell):
    return any(grid[cell[1] + dr][cell[0] + dc] for dc, dr in AROUND)


def peek_cell(grid, cover, look):
    """Соседняя клетка, откуда видно дальше, чем из укрытия."""
    options = [(cover[0] + dc, cover[1] + dr) for dc in range(-2, 3) for dr in range(-2, 3)]
    options = [c for c in options if 0 <= c[1] < len(grid) and 0 <= c[0] < len(grid[0])
               and not grid[c[1]][c[0]] and sees_point(grid, center(cover), center(c))]
    visible = [c for c in options if sees_point(grid, center(c), look)]
    return random.choice(visible) if visible else cover


class Bot:
    RADIUS = 13

    def __init__(self, team, name):
        self.team, self.name = team, name
        self.x = self.y = self.angle = 0.0
        self.hp = 100
        self.gunner = Gunner()

    def spawn(self, cell, weapon, armor):
        self.x, self.y = center(cell)
        self.hp, self.armor, self.weapon = 100, armor, weapon
        self.angle = math.pi if self.team == "T" else 0.0
        self.flash = self.blind = self.seen_for = 0.0
        self.last_source = self.last_weapon = None
        self.target, self.look_wait = None, random.uniform(0, .1)
        self.enemy_at, self.enemy_age = None, 99.0
        self.strafe, self.strafe_for = 1, 0.0
        self.peeking, self.peek_for = False, random.uniform(1, 3)
        self.throw_wait = random.uniform(1, 4)
        self.nades = random.sample([SMOKE, FLASH, HE, MOLOTOV if self.team == "T" else INCENDIARY], 2)
        self.reaction = random.uniform(.28, .55)
        self.gunner.reset()

    @property
    def alive(self):
        return self.hp > 0

    def hurt(self, damage):
        self.hp = max(0, self.hp - damage)
        self.flash = .1

    def turn(self, x, y, dt, rate=9.0):
        """Плавный поворот к точке."""
        want = math.atan2(y - self.y, x - self.x)
        diff = (want - self.angle + math.pi) % math.tau - math.pi
        self.angle += max(-rate * dt, min(rate * dt, diff))

    def shift(self, grid, dx, dy):
        moved = False
        if is_free(grid, self.x + dx, self.y):
            self.x += dx
            moved = True
        if is_free(grid, self.x, self.y + dy):
            self.y += dy
            moved = True
        return moved

    def go(self, grid, goal, dt, speed=SPEED, face=True):
        """Шаг к клетке goal. True - уже на месте."""
        field = field_to(grid, goal)
        cell = cell_of(self.x, self.y)
        here = field.get(cell)
        if here is None:
            return True
        if here:
            cell = min(((cell[0] + dc, cell[1] + dr) for dc, dr in AROUND),
                       key=lambda n: field.get(n, 10 ** 6))
        tx, ty = center(cell)
        d = math.hypot(tx - self.x, ty - self.y)
        if d < 3:
            return here == 0
        step = min(d, speed * dt)
        self.x += (tx - self.x) / d * step
        self.y += (ty - self.y) / d * step
        if face:
            self.turn(tx, ty, dt)
        return False

    def find_enemy(self, grid, enemies, smokes):
        best, best_d = None, BOT_VIEW
        for e in enemies:
            d = math.hypot(e.x - self.x, e.y - self.y)
            if e.alive and d < best_d and can_see(grid, self.x, self.y, self.angle, e.x, e.y, 13, smokes):
                best, best_d = e, d
        return best

    def fight(self, grid, dt, enemies, smokes):
        """Перестрелка: стрейф, стоп, выстрел; раненый уходит за угол."""
        self.gunner.update(dt, self.weapon)
        self.flash = max(0.0, self.flash - dt)
        self.blind = max(0.0, self.blind - dt)
        self.enemy_age += dt
        if self.blind:
            self.shift(grid, math.cos(self.angle + math.pi) * 90 * dt, math.sin(self.angle + math.pi) * 90 * dt)
            return True, []
        self.look_wait -= dt
        if self.look_wait <= 0 or (self.target and not self.target.alive):
            self.target = self.find_enemy(grid, enemies, smokes)
            self.look_wait = .1
        enemy = self.target
        if not enemy:
            self.seen_for = 0.0
            return False, []
        self.enemy_at, self.enemy_age = (enemy.x, enemy.y), 0.0
        self.seen_for += dt
        self.turn(enemy.x, enemy.y, dt, 14)

        side = math.atan2(enemy.y - self.y, enemy.x - self.x) + math.pi / 2 * self.strafe
        self.strafe_for -= dt
        if self.strafe_for <= 0:
            self.strafe, self.strafe_for = -self.strafe, random.uniform(.25, .6)
        clip = self.gunner.clip(self.weapon)
        retreat = self.hp < 35 or self.gunner.reloading
        if retreat:
            away = math.atan2(self.y - enemy.y, self.x - enemy.x) + .8 * self.strafe
            if not self.shift(grid, math.cos(away) * SPEED * dt, math.sin(away) * SPEED * dt):
                self.strafe = -self.strafe
        moving = self.strafe_for > .22
        if moving and not retreat:
            if not self.shift(grid, math.cos(side) * PEEK_SPEED * dt, math.sin(side) * PEEK_SPEED * dt):
                self.strafe = -self.strafe

        if self.seen_for < self.reaction or self.gunner.cooldown or self.gunner.reloading:
            return True, []
        if not clip[0]:
            self.gunner.reload(self.weapon)
            return True, []
        item = BY_NAME[self.weapon]
        clip[0] -= 1
        self.gunner.cooldown = max(60 / item.rpm, .2)
        damage = item.damage * (.6 if enemy.armor else .8)
        spread = .11 if moving else .055
        shot = self.gunner.trace(grid, self.x, self.y, self.angle + random.gauss(0, spread),
                                 1600, round(damage), [e for e in enemies if e.alive])
        return True, [shot]

    def try_throw(self, grid, target, friends, nade_world):
        """Бросает подходящую гранату в точку target. True, если бросил."""
        d = math.dist((self.x, self.y), target)
        if not self.nades or not 150 < d < 380 or not sees_point(grid, (self.x, self.y), target):
            return False
        kind = self.nades[-1]
        if kind in (HE, *FIRE_KINDS) and any(f.alive and math.dist((f.x, f.y), target) < 180 for f in friends):
            return False
        angle = math.atan2(target[1] - self.y, target[0] - self.x)
        speed = min((210, 300, 400),
                    key=lambda s: math.dist(preview(grid, kind, self.x, self.y, angle, s)[-1], target))
        self.nades.pop()
        self.angle = angle
        nade_world.throw(kind, self.x, self.y, angle, speed, owner=self)
        return True


class Squad:
    """Общий план команды на раунд и обмен информацией."""
    def __init__(self, grid, sites, bots, homes):
        def cells(x, y, w, h):
            return [(c, r) for c in range(x, x + w) for r in range(y, y + h) if not grid[r][c]]

        self.homes = homes
        self.spots = {k: cells(*v) for k, v in sites.items()}
        self.covers = {k: [c for c in cells(x - 2, y - 2, w + 4, h + 4) if has_cover(grid, c)]
                       for k, (x, y, w, h) in sites.items()}
        self.covers["mid"] = [c for c in cells(22, 18, 12, 7) if has_cover(grid, c)]
        self.attack = random.choice(list(sites))
        self.time = 0.0
        self.alert = {}
        self.plan = {}
        ct = [b for b in bots if b.team == "CT"]
        for i, bot in enumerate(ct):
            self.hold(grid, bot, ("A", "B", "A", "B", "mid", "A", "B")[i % 7])
        lanes = {"A": [(40, 7), (38, 14), (32, 14), (46, 14), (30, 2), (42, 13), (50, 13)],
                 "B": [(40, 35), (35, 27), (25, 28), (46, 29), (33, 41), (41, 28), (21, 27)]}
        for i, bot in enumerate(b for b in bots if b.team == "T"):
            via = lanes[self.attack][i % len(lanes[self.attack])]
            if grid[via[1]][via[0]]:
                via = random.choice(self.spots[self.attack])
            self.plan[bot] = {"via": via, "spot": random.choice(self.covers[self.attack]),
                              "delay": random.uniform(0, 5)}

    def hold(self, grid, bot, where):
        cover = random.choice(self.covers[where])
        look = watch_point(grid, cover, self.homes["T" if bot.team == "CT" else "CT"])
        self.plan[bot] = {"where": where, "cover": cover, "look": look, "peek": peek_cell(grid, cover, look)}

    def update(self, grid, dt, bots):
        self.time += dt
        for bot in bots:
            if bot.alive and bot.enemy_age == 0:
                self.alert[bot.team] = (bot.enemy_at, self.time)
        info = self.alert.get("CT")
        if info and self.time - info[1] < .1:
            col, row = cell_of(*info[0])
            for where in ("A", "B"):
                if (col, row) in self.spots[where]:
                    helpers = [b for b in self.plan if b.team == "CT" and b.alive
                               and self.plan[b]["where"] not in (where,)]
                    for bot in helpers[:3]:
                        self.hold(grid, bot, where)

    def act(self, grid, dt, bot, game_round, friends, nade_world):
        """Действия вне перестрелки. True - бот держит "E"."""
        bot.throw_wait -= dt
        info = self.alert.get(bot.team)
        fresh = info and self.time - info[1] < 3
        if fresh and bot.throw_wait <= 0:
            bot.throw_wait = random.uniform(2, 5)
            if bot.try_throw(grid, info[0], friends, nade_world):
                return False

        if game_round.bomb:
            cell = cell_of(*game_round.bomb)
            if bot.team == "CT":
                if game_round.action(bot) == "defuse":
                    return True
                bot.go(grid, cell, dt)
                return False
            self.guard(grid, bot, dt, self.plan[bot]["spot"], game_round.bomb)
            return False

        if bot.enemy_age < 3:
            bot.turn(*bot.enemy_at, dt)
            if bot.enemy_age > .8:
                bot.go(grid, cell_of(*bot.enemy_at), dt, PEEK_SPEED, face=False)
            return False

        plan = self.plan[bot]
        if bot.team == "T":
            if self.time < plan["delay"]:
                return False
            if plan["via"]:
                if bot.go(grid, plan["via"], dt) or math.dist((bot.x, bot.y), center(plan["via"])) < 40:
                    plan["via"] = None
                    bot.try_throw(grid, center(random.choice(self.spots[self.attack])), friends, nade_world)
                return False
            if game_round.dropped:
                alive = [f for f in [bot, *friends] if f.alive and f in self.plan]
                if min(alive, key=lambda f: math.dist((f.x, f.y), game_round.dropped)) is bot:
                    bot.go(grid, cell_of(*game_round.dropped), dt)
                    return False
            carrying = game_round.carrier is bot
            if carrying and game_round.site_at(bot.x, bot.y):
                return True
            arrived = bot.go(grid, plan["spot"], dt)
            if arrived:
                if carrying:
                    plan["spot"] = random.choice(self.spots[self.attack])
                else:
                    bot.turn(*watch_point(grid, plan["spot"], self.homes["CT"]), dt)
            return False

        bot.peek_for -= dt
        if bot.peek_for <= 0:
            bot.peeking = not bot.peeking
            bot.peek_for = random.uniform(.6, 1.4) if bot.peeking else random.uniform(1.5, 4)
        goal = plan["peek"] if bot.peeking else plan["cover"]
        near = math.dist((bot.x, bot.y), center(plan["cover"])) < 4 * TILE
        arrived = bot.go(grid, goal, dt, PEEK_SPEED if near else SPEED, face=not near)
        if near or arrived:
            bot.turn(*plan["look"], dt)
        return False

    def guard(self, grid, bot, dt, spot, bomb):
        """После установки: занять укрытие и смотреть на подходы."""
        if bot.go(grid, spot, dt):
            bot.turn(*watch_point(grid, spot, self.homes["CT"]), dt)
