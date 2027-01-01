#!/usr/bin/env python3
import math
import ctypes


SAMPLE_RATE = 16000
BLOCK_SIZE = 256
MASTER_VOL = 0.5

# frequency detune, LFO frequency, LFO depth
UNISON = [
    # (1.01, 5.2, 0.001),
    (1.0, 5, 0.001),
    # (0.99, 5.4, 0.001),
]

LFO_UPDATE_INTERVAL = 16

ATTACK_TIME = 0.05
RELEASE_TIME = 0.1
LPF_ALPHA = 0.3  # ~1200 Hz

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

    #SDL_SCANCODE_L: (OP_SHIFT, -12), # L1
    #SDL_SCANCODE_R: (OP_SHIFT, 12), # R1
    #SDL_SCANCODE_M: (OP_SHIFT, -1), # L2
    #SDL_SCANCODE_S: (OP_SHIFT, 1), # R2
}

MAJOR_SCALE = [None, 0, 2, 4, 5, 7, 9, 11]

ENV_OFF = 0
ENV_ATTACK = 1
ENV_SUSTAIN = 2
ENV_RELEASE = 3

TWOPI = 2.0 * math.pi


class Oscillator:

    def __init__(self, frequency: float, lfo_frequency: float, lfo_depth: float):

        self.phase = 0.0
        self.phase_delta = TWOPI * frequency / SAMPLE_RATE

        self.lfo_phase = 0.0
        self.lfo_level = 0.0
        self.lfo_delta = TWOPI * lfo_frequency / SAMPLE_RATE
        self.lfo_depth = lfo_depth

    def lfo_step(self, frame_count: int):

        self.lfo_level = 1.0 + self.lfo_depth * math.sin(self.lfo_phase)
        self.lfo_phase = (self.lfo_phase + self.lfo_delta * frame_count) % TWOPI

    def sample(self) -> float:

        phase = self.phase
        sample = math.sin(phase / TWOPI)
        mod_delta = self.phase_delta * self.lfo_level
        self.phase = (phase + mod_delta) % TWOPI
        return sample


class ADSREnvelope:

    def __init__(self, pitch: int):

        frequency = 440.0 * 2 ** (pitch / 12)
        self.oscs = [Oscillator(frequency * fd, lf, ld)
                     for fd, lf, ld in UNISON]

        self.state = ENV_OFF
        self.sustain_volume = 0.0
        self.level = 0.0

    def attack(self, volume: float):

        self.sustain_volume = volume
        self.state = ENV_ATTACK

    def release(self):

        self.state = ENV_RELEASE

    def add_frames(self, buffer, count: int) -> bool:

        state = self.state
        level = self.level

        if state == ENV_OFF:
            return True

        oscs = self.oscs
        sustain_volume = self.sustain_volume

        attack_delta = 1 / (ATTACK_TIME * SAMPLE_RATE)
        release_delta = 1 / (RELEASE_TIME * SAMPLE_RATE)
        norm_factor = 1  / len(self.oscs)

        for n in range(count):

            if state == ENV_ATTACK:
                level += attack_delta
                if level >= sustain_volume:
                    level = sustain_volume
                    state = ENV_SUSTAIN

            elif state == ENV_RELEASE:
                level -= release_delta
                if level <= 0.0:
                    self.level = 0.0
                    self.state = ENV_OFF
                    return True

            sample = 0.0
            for osc in oscs:
                sample += osc.sample()

            buffer[n] += sample * level * norm_factor

            if n % LFO_UPDATE_INTERVAL == 0:
                for osc in oscs:
                    osc.lfo_step(LFO_UPDATE_INTERVAL)

        self.state = state
        self.level = level

        return False


class Synth:

    def __init__(self, scale: list[int]):

        self.scale = scale
        self.shift = 0
        self.lpf_state = 0.0
        self.envelopes: dict[int, ADSREnvelope] = {}

    def note_on(self, degree: int, volume: float):

        print("ON", degree)
        env = self.envelopes.get(degree)
        if env is None:
            pitch = self.scale[degree] + self.shift
            env = ADSREnvelope(pitch)
            self.envelopes[degree] = env

        env.attack(volume)
        
    def note_off(self, pitch: int):

        print("OFF", degree)
        self.envelopes[degree].release()

    def audio_callback(self, userdata, stream, length):

        count = length // 4
        out_ptr = ctypes.cast(stream, ctypes.POINTER(ctypes.c_float))

        for pitch, env in list(self.envelopes.items()):
            if env.add_frames(out_ptr, count):
                del self.envelopes[pitch]

        lpf_state = self.lpf_state
        for n in range(count):
            lpf_state += (out_ptr[n] - lpf_state) * LPF_ALPHA
            out_ptr[n] = lpf_state * MASTER_VOL
        self.lpf_state = lpf_state


try:

    # local PySDL2 folder
    from pysdl import *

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


    synth = Synth(MAJOR_SCALE)

    desired = SDL_AudioSpec(SAMPLE_RATE, AUDIO_F32SYS, 1, BLOCK_SIZE)
    callback_func = SDL_AudioCallback(synth.audio_callback)
    desired.callback = callback_func
    devid = SDL_OpenAudioDevice(None, 0, desired, None, 0)
    SDL_PauseAudioDevice(devid, 0)

    black = SDL_MapRGB(wsurf.contents.format, 0, 0, 0)
    white = SDL_MapRGB(wsurf.contents.format, 255, 255, 255)
    blue = SDL_MapRGB(wsurf.contents.format, 80, 160, 255)

    event = SDL_Event()

    played_degrees = set()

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
                    if degree not in played_degrees:
                        synth.note_on(degree, 1.0)
                        played_degrees.add(degree)

            elif event.type == SDL_KEYUP:
                op = KEY_MAP.get(event.key.keysym.scancode)
                if op is None:
                    continue

                if op[0] == OP_SHIFT:
                    synth.shift = 0
                elif op[0] == OP_PLAY:
                    degree = op[1]
                    if degree in played_degrees:
                        synth.note_off(degree)
                        played_degrees.remove(degree)

        SDL_FillRect(wsurf, wrect, black)
        for degree in range(1, 8):
            color = blue if degree in played_degrees else white
            rect = SDL_Rect(60 + degree * 60, 220, 40, 40)
            SDL_FillRect(wsurf, rect, color)

        SDL_UpdateWindowSurface(window)

        SDL_Delay(10)

    SDL_CloseAudioDevice(devid)
    SDL_DestroyWindow(window)
    SDL_Quit()

except Exception as e:
    print(e)
    with open("crash.txt", "w") as f:
        f.write(str(e))
