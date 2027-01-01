#!/usr/bin/env python3
import threading

import numpy as np
import pygame
import sounddevice as sd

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
}


synth = dsl.Synth("major", 16000, 0.2)
synth_lock = threading.Lock()


def audio_callback(outdata, frames, time, status):
    if status:
        print(status)
    with synth_lock:
        for i in range(frames):
            outdata[i, 0] = synth.sample()
    np.clip(outdata, -1.0, 1.0, out=outdata)


pygame.init()
pygame.joystick.init()

screen = pygame.display.set_mode((640, 480))

clock = pygame.time.Clock()

stream = sd.OutputStream(
    samplerate=synth.sample_rate,
    channels=1,
    dtype="float32",
    blocksize=BLOCK_SIZE,
    callback=audio_callback,
)
stream.start()

running = True
try:
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                degree = KEY_MAP.get(event.key)
                if degree:
                    with synth_lock:
                        synth.note_on(degree)
            elif event.type == pygame.KEYUP:
                degree = KEY_MAP.get(event.key)
                if degree:
                    with synth_lock:
                        synth.note_off(degree)
            elif event.type == pygame.JOYBUTTONDOWN:
                degree = JOY_BUTTON_MAP.get(event.button)
                if degree:
                    with synth_lock:
                        synth.note_on(degree)
            elif event.type == pygame.JOYBUTTONUP:
                degree = JOY_BUTTON_MAP.get(event.button)
                if degree:
                    with synth_lock:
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
                with synth_lock:
                    synth.shift = shift

        with synth_lock:
            playing = list(synth.playing)

        screen.fill(BLACK)
        for degree in range(1, 8):
            color = BLUE if playing[degree] else WHITE
            rect = pygame.Rect(60 + degree * 60, 220, 40, 40)
            pygame.draw.rect(screen, color, rect)

        pygame.display.flip()
        clock.tick(100)
finally:
    stream.stop()
    stream.close()
    pygame.quit()

