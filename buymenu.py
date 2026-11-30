"""Отрисовка меню закупки и обработка ввода."""
import pygame

from shop import CATEGORIES
from weapon_art import sprite

WHITE, GRAY, GOLD, GREEN = (240, 240, 240), (120, 120, 125), (235, 185, 70), (120, 210, 120)


class BuyMenu:
    def __init__(self):
        self.open = False
        self.cat = 0
        self.message = ""
        self.hover = None
        self.tabs, self.rows = [], []
        self.font = pygame.font.SysFont("arial", 19)

    def handle(self, event, inv):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                step = 1 if event.key == pygame.K_RIGHT else -1
                self.cat = (self.cat + step) % len(CATEGORIES)
                self.hover = None
            elif pygame.K_1 <= event.key <= pygame.K_9:
                index = event.key - pygame.K_1
                items = inv.items(CATEGORIES[self.cat])
                if index < len(items):
                    self.hover = items[index]
                    self.message = inv.buy(items[index])
        elif event.type == pygame.MOUSEMOTION:
            for rect, item in self.rows:
                if rect.collidepoint(event.pos):
                    self.hover = item
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, rect in enumerate(self.tabs):
                if rect.collidepoint(event.pos):
                    self.cat, self.hover = i, None
                    return
            for rect, item in self.rows:
                if rect.collidepoint(event.pos):
                    self.message = inv.buy(item)
                    return

    def text(self, screen, value, pos, color=WHITE):
        screen.blit(self.font.render(value, True, color), pos)

    def draw(self, screen, inv):
        panel = pygame.Rect(40, 40, screen.get_width() - 80, screen.get_height() - 110)
        pygame.draw.rect(screen, (24, 26, 32), panel)
        pygame.draw.rect(screen, GOLD, panel, 2)
        self.text(screen, f"МЕНЮ ЗАКУПКИ   ${inv.money}", (60, 55), GOLD)

        self.tabs = []
        for i, name in enumerate(CATEGORIES):
            rect = pygame.Rect(60 + i * 148, 90, 142, 32)
            pygame.draw.rect(screen, (90, 70, 30) if i == self.cat else (50, 52, 60), rect)
            self.text(screen, name, (rect.x + 10, rect.y + 5))
            self.tabs.append(rect)

        self.rows = []
        for n, item in enumerate(inv.items(CATEGORIES[self.cat])):
            rect = pygame.Rect(60, 140 + n * 34, 400, 30)
            pygame.draw.rect(screen, (55, 60, 72) if item == self.hover else (36, 38, 46), rect)
            color = GRAY if inv.refusal(item) else WHITE
            key = f"{n + 1}. " if n < 9 else "    "
            self.text(screen, key + item.name, (70, rect.y + 4), color)
            self.text(screen, f"${inv.cost(item)}", (390, rect.y + 4), color)
            self.rows.append((rect, item))

        item = self.hover
        if item:
            lines = [item.name, f"Цена: ${item.price}"]
            if item.mag:
                damage = f"{item.damage} x {item.pellets} дробин" if item.pellets > 1 else str(item.damage)
                lines += [f"Урон: {damage}", f"Пробитие брони: {item.pen}%",
                          f"Скорострельность: {item.rpm} в минуту", f"Магазин: {item.mag}",
                          f"Перезарядка: {item.reload} с", f"Награда за убийство: ${item.reward}"]
            else:
                lines.append(item.info)
            picture = sprite(item.name, 2.0)
            if picture:
                screen.blit(picture, (500, 400))
            for n, line in enumerate(lines):
                self.text(screen, line, (500, 145 + n * 30), GOLD if n == 0 else WHITE)

        self.text(screen, self.message, (60, panel.bottom - 60), GREEN)
        self.text(screen, "Мышь или 1-9 - купить, стрелки - разделы, F1 - деньги (тренировка), B - закрыть",
                  (60, panel.bottom - 32), GRAY)
