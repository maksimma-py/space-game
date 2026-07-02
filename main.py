from random import randint, random

import pygame

from src import ui
from src.config import GAME_OVER, METEOR_EVENT, display_surface
from src.sprites import Meteor, Player, RandomStar, meteors, universum

pygame.init()

universum.add(*(RandomStar() for _ in range(15)))
Player("ship.png", 100, 500, universum)

pygame.time.set_timer(METEOR_EVENT, 500)

running = True
clock = pygame.Clock()
while running:
    dt = clock.tick(60) / 1000
    display_surface.fill("black")

    for event in pygame.event.get():
        if event.type == pygame.QUIT or pygame.key.get_pressed()[pygame.K_q]:
            running = False
        if event.type == METEOR_EVENT:
            Meteor(
                125,
                randint(-5, 5) / 2,
                randint(150, 750),
                random() * 0.4 + 0.2,
                universum,
                meteors,
            )
        if event.type == GAME_OVER:
            universum.empty()
            pygame.display.flip()
            pygame.mixer.stop()
            Player.death_sound.play()
            pygame.time.delay(int(Player.death_sound.get_length() * 1000))
            running = False

    if running:
        universum.update(dt)
        universum.draw(display_surface)
        ui.render()

    pygame.display.flip()

pygame.quit()
