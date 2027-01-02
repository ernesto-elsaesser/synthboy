#!/usr/bin/env python3
import math


TWOPI = 2.0 * math.pi

SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
}

ENV_OFF = 0
ENV_ATTACK = 1
ENV_SUSTAIN = 2
ENV_RELEASE = 3


class Oscillator:

    def __init__(self, sample_rate: int):
        self.sample_rate = sample_rate
        self.delta = 0.0
        self.phase = 0.0

    def set_frequency(self, frequency: float):
        self.delta = frequency / self.sample_rate

    def sample(self, delta_scale: float = 1.0) -> float:
        value = math.sin(self.phase)
        self.phase = (self.phase + self.delta * TWOPI * delta_scale) % TWOPI
        return value


class Envelope:

    def __init__(self, sample_rate: int, attack: float, release: float,
                 volume: float = 1.0):
        self.osc = Oscillator(sample_rate)
        self.volume = volume
        self.attack_step = 1.0 / attack * sample_rate
        self.release_step = 1.0 / release * sample_rate

        self.state = ENV_OFF
        self.level = 0.0

    def attack(self):
        self.state = ENV_ATTACK

    def release(self):
        self.state = ENV_RELEASE

    def sample(self, delta_scale: float) -> float:
        if self.state == ENV_ATTACK:
            self.level += self.attack_step
            if self.level >= 1.0:
                self.level = 1.0
                self.state = ENV_SUSTAIN
        elif self.state == ENV_RELEASE:
            self.level -= self.release_step
            if self.level <= 0.0:
                self.level = 0.0
                self.state = ENV_OFF

        sample = self.osc.sample(delta_scale)
        return sample * self.level * self.volume


class Synth:

    def __init__(self,
                 scale: str,
                 sample_rate: int,
                 volume: float = 1.0,
                 attack: float = 0.05,  # seconds
                 release: float = 0.1,  # seconds
                 lfo_depth: float = 0.001,
                 lfo_frequency: float = 5.0,
                 lpf_alpha: float = 0.3,  # ~1200 Hz
                 ):

        self.scale = SCALES[scale]
        self.sample_rate = sample_rate
        self.volume = volume
        self.attack = attack
        self.release = release
        self.lfo_depth = lfo_depth

        self.shift = 0
        self.notes: dict[int, Envelope] = {}
        self.playing = [False] * 8

        self.lfo = Oscillator(sample_rate)
        self.lfo.set_frequency(lfo_frequency)

        # low-pass filter
        self.lpf_alpha = lpf_alpha  
        self.lpf_state = 0.0

    def note_on(self, degree: int, volume: float = 1.0):

        env = self.notes.get(degree)
        if env is None:
            env = Envelope(self.sample_rate, self.attack, self.release, volume)
            self.notes[degree] = env
        pitch = self.scale[degree - 1] + self.shift
        frequency = 440.0 * 2 ** (pitch / 12)
        env.osc.set_frequency(frequency)
        env.attack()
        self.playing[degree] = True

    def note_off(self, degree: int):

        env = self.notes.get(degree)
        if env is not None:
            env.release()
        self.playing[degree] = False

    def sample(self) -> float:

        lfo_sample = self.lfo.sample()
        delta_scale = 1.0 + self.lfo_depth * lfo_sample

        sample = 0.0
        for env in self.notes.values():
            if env.state != ENV_OFF:
                sample += env.sample(delta_scale)

        self.lpf_state += (sample - self.lpf_state) * self.lpf_alpha

        output = self.lpf_state * self.volume
        return min(1.0, max(-1.0, output))

