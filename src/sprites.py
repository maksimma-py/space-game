from contextlib import suppress
from math import inf
from pathlib import Path
from random import choice, randint, random

import pygame
from pygame.sprite import Group

from .config import DISPLAY_SIZE, GAME_OVER
from .helper import get_from_static

pygame.mixer.init()

RectField = int | float | tuple[int | float, int | float]

universum = pygame.sprite.LayeredUpdates()
meteors: Group["Meteor"] = pygame.sprite.Group()


def get_random_tl_screen_coords(surface: pygame.Surface) -> pygame.Vector2:
    return pygame.Vector2([
        randint(0, round(n)) for n in DISPLAY_SIZE - surface.size
    ])


class RandomStar(pygame.sprite.Sprite):
    _layer = -inf
    POSSIBLE_STAR: tuple[str, ...] = tuple(
        path.absolute().as_posix() for path in Path("static/stars").iterdir()
    )

    def __init__(self, *groups: pygame.sprite.AbstractGroup) -> None:
        super().__init__(*groups)
        image = get_from_static(choice(self.POSSIBLE_STAR))

        rect = image.get_frect(topleft=get_random_tl_screen_coords(image))

        self.image = image
        self.rect = rect


class Player(pygame.sprite.Sprite):
    _layer = 0
    kill_counts: dict["Player", int] = {}  # noqa: RUF012

    music_sound = pygame.mixer.Sound(Path("static", "music.mp3"))
    music_sound.set_volume(0.1)
    death_sound = pygame.mixer.Sound(Path("static", "death.mp3"))

    def __init__(
        self,
        filename: str,
        speed: float,
        shoot_cooldown: int,
        *groups: pygame.sprite.AbstractGroup,
    ) -> None:
        super().__init__(*groups)
        self._image = get_from_static(filename)
        self._rect = self._image.get_frect(center=DISPLAY_SIZE / 2)

        self.speed = speed
        self.direction = pygame.Vector2()
        self.kill_counts[self] = 0

        self.last_shoot_time = 0
        self.shoot_cooldown = shoot_cooldown

        self.current_angle = 0
        self.target_angle = 0

        self.image = self._image
        self.rect = self._rect

        self.music_sound.play(-1)

    def update(self, dt: float) -> None:
        self.move(dt)
        self.clamp_in_display()

        if self.pressed_space_after_timeout():
            bullet = Bullet(150, *self.groups(), midbottom=self._rect.midtop)
            bullet.parent = self
            self.last_shoot_time = pygame.time.get_ticks()

        if self.collided_meteors():
            pygame.event.post(pygame.event.Event(GAME_OVER))

        self.image = self.lerped_and_tilted()
        self.rect = self._rect

    def move(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        self.direction.x = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (
            keys[pygame.K_LEFT] or keys[pygame.K_a]
        )
        self.direction.y = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (
            keys[pygame.K_UP] or keys[pygame.K_w]
        )
        with suppress(ValueError):
            self.direction.normalize_ip()

        self._rect.center += self.direction * self.speed * dt

    def clamp_in_display(self) -> None:
        self._rect.left = max(self._rect.left, 0)
        self._rect.right = min(self._rect.right, DISPLAY_SIZE.x)
        self._rect.top = max(self._rect.top, 0)
        self._rect.bottom = min(self._rect.bottom, DISPLAY_SIZE.y)

    def pressed_space_after_timeout(self) -> bool:
        pressed_keys = pygame.key.get_just_pressed()
        return (
            pressed_keys[pygame.K_SPACE]
            and pygame.time.get_ticks() - self.last_shoot_time
            >= self.shoot_cooldown
        )

    def collided_meteors(self) -> list["Meteor"]:
        return pygame.sprite.spritecollide(self, meteors, dokill=True)

    def lerped_and_tilted(self) -> pygame.Surface:
        self.target_angle = self.direction.x * -20
        self.current_angle = pygame.math.lerp(
            self.current_angle, self.target_angle, 0.3
        )
        if abs(self.current_angle) > 1:
            return pygame.transform.rotozoom(
                self._image, self.current_angle, 1
            )
        return self._image


class Bullet(pygame.sprite.Sprite):
    _layer = -2
    parent: Player
    shoot_sound = pygame.mixer.Sound(Path("static", "shoot.mp3"))
    strike_sound = pygame.mixer.Sound(Path("static", "strike.mp3"))

    def __init__(
        self,
        speed: float,
        *groups: pygame.sprite.AbstractGroup,
        **rect_fields: RectField,
    ) -> None:
        super().__init__(*groups)

        self._image = get_from_static("bullet.png")
        self._rect = self._image.get_frect(**rect_fields)
        self.speed = speed

        self.image = self._image
        self.rect = self._rect

        self.shoot_sound.play()

    def update(self, dt: float) -> None:
        self._rect.y -= self.speed * dt

        if self.is_out_of_display():
            self.kill()
        for meteor in self.collided_meteors():
            if meteor.rect is None:
                msg = "Strange behavior"
                raise ValueError(msg)

            self.parent.kill_counts[self.parent] += 1
            Explosion(10, universum, center=meteor.rect.center)
            self.strike_sound.play()
            self.kill()
            break

        self.image = self._image
        self.rect = self._rect

    def is_out_of_display(self) -> bool:
        return self._rect.bottom <= 0

    def collided_meteors(self) -> list["Meteor"]:
        return pygame.sprite.spritecollide(self, meteors, dokill=True)


class Meteor(pygame.sprite.Sprite):
    _layer = -1

    def __init__(
        self,
        speed: float,
        rotational_speed: float,
        change_direction_timeout: int,
        change_direction_weight: float,
        *groups: pygame.sprite.AbstractGroup,
    ) -> None:
        super().__init__(*groups)

        self._image = get_from_static("meteor.png")
        self._rect = self._image.get_frect(
            bottomleft=(get_random_tl_screen_coords(self._image).x, 0)
        )
        self.speed = speed
        self.velocity = pygame.Vector2(0, 1)
        self.target_velocity = pygame.Vector2(0, 1)

        self.angle = 0
        self.rotational_speed = rotational_speed

        self.last_change_direction = 0
        self.change_direction_timeout = change_direction_timeout
        self.change_direction_weight = change_direction_weight

        self.image = self._image
        self.rect = self._rect

    def update(self, dt: float) -> None:
        if self.is_out_of_display():
            self.kill()

        if self.last_change_time_is_out():
            self.target_velocity.x = (random() - 0.5) * 1.2
            self.last_change_direction = pygame.time.get_ticks()

        self.velocity.x = pygame.math.smoothstep(
            self.velocity.x,
            self.target_velocity.x,
            self.change_direction_weight,
        )

        self._rect.center += self.velocity * self.speed * dt

        self.image = pygame.transform.rotozoom(self._image, self.angle, 1)
        self.rect = self._rect

        self.angle += self.rotational_speed

    def is_out_of_display(self) -> bool:
        return self._rect.top >= DISPLAY_SIZE.y

    def last_change_time_is_out(self) -> bool:
        return (
            pygame.time.get_ticks() - self.last_change_direction
            >= self.change_direction_timeout
        )


class Explosion(pygame.sprite.Sprite):
    FRAMES = tuple(
        get_from_static(pathname)
        for pathname in sorted(
            path.absolute().as_posix()
            for path in Path("static/explosion").iterdir()
        )
    )

    def __init__(
        self,
        fps: int,
        *groups: pygame.sprite.AbstractGroup,
        **rect_fields: RectField,
    ) -> None:
        super().__init__(*groups)

        self.frames_iter = iter(self.FRAMES)
        self._image = next(self.frames_iter)
        self._rect = self._image.get_frect(**rect_fields)

        self.fps = fps
        self.last_tick = pygame.time.get_ticks()
        self.timeout = 1000 / fps

        self.image = self._image
        self.rect = self._rect

    def update(self, dt: float) -> None:  # noqa: ARG002
        if pygame.time.get_ticks() - self.last_tick >= self.timeout:
            try:
                self._image = next(self.frames_iter)
                self.last_tick = pygame.time.get_ticks()
            except StopIteration:
                self.kill()

        self.image = self._image
        self.rect = self._rect
