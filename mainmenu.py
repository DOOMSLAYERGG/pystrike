"""Главное меню: живой фон, выбор карты и экран подбора игроков."""
import math
import random

import pygame

from matchmaking import Matchmaking
from soldier_art import LOOKS, draw_soldier

TITLE = "ПЕСЧАНЫЙ ФРОНТ"
MAP_NAME = "Пыльный город"
CARDS = [(MAP_NAME, (214, 150, 70), True), ("Порт", (60, 130, 170), False), ("Метель", (120, 150, 190), False),
         ("Завод", (160, 90, 60), False), ("Оазис", (80, 150, 100), False)]
WHITE, GRAY, GOLD, GREEN = (238, 238, 238), (140, 144, 152), (240, 184, 70), (100, 220, 120)


class MainMenu:
    def __init__(self, size, world):
        self.w, self.h = size
        self.world = world
        self.state = "main"
        self.time = 0.0
        self.search = None
        self.buttons = {}
        k = min(self.h / 720, self.w / 1280)
        self.big = pygame.font.SysFont("arial", int(64 * k), bold=True)
        self.mid = pygame.font.SysFont("arial", int(28 * k), bold=True)
        self.small = pygame.font.SysFont("arial", int(19 * k))
        self.k = k
        self.veil = pygame.Surface(size).convert()
        self.veil.fill((10, 12, 20))
        self.veil.set_alpha(165)
        width = 420
        self.preview = pygame.transform.smoothscale(
            world, (int(width * k), int(width * k * world.get_height() / world.get_width())))
        self.dust = [[random.uniform(0, self.w), random.uniform(0, self.h), random.uniform(8, 40),
                      random.uniform(-6, 6), 0.0, 0.0] for _ in range(90)]
        self.tracers = []
        self.waves = []
        card = (int(190 * k), int(280 * k))
        self.pictures = [self.card_art(i, card, world) for i in range(len(CARDS))]
        tiny = pygame.transform.smoothscale(world, (48, 27))
        self.blurred = pygame.transform.smoothscale(tiny, size)
        self.frost = pygame.Surface(size).convert()
        self.frost.fill((92, 122, 160))
        self.frost.set_alpha(165)

    def card_art(self, index, size, world):
        """Своя картинка карты: фрагмент нашей карты или нарисованный силуэт."""
        w, h = size
        _, tone, ready = CARDS[index]
        if ready:
            crop = pygame.Rect(world.get_width() // 4, 0, int(world.get_height() * w / h), world.get_height())
            art = pygame.transform.smoothscale(world.subsurface(crop), size)
        else:
            art = pygame.Surface(size)
            for y in range(h):
                t = y / h
                art.fill([int(c * (1.1 - t * .8)) for c in tone], (0, y, w, 1))
            rnd = random.Random(index * 11)
            x = 0
            while x < w:
                width, height = rnd.randint(w // 8, w // 4), rnd.randint(h // 6, h // 2)
                pygame.draw.rect(art, [c // 4 for c in tone], (x, h - height, width, height))
                x += width
        shade = pygame.Surface((w, h // 3), pygame.SRCALPHA)
        for y in range(h // 3):
            shade.fill((0, 0, 0, int(210 * y / (h // 3))), (0, y, w, 1))
        art.blit(shade, (0, h - h // 3))
        return art

    def emblem(self, screen, index, x, y):
        """Собственный круглый значок карты."""
        k = self.k
        _, tone, _ = CARDS[index]
        pygame.draw.circle(screen, (22, 26, 36), (x, y), int(46 * k))
        pygame.draw.circle(screen, tone, (x, y), int(41 * k), max(2, int(5 * k)))

        def at(*points):
            return [(x + px * k, y + py * k) for px, py in points]

        shapes = [
            [at((-24, 16), (-24, -2), (-12, -2), (-12, -14), (2, -14), (2, 4), (12, -6), (24, 4), (24, 16))],
            [at((-24, 8), (24, 8), (14, 20), (-14, 20)), at((-2, 4), (-2, -24), (18, 4))],
            [at((0, -26), (7, -7), (26, 0), (7, 7), (0, 26), (-7, 7), (-26, 0), (-7, -7))],
            [at((-24, 18), (-24, -4), (-10, 6), (-10, -4), (4, 6), (12, 6), (12, -24), (22, -24), (22, 18))],
            [at((-3, 22), (0, -4), (6, -4), (5, 22)), at((2, -6), (-22, -2), (-8, -18)),
             at((2, -6), (26, -2), (12, -18)), at((2, -6), (-6, -26), (12, -24))],
        ]
        for shape in shapes[index]:
            pygame.draw.polygon(screen, WHITE, shape)

    def maps_screen(self, screen):
        k = self.k
        screen.blit(self.blurred, (0, 0))
        screen.blit(self.frost, (0, 0))
        side = int(70 * k)
        pygame.draw.rect(screen, (62, 84, 114), (0, 0, side, self.h))
        mouse = pygame.mouse.get_pos()
        for name, row in (("home", 0), ("play", 1), ("quit", 2)):
            rect = pygame.Rect(0, int((30 + row * 80) * k), side, int(64 * k))
            cx, cy = rect.centerx, rect.centery
            r = 18 * k
            if name == "play" or rect.collidepoint(mouse):
                pygame.draw.circle(screen, (24, 30, 42), (cx, cy), int(27 * k))
            if name == "home":
                pygame.draw.polygon(screen, WHITE, [(cx - r, cy), (cx, cy - r), (cx + r, cy)])
                pygame.draw.rect(screen, WHITE, (cx - r * .65, cy, r * 1.3, r * .85))
            elif name == "play":
                pygame.draw.polygon(screen, WHITE, [(cx - r * .45, cy - r * .7), (cx + r * .75, cy),
                                                    (cx - r * .45, cy + r * .7)])
            else:
                pygame.draw.circle(screen, WHITE, (cx, cy), int(r * .8), max(2, int(3 * k)))
                pygame.draw.line(screen, WHITE, (cx, cy - r), (cx, cy), max(2, int(4 * k)))
            if name != "play":
                self.buttons["back" if name == "home" else "quit"] = rect

        left = side + int(30 * k)
        self.text(screen, self.big, "ИГРАТЬ", left, int(18 * k))
        for y in (100, 160):
            pygame.draw.line(screen, (150, 176, 206), (side, int(y * k)), (self.w, int(y * k)), 1)
        self.text(screen, self.mid, "Соревновательный", left, int(114 * k))
        pygame.draw.rect(screen, WHITE, (left, int(154 * k), int(250 * k), int(6 * k)))

        width, gap = int(190 * k), int(18 * k)
        total = len(CARDS) * width + (len(CARDS) - 1) * gap
        start = side + (self.w - side - total) // 2
        tip = ""
        for i, (name, _, ready) in enumerate(CARDS):
            rect = pygame.Rect(start + i * (width + gap), int(215 * k), width, int(280 * k))
            hovered = rect.collidepoint(mouse)
            if hovered and ready:
                rect = rect.move(0, -int(8 * k))
            screen.blit(self.pictures[i], rect.topleft)
            self.emblem(screen, i, rect.centerx, rect.y + int(95 * k))
            self.text(screen, self.mid if ready else self.small, name, rect.centerx, rect.bottom - int(52 * k),
                      WHITE if ready else GRAY, center=True)
            if ready:
                pygame.draw.rect(screen, WHITE, rect, max(3, int(5 * k)))
            else:
                self.text(screen, self.small, "скоро", rect.centerx, rect.bottom - int(26 * k), GRAY, center=True)
                if hovered:
                    tip = "Эта карта ещё не готова"
        if tip:
            box = pygame.Rect(mouse[0] + 14, mouse[1] + 14, int(250 * k), int(40 * k))
            pygame.draw.rect(screen, (14, 16, 22), box)
            self.text(screen, self.small, tip, box.x + 10, box.y + int(9 * k))
        self.text(screen, self.small, "7 на 7  |  закладка бомбы  |  с ботами", left, int(580 * k))
        self.button(screen, "start", "ИСКАТЬ МАТЧ",
                    pygame.Rect(self.w - int(350 * k), int(620 * k), int(310 * k), int(62 * k)), accent=True)

    def open(self):
        self.state, self.search = "main", None

    def back(self):
        """Шаг назад. True, если из главного экрана надо выйти из игры."""
        if self.state == "main":
            return True
        self.state = "maps" if self.state == "search" else "main"
        self.search = None
        return False

    def click(self, pos):
        self.waves.append([pos[0], pos[1], 0.0])
        for dot in self.dust:
            dx, dy = dot[0] - pos[0], dot[1] - pos[1]
            d = math.hypot(dx, dy) or 1
            if d < 220:
                dot[4] += dx / d * (220 - d) * 2
                dot[5] += dy / d * (220 - d) * 2
        for name, rect in self.buttons.items():
            if rect.collidepoint(pos):
                if name == "play":
                    self.state = "maps"
                elif name == "start":
                    self.state, self.search = "search", Matchmaking()
                elif name == "back":
                    self.back()
                elif name == "quit":
                    return "quit"
                self.buttons = {}
                break
        return ""

    def update(self, dt):
        """Возвращает "start", когда все игроки подключились."""
        self.time += dt
        for dot in self.dust:
            dot[0] = (dot[0] + (dot[3] + dot[4]) * dt) % self.w
            dot[1] = (dot[1] - (dot[2] - dot[5]) * dt) % self.h
            dot[4] *= max(0.0, 1 - 3 * dt)
            dot[5] *= max(0.0, 1 - 3 * dt)
        if random.random() < dt * 1.6:
            side = random.choice((-1, 1))
            self.tracers.append([-200 if side > 0 else self.w + 200, random.uniform(0, self.h),
                                 side * random.uniform(1200, 2000), random.uniform(-150, 150)])
        for t in self.tracers:
            t[0] += t[2] * dt
            t[1] += t[3] * dt
        self.tracers = [t for t in self.tracers if -400 < t[0] < self.w + 400]
        for wave in self.waves:
            wave[2] += dt
        self.waves = [wave for wave in self.waves if wave[2] < .5]
        if self.search:
            self.search.update(dt)
            if self.search.ready:
                self.open()
                return "start"
        return ""

    def text(self, screen, font, value, x, y, color=WHITE, center=False):
        label = font.render(value, True, color)
        screen.blit(label, (x - label.get_width() // 2 if center else x, y))

    def button(self, screen, name, label, rect, accent=False):
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        base = (220, 150, 40) if accent else (36, 42, 56)
        if hovered:
            base = tuple(min(255, c + 30) for c in base)
            rect_draw = rect.inflate(10, 4)
        else:
            rect_draw = rect
        pygame.draw.rect(screen, base, rect_draw)
        pygame.draw.rect(screen, GOLD if hovered else (90, 98, 118), rect_draw, 2)
        self.text(screen, self.mid, label, rect.centerx, rect.centery - self.mid.get_height() // 2, center=True)
        self.buttons[name] = rect

    def background(self, screen):
        mx, my = pygame.mouse.get_pos()
        spare_x = max(0, self.world.get_width() - self.w)
        spare_y = max(0, self.world.get_height() - self.h)
        x = spare_x * (.5 + .4 * math.sin(self.time * .07)) + (mx - self.w / 2) * .04
        y = spare_y * (.5 + .4 * math.sin(self.time * .05 + 2)) + (my - self.h / 2) * .04
        screen.fill((10, 12, 20))
        screen.blit(self.world, (-int(max(0, min(spare_x, x))), -int(max(0, min(spare_y, y)))))
        screen.blit(self.veil, (0, 0))
        for tx, ty, vx, vy in self.tracers:
            tail = (tx - vx * .08, ty - vy * .08)
            pygame.draw.line(screen, (180, 110, 40), tail, (tx, ty), 4)
            pygame.draw.line(screen, (255, 235, 170), ((tail[0] + tx) / 2, (tail[1] + ty) / 2), (tx, ty), 2)
        for dx, dy, speed, _, _, _ in self.dust:
            pygame.draw.circle(screen, (255, 190, 90) if speed > 26 else (190, 170, 140), (dx, dy),
                               2 if speed > 26 else 1)
        for wx, wy, age in self.waves:
            pygame.draw.circle(screen, GOLD, (wx, wy), 10 + age * 260, 2)

    def draw(self, screen):
        self.buttons = {}
        if self.state == "maps":
            self.maps_screen(screen)
            return
        self.background(screen)
        k, cx = self.k, self.w // 2
        if self.state == "main":
            left = int(90 * k)
            self.text(screen, self.big, TITLE, left, int(90 * k), GOLD)
            self.text(screen, self.small, "тактический шутер 7 на 7", left + 4, int(170 * k), GRAY)
            for i, (name, label) in enumerate((("play", "ИГРАТЬ"), ("quit", "ВЫХОД"))):
                rect = pygame.Rect(left, int((270 + i * 84) * k), int(320 * k), int(66 * k))
                self.button(screen, name, label, rect, accent=name == "play")
            self.soldier(screen, int(self.w * .72), int(self.h * .55))
        else:
            self.lobby(screen)

    def soldier(self, screen, x, y):
        mx, my = pygame.mouse.get_pos()
        size = int(110 * self.k)
        small = pygame.Surface((64, 64), pygame.SRCALPHA)
        draw_soldier(small, LOOKS["CT"][0], "M4A4", 32, 32, math.atan2(my - y, mx - x))
        big = pygame.transform.scale(small, (size * 4, size * 4))
        for radius in (int(size * 1.5), int(size * 1.8)):
            pygame.draw.circle(screen, (90, 80, 60), (x, y), radius + int(math.sin(self.time * 2) * 4), 2)
        screen.blit(big, big.get_rect(center=(x, y)))

    def lobby(self, screen):
        k, cx, search = self.k, self.w // 2, self.search
        full = search.connected >= search.PLAYERS
        dots = "." * (int(self.time * 2) % 4)
        self.text(screen, self.big, "МАТЧ НАЙДЕН" if full else "ПОИСК ИГРОКОВ" + dots, cx, int(50 * k),
                  GREEN if full else GOLD, center=True)
        self.text(screen, self.mid, f"{search.connected} / {search.PLAYERS}   |   {search.elapsed:.0f} с",
                  cx, int(132 * k), center=True)
        for i in range(search.PLAYERS):
            column, row = i // 7, i % 7
            rect = pygame.Rect(cx - int(420 * k) + column * int(440 * k), int((190 + row * 58) * k),
                               int(400 * k), int(48 * k))
            joined = i < search.connected
            pygame.draw.rect(screen, (30, 40, 54) if joined else (22, 24, 32), rect)
            pygame.draw.rect(screen, GREEN if joined else (60, 64, 76), rect, 2)
            y = rect.centery - self.small.get_height() // 2
            if joined:
                self.text(screen, self.small, search.names[i], rect.x + 16, y, GOLD if i == 0 else WHITE)
                self.text(screen, self.small, f"{search.pings[i]} мс", rect.right - int(70 * k), y, GRAY)
            else:
                angle = self.time * 5 + i
                spot = (rect.x + 28 + math.cos(angle) * 9, rect.centery + math.sin(angle) * 9)
                pygame.draw.circle(screen, GRAY, spot, 4)
                self.text(screen, self.small, "ожидание", rect.x + 52, y, GRAY)
        self.button(screen, "back", "ОТМЕНА", pygame.Rect(cx - int(120 * k), int(630 * k), int(240 * k), int(56 * k)))
