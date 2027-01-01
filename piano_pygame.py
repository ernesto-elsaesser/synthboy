#!/usr/bin/env python3
import array

import pygame

import dsl


BLOCK_SIZE = 256

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BLUE = (80, 160, 255)

KEY_MAP = {
    pygame.K_1: 1,
    pygame.K_2: 2,
    pygame.K_3: 3,
    pygame.K_4: 4,
    pygame.K_5: 5,
    pygame.K_6: 6,
    pygame.K_7: 7,
    pygame.K_SPACE: 1,   # SELECT
    pygame.K_RETURN: 2,  # START
    pygame.K_b: 3,
    pygame.K_a: 4,
    pygame.K_x: 5,
    pygame.K_y: 6,
    pygame.K_h: 7,
}

JOY_BUTTON_MAP = {
    0: 4,  # A
    1: 3,  # B
    2: 5,  # X
    3: 6,  # Y
    6: 1,  # SELECT / Back
    7: 2,  # START / Menu
}


synth = dsl.Synth("major", 16000, 0.2)


def render_block():
    pcm = array.array("h")
    for _ in range(BLOCK_SIZE):
        sample = synth.sample()
        sample = min(-1.0, max(1.0, sample))
        pcm.append(int(sample * 32767))
    pcm_bytes = pcm.tobytes()
    return pygame.mixer.Sound(buffer=pcm_bytes)


pygame.init()
pygame.mixer.init(frequency=synth.sample_rate, size=-16, channels=1, buffer=BLOCK_SIZE)
pygame.joystick.init()

joysticks = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]
for joy in joysticks:
    joy.init()

screen = pygame.display.set_mode((640, 480))

channel = pygame.mixer.Channel(0)
clock = pygame.time.Clock()

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            degree = KEY_MAP.get(event.key)
            if degree:
                synth.note_on(degree)
        elif event.type == pygame.KEYUP:
            degree = KEY_MAP.get(event.key)
            if degree:
                synth.note_off(degree)
        elif event.type == pygame.JOYBUTTONDOWN:
            degree = JOY_BUTTON_MAP.get(event.button)
            if degree:
                synth.note_on(degree)
        elif event.type == pygame.JOYBUTTONUP:
            degree = JOY_BUTTON_MAP.get(event.button)
            if degree:
                synth.note_off(degree)
        elif event.type == pygame.JOYHATMOTION:
            hx, hy = event.value
            shift = 0
            if hy == 1:
                shift += 12
            elif hy == -1:
                shift -= 12
            if hx == -1:
                shift -= 1
            elif hx == 1:
                shift += 1
            synth.shift = shift

    if channel.get_sound() is None:
        sound = render_block()
        channel.play(sound)

    if channel.get_queue() is None:
        sound = render_block()
        channel.queue(sound)

    screen.fill(BLACK)
    for degree in range(1, 8):
        color = BLUE if synth.playing[degree] else WHITE
        rect = pygame.Rect(60 + degree * 60, 220, 40, 40)
        pygame.draw.rect(screen, color, rect)

    pygame.display.flip()
    clock.tick(100)

pygame.mixer.quit()
pygame.quit()

