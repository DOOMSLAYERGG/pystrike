"""Модельки гранат и их эффекты."""
import math
import random

import pygame

from grenades import DECOY, FIRE_KINDS, FLASH, HE, INCENDIARY, MOLOTOV, SMOKE

DARK, METAL = (30, 30, 30), (175, 180, 185)


def model(kind):
    """Спрайт 24x32."""
    s = pygame.Surface((24, 32), pygame.SRCALPHA)
    if kind == HE:
        pygame.draw.circle(s, (84, 105, 55), (12, 20), 10)
        pygame.draw.circle(s, (130, 150, 90), (9, 17), 3)
        pygame.draw.line(s, (55, 70, 35), (3, 20), (21, 20), 2)
    elif kind == MOLOTOV:
        pygame.draw.rect(s, (110, 70, 30), (6, 13, 12, 18), border_radius=4)
        pygame.draw.rect(s, (110, 70, 30), (9, 8, 6, 7))
        pygame.draw.rect(s, (225, 205, 160), (7, 19, 10, 6))
        pygame.draw.circle(s, (255, 130, 20), (12, 6), 5)
        pygame.draw.circle(s, (255, 230, 90), (12, 7), 2)
        return s
    else:
        body = {FLASH: METAL, SMOKE: (110, 125, 115), INCENDIARY: (165, 55, 40),
                DECOY: (80, 75, 105)}[kind]
        stripe = {FLASH: (60, 110, 200), SMOKE: (225, 225, 225), INCENDIARY: (240, 180, 40),
                  DECOY: (190, 190, 90)}[kind]
        pygame.draw.rect(s, body, (6, 10, 12, 21), border_radius=3)
        pygame.draw.rect(s, stripe, (6, 17, 12, 4))
        if kind == FLASH:
            for y in (13, 24, 28):
                for x in (9, 15):
                    pygame.draw.circle(s, DARK, (x, y), 1)
    pygame.draw.rect(s, (90, 90, 90), (9, 6, 6, 5))
    pygame.draw.line(s, METAL, (13, 7), (20, 15), 2)
    pygame.draw.circle(s, (220, 190, 80), (7, 6), 3, 1)
    return s


class GrenadeArt:
    def __init__(self, size):
        self.models = {k: model(k) for k in (HE, FLASH, SMOKE, MOLOTOV, INCENDIARY, DECOY)}
        self.layer = pygame.Surface(size, pygame.SRCALPHA)
        self.booms = []

    def handle(self, events, fx):
        for name, x, y in events:
            if name == "boom":
                self.booms.append([x, y, 0.0, (255, 170, 60)])
                fx.burst((x, y), (255, 190, 80), 25, 0)
                fx.burst((x, y), (255, 120, 40), 25, math.pi)
                fx.shake = 9
            elif name == "flash":
                self.booms.append([x, y, 0.0, (255, 255, 255)])
            elif name == "fake_shot":
                fx.flashes.append([x, y, random.uniform(0, math.tau), .05])

    def draw_ground(self, screen, world, cam_x, cam_y):
        for a in world.areas:
            if a.kind in FIRE_KINDS:
                k = a.radius / 85
                for bx, by, r in a.blobs:
                    pos = (a.x - cam_x + bx * k, a.y - cam_y + by * k)
                    flick = r * random.uniform(.7, 1.25)
                    pygame.draw.circle(screen, (215, 70, 20), pos, flick)
                    pygame.draw.circle(screen, (255, 165, 30), pos, flick * .6)
                    pygame.draw.circle(screen, (255, 235, 120), pos, flick * .25)
            elif a.kind == DECOY:
                s = self.models[DECOY]
                screen.blit(s, s.get_rect(center=(a.x - cam_x, a.y - cam_y)))

    def draw_air(self, screen, world, cam_x, cam_y, dt):
        for g in world.flying:
            x, y = g.x - cam_x, g.y - cam_y
            pygame.draw.circle(screen, (20, 18, 15), (x, y), max(3, 7 - g.z * .04))
            s = pygame.transform.rotozoom(self.models[g.kind], g.spin, .75 + g.z * .006)
            screen.blit(s, s.get_rect(center=(x, y - g.z * .5)))

        if not self.booms and not any(a.kind == SMOKE for a in world.areas):
            return
        self.layer.fill((0, 0, 0, 0))
        for a in world.areas:
            if a.kind == SMOKE:
                k = a.radius / 100
                for i, (bx, by, r) in enumerate(a.blobs):
                    wobble = math.sin(a.age * 1.3 + i) * 5
                    shade = 150 + i * 2
                    pos = (a.x - cam_x + bx * k + wobble, a.y - cam_y + by * k - wobble)
                    pygame.draw.circle(self.layer, (shade, shade, shade + 6, 165), pos, r * k)
        for b in self.booms:
            b[2] += dt
            t = b[2] / .35
            if t < 1:
                alpha = int(230 * (1 - t))
                pos = (b[0] - cam_x, b[1] - cam_y)
                pygame.draw.circle(self.layer, (*b[3], alpha // 2), pos, 20 + 130 * t)
                pygame.draw.circle(self.layer, (*b[3], alpha), pos, 20 + 150 * t, 5)
        self.booms = [b for b in self.booms if b[2] < .35]
        screen.blit(self.layer, (0, 0))
