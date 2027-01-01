#!/usr/bin/env python3
import math
import array


SAMPLE_RATE = 16000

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

SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
}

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
        self.lfo_level = 1.0
        self.lfo_delta = TWOPI * lfo_frequency / SAMPLE_RATE
        self.lfo_depth = lfo_depth

    def lfo_step(self, frame_count: int):
        self.lfo_level = 1.0 + self.lfo_depth * math.sin(self.lfo_phase)
        self.lfo_phase = (self.lfo_phase + self.lfo_delta * frame_count) % TWOPI

    def sample(self) -> float:
        phase = self.phase
        value = math.sin(phase)
        mod_delta = self.phase_delta * self.lfo_level
        self.phase = (phase + mod_delta) % TWOPI
        return value


class ADSREnvelope:

    def __init__(self, pitch: int, volume: float = 1.0):
        frequency = 440.0 * 2 ** (pitch / 12)
        self.volume = volume
        self.oscs = [
            Oscillator(frequency * fd, lf, ld)
            for fd, lf, ld in UNISON
        ]
        self.state = ENV_OFF
        self.level = 0.0

    def attack(self):
        self.state = ENV_ATTACK

    def release(self):
        self.state = ENV_RELEASE

    def add_frames(self, buffer: list[float], count: int) -> bool:
        state = self.state
        level = self.level

        if state == ENV_OFF:
            return True

        oscs = self.oscs

        attack_delta = 1.0 / (ATTACK_TIME * SAMPLE_RATE)
        release_delta = 1.0 / (RELEASE_TIME * SAMPLE_RATE)
        norm_factor = 1.0 / len(oscs)

        for n in range(count):
            if state == ENV_ATTACK:
                level += attack_delta
                if level >= 1.0:
                    level = 1.0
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
            sample /= len(oscs)

            buffer[n] += sample * level * self.volume

            if n % LFO_UPDATE_INTERVAL == 0:
                for osc in oscs:
                    osc.lfo_step(LFO_UPDATE_INTERVAL)

        self.state = state
        self.level = level

        return False


class Synth:

    def __init__(self, scale: str, volume: float):
        self.scale = SCALES[scale]
        self.volume = volume
        self.shift = 0
        self.lpf_state = 0.0
        self.envelopes: dict[int, ADSREnvelope] = {}
        self.playing = [False] * 8

    def note_on(self, degree: int, volume: float = 1.0):
        env = self.envelopes.get(degree)
        if env is None:
            pitch = self.scale[degree - 1] + self.shift
            env = ADSREnvelope(pitch, volume)
            self.envelopes[degree] = env
        env.attack()
        self.playing[degree] = True

    def note_off(self, degree: int):
        self.envelopes[degree].release()
        self.playing[degree] = False

    def get_samples(self, count: int) -> list[float]:
        mix = [0.0] * count
        for degree, env in list(self.envelopes.items()):
            if env.add_frames(mix, count):
                del self.envelopes[degree]

        # low pass filter
        lpf_state = self.lpf_state
        samples = []
        for sample in mix:
            lpf_state += (sample - lpf_state) * LPF_ALPHA
            samples.append(lpf_state * self.volume)
        self.lpf_state = lpf_state

        return samples

