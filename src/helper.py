from functools import cache
from pathlib import Path

import pygame


@cache
def get_from_static(file: str) -> pygame.Surface:
    return pygame.image.load(Path("static", file)).convert_alpha()
