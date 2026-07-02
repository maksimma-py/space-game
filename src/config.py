import pygame

from src.helper import get_from_static

DISPLAY_SIZE = pygame.Vector2(400, 200)
display_surface = pygame.display.set_mode(
    DISPLAY_SIZE, pygame.SCALED | pygame.FULLSCREEN
)
pygame.display.set_caption("Space game!")
pygame.display.set_icon(get_from_static("icon.png"))

METEOR_EVENT = pygame.event.custom_type()
GAME_OVER = pygame.event.custom_type()
