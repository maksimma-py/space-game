from pathlib import Path

import pygame

from .config import DISPLAY_SIZE, display_surface
from .sprites import Player

pygame.font.init()
font = pygame.font.Font(Path("static", "pixel-font.ttf"))
font.align = pygame.FONT_RIGHT


def render() -> None:
    text_info = f"{pygame.time.get_ticks() / 1000:.2f}s\nKills: {", ".join(map(str, Player.kill_counts.values()))}"
    text_surface = font.render(text_info, antialias=False, color="white")

    text_rect = text_surface.get_frect(topright=(DISPLAY_SIZE.x - 20, 20))

    text_time_rect = text_rect.copy().inflate(5, 0)
    pygame.draw.rect(
        display_surface, "gray10", text_time_rect, border_radius=3
    )

    display_surface.blit(text_surface, text_rect)
