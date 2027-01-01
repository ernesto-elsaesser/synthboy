#!/usr/bin/env python3
import math
import ctypes

from pysdl import *

import dsl


BLOCK_SIZE = 256

OP_PLAY = 1
OP_SHIFT = 2
OP_QUIT = 3

KEY_MAP = {
    SDL_SCANCODE_POWER: (OP_QUIT, ),
    SDL_SCANCODE_ESCAPE: (OP_QUIT, ),

    SDL_SCANCODE_1: (OP_PLAY, 1),
    SDL_SCANCODE_2: (OP_PLAY, 2),
    SDL_SCANCODE_3: (OP_PLAY, 3),
    SDL_SCANCODE_4: (OP_PLAY, 4),
    SDL_SCANCODE_5: (OP_PLAY, 5),
    SDL_SCANCODE_6: (OP_PLAY, 6),
    SDL_SCANCODE_7: (OP_PLAY, 7),

    SDL_SCANCODE_SPACE: (OP_PLAY, 1),  # SELECT
    SDL_SCANCODE_RETURN: (OP_PLAY, 2),  # START
    SDL_SCANCODE_B: (OP_PLAY, 3),
    SDL_SCANCODE_A: (OP_PLAY, 4),
    SDL_SCANCODE_X: (OP_PLAY, 5),
    SDL_SCANCODE_Y: (OP_PLAY, 6),
    SDL_SCANCODE_H: (OP_PLAY, 7),

    SDL_SCANCODE_UP: (OP_SHIFT, 12),
    SDL_SCANCODE_DOWN: (OP_SHIFT, -12),
    SDL_SCANCODE_LEFT: (OP_SHIFT, -1),
    SDL_SCANCODE_RIGHT: (OP_SHIFT, 1),
}



SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO)

window = SDL_CreateWindow(b"Piano", 0, 0, 640, 480, SDL_WINDOW_SHOWN)

wsurf = SDL_GetWindowSurface(window)
ww = wsurf.contents.w
wh = wsurf.contents.h
wrect = SDL_Rect(0, 0, ww, wh)


def hcenter(surf, y):
    w = surf.contents.w
    h = surf.contents.h
    x = (ww // 2) - (w // 2)
    return SDL_Rect(x ,y, w, h)


synth = dsl.Synth("major", 0.5)


def audio_callback(userdata, stream, length):
    count = length // 4
    samples = synth.get_samples(count)
    out_ptr = ctypes.cast(stream, ctypes.POINTER(ctypes.c_float))
    for n, sample in enumerate(samples):
        out_ptr[n] = samples


desired = SDL_AudioSpec(dsl.SAMPLE_RATE, AUDIO_F32SYS, 1, BLOCK_SIZE)
callback_func = SDL_AudioCallback(audio_callback)
desired.callback = callback_func
devid = SDL_OpenAudioDevice(None, 0, desired, None, 0)
SDL_PauseAudioDevice(devid, 0)

black = SDL_MapRGB(wsurf.contents.format, 0, 0, 0)
white = SDL_MapRGB(wsurf.contents.format, 255, 255, 255)
blue = SDL_MapRGB(wsurf.contents.format, 80, 160, 255)

event = SDL_Event()

running = True

while running:
    while SDL_PollEvent(ctypes.byref(event)) != 0:

        if event.type == SDL_QUIT:
            running = False

        elif event.type == SDL_KEYDOWN:
            op = KEY_MAP.get(event.key.keysym.scancode)
            if op is None:
                continue

            if op[0] == OP_QUIT:
                running = False
            elif op[0] == OP_SHIFT:
                synth.shift = op[1]
            elif op[0] == OP_PLAY:
                degree = op[1]
                synth.note_on(degree, 1.0)

        elif event.type == SDL_KEYUP:
            op = KEY_MAP.get(event.key.keysym.scancode)
            if op is None:
                continue

            if op[0] == OP_SHIFT:
                synth.shift = 0
            elif op[0] == OP_PLAY:
                degree = op[1]
                synth.note_off(degree)

    SDL_FillRect(wsurf, wrect, black)
    for degree in range(1, 8):
        color = blue if synth.played[degree] else white
        rect = SDL_Rect(60 + degree * 60, 220, 40, 40)
        SDL_FillRect(wsurf, rect, color)

    SDL_UpdateWindowSurface(window)

    SDL_Delay(10)

SDL_CloseAudioDevice(devid)
SDL_DestroyWindow(window)
SDL_Quit()
