#!/usr/bin/env python3
import ctypes

from sdl3 import *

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

window = SDL_CreateWindow(b"Piano", 640, 480, 0)

wsurf = SDL_GetWindowSurface(window)
ww = wsurf.contents.w
wh = wsurf.contents.h
wrect = SDL_Rect(0, 0, ww, wh)

synth = dsl.Synth("major", 16000, 0.5)

spec = SDL_AudioSpec(SDL_AUDIO_F32, 1, synth.sample_rate)


def _audio_stream_callback(userdata, stream, additional_amount, total_amount):
    pass


audio_callback = SDL_AudioStreamCallback(_audio_stream_callback)
stream = SDL_OpenAudioDeviceStream(
    SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK,
    ctypes.byref(spec),
    audio_callback,
    None,
)

devid = SDL_GetAudioStreamDevice(stream)
SDL_ResumeAudioDevice(devid)

fmt_details = SDL_GetPixelFormatDetails(wsurf.contents.format)
black = SDL_MapRGB(fmt_details, None, 0, 0, 0)
white = SDL_MapRGB(fmt_details, None, 255, 255, 255)
blue = SDL_MapRGB(fmt_details, None, 80, 160, 255)

audio_buf = (ctypes.c_float * BLOCK_SIZE)()
target_queued_bytes = BLOCK_SIZE * ctypes.sizeof(ctypes.c_float) * 4

event = SDL_Event()

running = True

while running:
    while SDL_PollEvent(ctypes.byref(event)) != 0:

        if event.type == SDL_EVENT_QUIT:
            running = False

        elif event.type == SDL_EVENT_KEY_DOWN:
            op = KEY_MAP.get(event.key.scancode)
            if op is None:
                continue
            if event.key.repeat:
                continue

            if op[0] == OP_QUIT:
                running = False
            elif op[0] == OP_SHIFT:
                synth.shift += op[1]
            elif op[0] == OP_PLAY:
                degree = op[1]
                synth.note_on(degree, 1.0)

        elif event.type == SDL_EVENT_KEY_UP:
            op = KEY_MAP.get(event.key.scancode)
            if op is None:
                continue

            if op[0] == OP_SHIFT:
                synth.shift -= op[1]
            elif op[0] == OP_PLAY:
                degree = op[1]
                synth.note_off(degree)

    queued = SDL_GetAudioStreamQueued(stream)
    if 0 <= queued < target_queued_bytes:
        for i in range(BLOCK_SIZE):
            audio_buf[i] = synth.sample()
        SDL_PutAudioStreamData(stream, audio_buf, BLOCK_SIZE * ctypes.sizeof(ctypes.c_float))

    SDL_FillSurfaceRect(wsurf, ctypes.byref(wrect), black)
    for degree in range(1, 8):
        color = blue if synth.playing[degree] else white
        rect = SDL_Rect(60 + degree * 60, 220, 40, 40)
        SDL_FillSurfaceRect(wsurf, ctypes.byref(rect), color)

    SDL_UpdateWindowSurface(window)

    SDL_Delay(10)

SDL_DestroyAudioStream(stream)
SDL_DestroyWindow(window)
SDL_Quit()

