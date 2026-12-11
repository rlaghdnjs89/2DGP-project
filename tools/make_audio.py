"""효과음과 배경음을 만들어 assets/sound, assets/music에 저장한다.

효과음은 코드로 합성한다(Claude와 함께 작성). 징 소리만 Wikimedia Commons의 CC0 녹음을 섞는다.
배경음은 Kevin MacLeod(incompetech.com, CC BY 4.0)의 곡에서 반복할 구간을 잘라 이음매 없이 이어지게 만든다.

실행: python tools/make_audio.py <원본 폴더> [소리 이름 ...]
  원본 폴더에는 MUSIC 표의 곡을 https://incompetech.com/music/royalty-free/mp3-royaltyfree/<곡 이름>.mp3 에서 받아 두고,
  징 녹음 gong.wav를 https://commons.wikimedia.org/wiki/File:240382_the-very-real-horst_chinese-gong-finish-session-2014-06-10-29-143.wav
  에서 받아 둔다. 소리 이름을 주면 그 효과음과 배경음만 다시 만든다.
numpy, scipy, soundfile이 필요하다(게임 실행에는 필요 없다).
"""
import os
import sys
import zlib

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, lfilter, resample_poly, sosfilt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
SR = 44100
rng = np.random.default_rng(20261212)


# ---------------------------------------------------------------- 기본 도구

def n_of(sec):
    return max(1, int(sec * SR))


def tvec(sec):
    return np.arange(n_of(sec)) / SR


def silence(sec):
    return np.zeros(n_of(sec))


def white(sec):
    return rng.standard_normal(n_of(sec))


def pink(sec):
    n = n_of(sec)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec /= np.sqrt(np.maximum(f, 20))
    x = np.fft.irfft(spec, n)
    return x / (np.std(x) + 1e-12)


def brown(sec):
    x = np.cumsum(rng.standard_normal(n_of(sec)))
    x = hp(x, 20)
    return x / (np.std(x) + 1e-12)


def filt(x, kind, freq, order=2):
    return sosfilt(butter(order, freq, kind, fs=SR, output='sos'), x, axis=0)


def lp(x, f, order=2):
    return filt(x, 'lowpass', min(f, SR * 0.45), order)


def hp(x, f, order=2):
    return filt(x, 'highpass', f, order)


def bp(x, lo, hi, order=2):
    return filt(x, 'bandpass', (lo, min(hi, SR * 0.45)), order)


def curve(sec, points):
    """(시간 비율, 값) 점을 지수 보간한 곡선. 주파수처럼 곱으로 변하는 값에 쓴다."""
    t = np.linspace(0, 1, n_of(sec))
    xs, ys = zip(*points)
    return np.exp(np.interp(t, xs, np.log(ys)))


def line(sec, points):
    t = np.linspace(0, 1, n_of(sec))
    xs, ys = zip(*points)
    return np.interp(t, xs, ys)


def svf(x, fc, q=1.0, mode='bp'):
    """주파수가 시간에 따라 바뀌는 상태 변수 필터(TPT). fc는 값이나 x와 길이가 같은 배열이다."""
    fc = np.broadcast_to(np.asarray(fc, dtype=float), x.shape)
    g = np.tan(np.pi * np.clip(fc, 20, SR * 0.45) / SR)
    k = 1 / q
    a1 = 1 / (1 + g * (g + k))
    out = np.empty_like(x)
    ic1 = ic2 = 0.0
    want = {'lp': 0, 'bp': 1, 'hp': 2}[mode]
    for i in range(len(x)):
        gi = g[i]
        v3 = x[i] - ic2
        v1 = a1[i] * ic1 + gi * a1[i] * v3
        v2 = ic2 + gi * v1
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        if want == 0:
            out[i] = v2
        elif want == 1:
            out[i] = v1
        else:
            out[i] = x[i] - k * v1 - v2
    return out


def env(sec, attack, release, power=1.0):
    """attack초 동안 올라 release초 동안 지수로 줄어드는 모양. power가 크면 올라가는 끝이 가파르다."""
    t = tvec(sec)
    up = np.clip(t / max(attack, 1e-4), 0, 1) ** power
    down = np.exp(-np.maximum(t - attack, 0) / max(release, 1e-4))
    return up * down


def decay(sec, tau):
    return np.exp(-tvec(sec) / tau)


def sine(freq, sec, phase=0.0):
    f = np.broadcast_to(np.asarray(freq, dtype=float), (n_of(sec),))
    return np.sin(2 * np.pi * np.cumsum(f) / SR + phase)


def modal(sec, partials, attack=0.0005):
    """(주파수, 세기, 줄어드는 시간) 모드를 더한 금속·막 울림."""
    t = tvec(sec)
    out = np.zeros_like(t)
    for f, a, tau in partials:
        if f < SR * 0.45:
            out += a * np.exp(-t / tau) * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi))
    # 버퍼 끝에서 울림이 뚝 끊기면 딸깍 소리가 난다.
    return out * np.clip(t / attack, 0, 1) * np.clip((sec - t) / (sec * 0.3), 0, 1)


def pluck(freq, sec, damping=0.996, bright=0.6):
    """Karplus-Strong 현. 고토처럼 퉁기는 소리다."""
    delay = int(round(SR / freq - 0.5))
    x = np.zeros(n_of(sec))
    x[:delay] = lp(white(2 * delay / SR), 400 + bright * 9000)[:delay]
    a = np.zeros(delay + 2)
    a[0] = 1
    a[delay] = a[delay + 1] = -damping * 0.5
    return lp(lfilter([1.0], a, x), 7000) * decay(sec, sec / 2.5)


def saw(freq, sec, harmonics=40, bright=None):
    """배음을 더한 톱니파. bright(0~1 배열)가 작을수록 높은 배음을 깎아 금관처럼 열리고 닫힌다."""
    t = tvec(sec)
    f = np.broadcast_to(np.asarray(freq, dtype=float), t.shape)
    phase = 2 * np.pi * np.cumsum(f) / SR
    out = np.zeros_like(t)
    b = np.ones_like(t) if bright is None else bright
    for k in range(1, harmonics + 1):
        if np.max(f) * k > SR * 0.45:
            break
        out += np.exp(-k / (1 + 30 * b)) / k * np.sin(k * phase)
    return out


def formant(x, formants):
    """(중심 주파수, 폭, 세기) 공명을 지나 사람 목소리 같은 모음 색을 입힌다."""
    return sum(a * bp(x, f - w / 2, f + w / 2) for f, w, a in formants)


def grains(sec, rate, lo, hi, length=0.004, density_curve=None):
    """짧은 잡음 알갱이가 흩뿌려진 소리. 자갈, 불꽃 튀는 소리, 천 마찰의 바스락거림에 쓴다."""
    n = n_of(sec)
    out = np.zeros(n)
    count = int(rate * sec)
    if count == 0:
        return out
    times = np.sort(rng.uniform(0, sec, count))
    if density_curve is not None:
        keep = rng.uniform(0, 1, count) < np.interp(times / sec, np.linspace(0, 1, len(density_curve)), density_curve)
        times = times[keep]
    g = n_of(length)
    shape = np.exp(-np.arange(g) / (g / 4))
    for t0 in times:
        i = int(t0 * SR)
        seg = rng.standard_normal(g) * shape * rng.uniform(0.3, 1.0)
        end = min(n, i + g)
        out[i:end] += seg[:end - i]
    return bp(out, lo, hi)


def mix(*parts):
    """(소리, 시작 초, 세기) 묶음을 한 버퍼에 더한다. 세기를 생략하면 1이다."""
    length = 0
    for p in parts:
        length = max(length, n_of(p[1]) + p[0].shape[0] if len(p) > 1 else p[0].shape[0])
    stereo = any(p[0].ndim == 2 for p in parts)
    out = np.zeros((length, 2)) if stereo else np.zeros(length)
    for p in parts:
        x, at, gain = p[0], (p[1] if len(p) > 1 else 0), (p[2] if len(p) > 2 else 1)
        i = n_of(at) if at else 0
        if stereo and x.ndim == 1:
            x = np.stack([x, x], axis=1)
        out[i:i + len(x)] += x * gain
    return out


def stereo(x, width=0.0):
    """모노를 스테레오로 넓힌다. 늦게 온 고음을 좌우에 반대로 더해, width가 1이어도 좌우가 서로 상쇄되지 않는다."""
    if x.ndim == 2:
        return x
    d = n_of(0.011)
    side = hp(np.concatenate([np.zeros(d), x[:len(x) - d]]), 300) * 0.5 * width
    return np.stack([x + side, x - side], axis=1)


def pan_sweep(x, p0, p1):
    if x.ndim == 2:
        x = x.mean(axis=1)
    p = np.linspace(p0, p1, len(x))
    angle = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(angle), x * np.sin(angle)], axis=1) * np.sqrt(2)


def reverb(x, size=1.2, mix_level=0.25, predelay=0.012, damp=5000, early=True):
    """잡음으로 만든 잔향을 입힌다. size는 잔향이 60dB 줄어드는 시간이다."""
    x = stereo(x)
    t = tvec(size * 1.1)
    irs = []
    for _ in range(2):
        tail = rng.standard_normal(len(t)) * np.exp(-6.9 * t / size)
        tail = lp(tail, damp) * 0.6 + lp(tail, damp * 0.35) * 0.4
        ir = np.concatenate([np.zeros(n_of(predelay)), tail])
        if early:
            for d in rng.uniform(0.004, 0.035, 6):
                ir[n_of(d)] += rng.uniform(0.3, 0.7) * rng.choice((-1, 1))
        irs.append(ir / np.sqrt(np.sum(ir ** 2)))
    wet = np.stack([fftconvolve(x[:, c], irs[c])[:len(x) + len(irs[c]) - 1] for c in range(2)], axis=1)
    dry = np.concatenate([x, np.zeros((len(wet) - len(x), 2))])
    return dry * (1 - mix_level * 0.5) + wet * mix_level


def saturate(x, drive=2.0):
    return np.tanh(x * drive) / np.tanh(drive)


def shift(x, ratio):
    """재생 속도를 바꿔 음 높이를 ratio배로 한다(길이는 1/ratio배)."""
    up, down = int(round(ratio * 100)), 100
    if x.ndim == 2:
        return np.stack([resample_poly(x[:, c], down, up) for c in range(2)], axis=1)
    return resample_poly(x, down, up)


def fades(x, fin=0.0, fout=0.01):
    x = x.copy()
    a, b = n_of(fin) if fin else 0, n_of(fout)
    ramp_in = np.linspace(0, 1, a) if a else None
    ramp_out = np.linspace(1, 0, b)
    if x.ndim == 2:
        if a:
            x[:a] *= ramp_in[:, None]
        x[-b:] *= ramp_out[:, None]
    else:
        if a:
            x[:a] *= ramp_in
        x[-b:] *= ramp_out
    return x


def finish(x, peak=0.9):
    """끝의 무음을 잘라 내고 최대 크기를 맞춘 스테레오로 만든다."""
    x = stereo(x)
    level = np.abs(x).max(axis=1)
    loud = np.nonzero(level > level.max() * 10 ** (-62 / 20))[0]
    x = x[:loud[-1] + n_of(0.02)] if len(loud) else x
    x = fades(x, 0, min(0.03, len(x) / SR / 4))
    return x * (peak / (np.abs(x).max() + 1e-12))


# ---------------------------------------------------------------- 재료가 되는 소리

def whoosh(sec, f_path, q=1.6, peak=0.55, sharp=2.5, body=0.35):
    """칼이나 몸이 공기를 가르는 소리. f_path는 (시간 비율, 중심 주파수) 점이고, peak에서 가장 크다."""
    t = np.linspace(0, 1, n_of(sec))
    amp = np.where(t < peak, (t / peak) ** sharp, np.exp(-(t - peak) / (1 - peak) * 4.5))
    fc = curve(sec, f_path)
    air = svf(white(sec), fc, q)
    low = svf(pink(sec), fc * 0.35, 0.8)
    return (air + low * body) * amp


def katana_ring(sec=1.2, f0=2350, bright=1.0, tau=0.5):
    """얇은 칼날이 울리는 맑은 쇳소리."""
    ratios = (1, 1.58, 2.33, 2.97, 3.84, 4.91)
    parts = [(f0 * r * rng.uniform(0.995, 1.005), 0.9 / (i + 1) ** (1.2 - 0.4 * bright), tau / (1 + i * 0.35)) for i, r in enumerate(ratios)]
    return modal(sec, parts)


def metal_clang(sec=1.0, f0=1100, tau=0.55, hard=1.0):
    """칼과 칼이 부딪히는 소리: 날카로운 충격음과 뒤에 남는 쇳소리."""
    ratios = (1, 2.32, 2.9, 4.25, 5.4, 6.63, 8.1, 9.38)
    ring = modal(sec, [(f0 * r * rng.uniform(0.99, 1.01), 1 / (1 + 0.5 * i), tau / (1 + 0.25 * i)) for i, r in enumerate(ratios)])
    hit = hp(white(0.02), 2500) * decay(0.02, 0.003) * hard
    scrape = bp(white(0.09), 3000, 9000) * decay(0.09, 0.02) * 0.5
    return mix((ring, 0, 0.8), (hit, 0, 1.4), (scrape, 0.003, hard))


def thump(sec=0.25, f0=90, f1=45, tau=0.07, click=0.3):
    """몸이나 발이 바닥에 닿는 낮은 소리."""
    f = curve(sec, ((0, f0), (0.25, f1 * 1.1), (1, f1)))
    body = sine(f, sec) * decay(sec, tau)
    knock = lp(white(sec), 900) * decay(sec, tau * 0.35) * 0.6
    tick = hp(white(0.01), 1500) * decay(0.01, 0.0015) * click
    return mix((body, 0, 1), (knock, 0, 1), (tick, 0, 1))


def cloth(sec, lo=600, hi=3200, flutter=0.0, flutter_hz=22, crackle=1.0, rub=0.5):
    """천이 펄럭이거나 쓸리는 소리. flutter는 펄럭임, crackle은 올이 스치는 바스락거림이다."""
    base = bp(pink(sec), lo, hi) * 0.9
    rubbed = bp(brown(sec), 250, 900) * rub
    crackling = grains(sec, 900, 1800, 7000, 0.0025) * crackle
    sig = base + rubbed + crackling * 2.2
    if flutter:
        lfo = 0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(flutter_hz * rng.uniform(0.9, 1.1, n_of(sec))) / SR)
        sig *= 1 - flutter + flutter * lfo
    return sig


def taiko(f0=62, sec=2.2, size=1.0, stick=1.0):
    """큰 북(다이코). 막이 처음에 높게 울렸다가 내려앉고, 북통이 낮게 울린다."""
    t = tvec(sec)
    drop = 1 + 0.35 * np.exp(-t / 0.035)
    ratios = ((1, 1, 0.55), (1.59, 0.5, 0.28), (2.14, 0.35, 0.2), (2.30, 0.25, 0.16), (2.65, 0.2, 0.12), (2.92, 0.15, 0.1), (3.5, 0.1, 0.07))
    out = np.zeros_like(t)
    for r, a, tau in ratios:
        out += a * np.exp(-t / (tau * size)) * sine(f0 * r * drop, sec, rng.uniform(0, 6))
    sub = sine(f0 * 0.5 * (1 + 0.2 * np.exp(-t / 0.05)), sec) * np.exp(-t / (0.35 * size)) * 0.6
    hit = lp(white(sec), 2500) * np.exp(-t / 0.012) * 0.9 * stick
    slap = bp(white(sec), 250, 900) * np.exp(-t / 0.03) * 0.6
    return saturate(out + sub + hit + slap, 1.4)


def rim(sec=0.4, f0=780):
    """북 테두리를 치는 '카' 소리."""
    wood = modal(sec, [(f0, 1, 0.03), (f0 * 2.7, 0.6, 0.02), (f0 * 4.1, 0.4, 0.012)])
    return wood + hp(white(sec), 1500) * decay(sec, 0.006) * 0.8


def bell(f0, sec=2.5, tau=1.2, bright=1.0):
    """맑은 종. 높은 배음은 빨리 줄어든다."""
    ratios = ((0.5, 0.35), (1, 1), (1.19, 0.5), (1.5, 0.45), (2.0, 0.5), (2.51, 0.3), (2.66, 0.25), (3.01, 0.2), (4.1, 0.12 * bright))
    return modal(sec, [(f0 * r, a, tau / (1 + 0.6 * i)) for i, (r, a) in enumerate(ratios)])


def suzu(sec=1.6, count=14, spread=0.7):
    """신사의 방울(스즈)을 흔드는 소리."""
    out = silence(sec)
    for _ in range(count):
        at = rng.uniform(0, spread)
        f = rng.uniform(3200, 4600)
        ding = modal(0.6, [(f, 1, 0.12), (f * 1.47, 0.6, 0.08), (f * 2.09, 0.35, 0.05), (f * 2.83, 0.2, 0.03)])
        out = mix((out, 0, 1), (ding, at, rng.uniform(0.3, 0.8)))[:len(out)]
    return out


def brass(freqs, sec, attack=0.6, release=0.8):
    """낮은 금관 화음이 부풀어 오르는 소리."""
    t = tvec(sec)
    bright = np.clip(t / attack, 0, 1) ** 1.5 * np.exp(-np.maximum(t - attack, 0) / (sec * 0.8))
    amp = np.clip(t / attack, 0, 1) ** 2 * np.clip((sec - t) / release, 0, 1)
    out = np.zeros_like(t)
    for f in freqs:
        for detune in (0.997, 1.003):
            vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t + rng.uniform(0, 6)) * np.clip(t - attack, 0, 1)
            out += saw(f * detune * vib, sec, bright=bright * 0.35)
    return lp(out, 2600) * amp


def choir(freqs, sec, attack=1.2, release=1.0, vowel='a'):
    """여러 목소리가 '아—' 하고 겹쳐 부르는 합창."""
    formants = {'a': ((800, 160, 1.0), (1150, 180, 0.6), (2900, 300, 0.25), (3900, 400, 0.12)),
                'o': ((450, 120, 1.0), (800, 160, 0.5), (2830, 300, 0.15), (3800, 400, 0.08))}[vowel]
    t = tvec(sec)
    amp = np.clip(t / attack, 0, 1) ** 1.6 * np.clip((sec - t) / release, 0, 1)
    voices = np.zeros_like(t)
    for f in freqs:
        for _ in range(4):
            vib = 1 + 0.006 * np.sin(2 * np.pi * rng.uniform(4.6, 5.8) * t + rng.uniform(0, 6))
            voices += saw(f * rng.uniform(0.993, 1.007) * vib, sec, harmonics=60)
    breath = bp(white(sec), 1500, 6000) * 0.04
    return (formant(voices, formants) + breath) * amp


def koto_run(notes, step, sec_each=1.6, bright=0.7):
    out = silence(step * len(notes) + sec_each)
    for i, f in enumerate(notes):
        out = mix((out, 0, 1), (pluck(f, sec_each, 0.997, bright), i * step, 0.8))[:len(out)]
    return out


def boom(sec=2.5, f0=70, f1=28, dirt=1.0, crack=1.0):
    """큰 폭발. 낮게 꺼지는 울림 위로 터지는 소리와 흩어지는 파편이 덮인다."""
    t = tvec(sec)
    sub = sine(curve(sec, ((0, f0), (0.15, f1 * 1.3), (1, f1))), sec) * np.exp(-t / 0.5)
    blast = svf(brown(sec), curve(sec, ((0, 3500), (0.1, 900), (1, 120))), 0.7, 'lp') * np.exp(-t / 0.45) * 1.3
    hiss = hp(white(sec), 2000) * np.exp(-t / 0.12) * 0.5 * crack
    debris = grains(sec, 220, 700, 5000, 0.006, (1, 0.8, 0.3, 0)) * dirt * 2
    return saturate(sub + blast + hiss + debris * np.exp(-t / 0.8), 1.6)


def fire_roar(sec, intensity=1.0):
    """불길이 확 일어나며 타오르는 소리."""
    t = tvec(sec)
    body = svf(brown(sec), curve(sec, ((0, 400), (0.15, 1800), (1, 500))), 0.8, 'lp')
    flutter = 0.7 + 0.3 * lp(rng.standard_normal(len(t)), 18) * 8
    crackle = grains(sec, 160 * intensity, 1500, 7000, 0.003) * 3
    amp = np.clip(t / 0.06, 0, 1) * np.exp(-np.maximum(t - 0.06, 0) / (sec * 0.45))
    return (body * flutter + crackle) * amp


def crackle_loop(sec):
    """기를 모을 때 몸 주위에서 타닥거리는 불꽃."""
    return grains(sec, 70, 1800, 7500, 0.0025) * 3 + bp(brown(sec), 120, 500) * 0.35


def zap(sec=0.35, f=120):
    t = tvec(sec)
    gate = (lp(rng.standard_normal(len(t)), 260) > 0).astype(float)
    buzz = saw(f * (1 + 0.1 * rng.standard_normal()), sec, 30) * 0.5
    arc = hp(white(sec), 2500) * gate
    return (arc + buzz) * np.exp(-t / (sec * 0.4))


def rocks(sec=1.2, rate=60, heavy=1.0):
    """돌 조각이 부딪히며 구르는 소리."""
    out = silence(sec)
    times = np.sort(rng.uniform(0, sec * 0.8, int(rate * sec)))
    for t0 in times:
        f = rng.uniform(500, 2200)
        knock = modal(0.08, [(f, 1, 0.012), (f * 1.73, 0.6, 0.008), (f * 2.6, 0.3, 0.005)]) + lp(white(0.08), 1200) * decay(0.08, 0.008)
        out = mix((out, 0, 1), (knock, t0, rng.uniform(0.2, 1) * np.exp(-t0 / (sec * 0.5))))[:len(out)]
    return out + lp(brown(sec), 300) * env(sec, 0.02, sec * 0.3) * 0.6 * heavy


def swell(sec, f_from=200, f_to=3000, q=2.0):
    """빨려 들어가듯 커지는 역방향 바람 소리."""
    t = np.linspace(0, 1, n_of(sec))
    return svf(white(sec), curve(sec, ((0, f_from), (1, f_to))), q) * t ** 2.5


def hum(sec, f0=62, beat=2.5, sweep=None):
    """'우웅' 하고 울리는 낮은 진동. 가까운 두 음이 맥놀이를 낸다."""
    f = f0 if sweep is None else curve(sec, sweep)
    out = sine(f, sec) + sine(np.asarray(f) + beat, sec) * 0.8 + sine(np.asarray(f) * 2.01, sec) * 0.35 + sine(np.asarray(f) * 3.02, sec) * 0.12
    return saturate(out * 0.4, 1.8)


# 징 녹음에서 채를 친 시각(초). 앞의 셋은 다음 타격 전까지 짧게 울리고, 마지막은 길게 울린다.
GONG_HITS = (1.38, 6.55, 10.06, 13.45)


def gong_rec(hit, sec, pitch=1.0):
    """징 녹음에서 hit번째 타격부터 sec초만큼 잘라 낸다. pitch배로 음 높이를 바꾼다."""
    start = GONG_HITS[hit]
    x = GONG[n_of(start):n_of(start + sec * pitch) + 1]
    if pitch != 1.0:
        x = shift(x, pitch)
    return fades(x, 0.002, min(0.8, sec * 0.3))


GONG = None


# ---------------------------------------------------------------- 효과음

def jump():
    """무사가 땅을 박차고 뛰어오를 때: 발끝이 땅을 차는 소리와 도복이 바람을 받아 '훅' 하고 펄럭이는 소리."""
    push = thump(0.12, 140, 70, 0.025, 0.4) * 0.5
    scuff = grains(0.06, 1500, 2500, 8000, 0.002) * decay(0.06, 0.02) * 1.6
    sec = 0.32
    flap = cloth(sec, 350, 2600, flutter=0.55, flutter_hz=rng.uniform(17, 24), crackle=0.5, rub=0.3) * env(sec, 0.035, 0.07, 1.5)
    air = whoosh(0.28, ((0, 300), (0.4, 900), (1, 500)), q=0.9, peak=0.35, body=0.6) * 0.6
    return finish(reverb(mix((push, 0, 1), (scuff, 0, 1), (flap, 0.01, 1.1), (air, 0.015, 0.8)), 0.5, 0.12), 0.75)


def jump_air():
    """공중에서 한 번 더 뛸 때: 몸을 비틀며 도복이 '휘릭' 두 번 펄럭인다."""
    a = cloth(0.16, 500, 3500, flutter=0.6, flutter_hz=26, crackle=0.6) * env(0.16, 0.02, 0.04, 1.2)
    b = cloth(0.2, 400, 3000, flutter=0.6, flutter_hz=21, crackle=0.5) * env(0.2, 0.03, 0.05, 1.2)
    spin = whoosh(0.34, ((0, 500), (0.5, 1700), (1, 700)), q=1.3, peak=0.5, body=0.4)
    return finish(reverb(stereo(mix((a, 0, 0.9), (b, 0.09, 1), (spin, 0, 0.7)), 0.4), 0.5, 0.12), 0.7)


def land():
    """착지: 발바닥이 땅에 닿는 둔탁한 소리, 자갈이 밟히는 소리, 도복 자락이 내려앉는 소리."""
    foot = thump(0.3, 110, 52, 0.06, 0.5)
    gravel = grains(0.12, 600, 1500, 6000, 0.003) * decay(0.12, 0.035) * 1.6
    settle = cloth(0.22, 500, 2200, crackle=0.4) * env(0.22, 0.012, 0.06)
    return finish(reverb(mix((foot, 0, 1), (gravel, 0.002, 0.9), (settle, 0.02, 0.45)), 0.5, 0.1), 0.8)


def land_heavy():
    """높은 곳에서 내리꽂듯 착지: 땅이 울리고 흙이 튄다."""
    foot = thump(0.6, 95, 38, 0.14, 0.8)
    debris = rocks(0.7, 40, 0.8) * 0.5
    dust = bp(pink(0.6), 300, 2500) * env(0.6, 0.01, 0.15) * 0.4
    return finish(reverb(mix((foot, 0, 1.3), (debris, 0.01, 1), (dust, 0, 1)), 0.9, 0.18), 0.92)


def slide():
    """슬라이딩: 도복이 땅에 쓸리며 '쓰으윽' 끌리는 소리. 처음에 세게 쓸리고 점점 잦아든다."""
    sec = 0.75
    t = tvec(sec)
    amp = np.clip(t / 0.04, 0, 1) * (0.55 + 0.45 * np.exp(-t / 0.18)) * np.clip((sec - t) / 0.3, 0, 1)
    wobble = 1 + 0.25 * lp(rng.standard_normal(len(t)), 9) * 6
    fabric = cloth(sec, 900, 5200, crackle=1.4, rub=0.9) * wobble
    ground = (bp(brown(sec), 180, 700) * 0.6 + grains(sec, 320, 1200, 5000, 0.003) * 1.2)
    start = thump(0.15, 120, 60, 0.03, 0.3) * 0.5
    return finish(reverb(stereo(mix((fabric * amp, 0, 1), (ground * amp, 0, 0.8), (start, 0, 1)), 0.35), 0.45, 0.1), 0.72)


def gravity_flip():
    """중력 반전: 공간이 '우우웅' 하고 울리며 뒤집힌다. 낮은 맥놀이가 부풀었다 가라앉는다."""
    sec = 1.25
    t = tvec(sec)
    body = hum(sec, sweep=((0, 52), (0.18, 74), (0.55, 66), (1, 56)), beat=3.2)
    amp = np.clip(t / 0.12, 0, 1) ** 1.5 * np.exp(-np.maximum(t - 0.3, 0) / 0.42)
    tremolo = 1 - 0.35 * (0.5 + 0.5 * np.sin(2 * np.pi * curve(sec, ((0, 11), (1, 5))).cumsum() / SR))
    wub = svf(saw(curve(sec, ((0, 58), (1, 52))), sec, 30), curve(sec, ((0, 150), (0.25, 900), (1, 180))), 3.0) * amp * 0.5
    inhale = swell(0.25, 200, 1200, 1.2) * 0.2
    out = mix((body * amp * tremolo, 0.05, 1), (wub * tremolo, 0.05, 1), (inhale, 0, 1))
    return finish(reverb(pan_sweep(out, -0.35, 0.35), 1.4, 0.3), 0.85)


def swing():
    """칼을 휘두르는 소리. 얇은 칼날이 공기를 '쉭' 하고 빠르게 가른다."""
    sec = rng.uniform(0.2, 0.26)
    top = rng.uniform(3200, 4200)
    air = whoosh(sec, ((0, 900), (0.5, top), (1, 1400)), q=2.2, peak=rng.uniform(0.45, 0.6), sharp=2.8, body=0.25)
    edge = whoosh(sec, ((0, 4000), (0.55, 9000), (1, 5000)), q=3.0, peak=0.55, sharp=3.5, body=0) * 0.35
    shimmer = katana_ring(0.4, rng.uniform(2800, 3400), 0.6, 0.12) * 0.035
    p = rng.choice((-1, 1)) * 0.35
    return finish(reverb(pan_sweep(mix((air, 0, 1), (edge, 0, 1), (shimmer, sec * 0.4, 1)), -p, p), 0.6, 0.12), 0.7)


def flesh_cut(wet=1.0):
    """칼이 몸을 베는 '서걱' 하는 소리와 둔탁한 충격."""
    slice_ = svf(white(0.09), curve(0.09, ((0, 6000), (1, 2000))), 1.4) * env(0.09, 0.002, 0.025)
    chop = bp(white(0.15), 600, 2200) * env(0.15, 0.001, 0.03) * 0.8
    squish = bp(white(0.2), 250, 1100) * (0.6 + 0.4 * lp(rng.standard_normal(n_of(0.2)), 60) * 10) * env(0.2, 0.005, 0.05) * 0.5 * wet
    body = thump(0.3, 100, 48, 0.08, 0.3)
    return mix((slice_, 0, 1.2), (chop, 0, 1), (squish, 0.004, 1), (body, 0.003, 0.9))


def hit():
    return finish(reverb(flesh_cut(), 0.5, 0.12), 0.85)


def kill():
    """몬스터를 베어 쓰러뜨릴 때: '서걱' 하고 베이는 소리 뒤로 칼이 맑게 울리고, 몸이 무너진다."""
    cut = flesh_cut()
    ring = katana_ring(1.1, rng.uniform(2300, 2700), 1.0, 0.45) * 0.13
    collapse = thump(0.45, 80, 40, 0.11, 0.2)
    dust = bp(pink(0.3), 300, 1500) * env(0.3, 0.02, 0.07) * 0.3
    return finish(reverb(stereo(mix((cut, 0, 1.1), (ring, 0.01, 1), (collapse, 0.09, 0.8), (dust, 0.1, 1)), 0.3), 0.8, 0.15), 0.9)


def kill_spirit():
    """혼령이나 마물이 흩어질 때: 유리처럼 맑게 부서지고 빛 가루가 흩어진다."""
    slice_ = svf(white(0.08), curve(0.08, ((0, 7000), (1, 2500))), 1.4) * env(0.08, 0.002, 0.02)
    shards = silence(0.9)
    for _ in range(18):
        f = rng.uniform(2500, 7500)
        shards = mix((shards, 0, 1), (modal(0.4, [(f, 1, 0.06), (f * 1.41, 0.5, 0.04)]), rng.uniform(0, 0.25), rng.uniform(0.1, 0.4)))[:len(shards)]
    sparkle = svf(white(0.9), curve(0.9, ((0, 9000), (1, 4000))), 5) * env(0.9, 0.05, 0.25) * 0.25
    pop = thump(0.25, 160, 80, 0.04, 0.2) * 0.6
    return finish(reverb(stereo(mix((slice_, 0, 1), (shards, 0.01, 1), (sparkle, 0, 1), (pop, 0, 1)), 0.6), 1.0, 0.25), 0.8)


def kill_perfect():
    """게이지를 맞춰 벤 일격: 시간이 멈추듯 '쩡' 하고 울리는 칼 소리와 낮은 충격파."""
    cut = flesh_cut(0.6)
    ring = katana_ring(2.2, 2480, 1.0, 0.9) * 0.3
    shock = boom(1.2, 90, 32, 0.2, 0.5) * 0.5
    crack = hp(white(0.05), 3000) * decay(0.05, 0.006) * 1.2
    return finish(reverb(stereo(mix((cut, 0, 1), (ring, 0, 1), (shock, 0, 1), (crack, 0, 1)), 0.4), 1.6, 0.25), 0.95)


def dash():
    """일섬: 눈 깜짝할 새 파고들며 '슉—칭' 하고 베어 지나간다."""
    rush = whoosh(0.2, ((0, 600), (0.7, 5500), (1, 2500)), q=1.4, peak=0.75, sharp=2.2, body=0.5)
    draw = svf(white(0.12), curve(0.12, ((0, 2500), (1, 9000))), 3) * env(0.12, 0.08, 0.02) * 0.4
    ring = katana_ring(0.9, rng.uniform(2900, 3300), 1.0, 0.25) * 0.18
    out = mix((rush, 0, 1), (draw, 0.06, 1), (ring, 0.14, 1))
    return finish(reverb(pan_sweep(out, -0.5, 0.5), 0.7, 0.15), 0.85)


def blink():
    """순간이동: 공기가 '훅' 빨려 들었다 터지며 사라진다."""
    pull = swell(0.18, 400, 4000, 2) * 0.7
    pop = svf(white(0.2), curve(0.2, ((0, 6000), (1, 1500))), 2) * env(0.2, 0.003, 0.05)
    glint = bell(2600, 0.6, 0.18, 0.5) * 0.08
    return finish(reverb(stereo(mix((pull, 0, 1), (pop, 0.17, 1), (glint, 0.17, 1)), 0.5), 0.8, 0.2), 0.65)


def guard():
    """칼을 들어 막는 자세를 잡을 때: 칼날이 짧게 '착' 울리고 소매가 스친다."""
    tick = metal_clang(0.35, 1800, 0.08, 0.4) * 0.6
    sleeve = cloth(0.12, 700, 3500, crackle=0.6) * env(0.12, 0.01, 0.03) * 0.8
    return finish(reverb(mix((tick, 0, 1), (sleeve, 0, 1)), 0.4, 0.1), 0.55)


def block():
    """칼과 칼이 맞부딪혀 '챙' 하고 튕겨 내는 소리."""
    clang = metal_clang(1.1, rng.uniform(950, 1250), 0.5, 1.0)
    sparks = grains(0.25, 300, 4000, 10000, 0.0015) * decay(0.25, 0.05) * 1.5
    push = thump(0.2, 130, 70, 0.04, 0) * 0.5
    return finish(reverb(stereo(mix((clang, 0, 1), (sparks, 0, 1), (push, 0, 1)), 0.4), 0.9, 0.2), 0.9)


def parry():
    """날아온 탄을 칼로 쳐 되돌릴 때: 맑게 '팅' 튕기고 바람이 갈린다."""
    ting = mix((katana_ring(0.9, 3100, 1.0, 0.3), 0, 0.5), (metal_clang(0.6, 1600, 0.2, 0.6), 0, 0.5))
    back = whoosh(0.2, ((0, 1500), (0.4, 5000), (1, 2000)), q=1.8, peak=0.3) * 0.5
    return finish(reverb(stereo(mix((ting, 0, 1), (back, 0.02, 1)), 0.4), 0.8, 0.2), 0.8)


def hurt():
    """맞았을 때: 둔탁하게 얻어맞는 소리와 짧게 무너지는 충격."""
    punch = thump(0.35, 150, 55, 0.06, 0.6) * 1.2
    smack = bp(white(0.12), 500, 2500) * env(0.12, 0.001, 0.02)
    grit = saturate(lp(brown(0.25), 500) * env(0.25, 0.005, 0.06), 2.5) * 0.5
    return finish(reverb(mix((punch, 0, 1), (smack, 0, 0.8), (grit, 0, 1)), 0.5, 0.12), 0.85)


def miss():
    """게이지 밖에서 벤 칼이 갑옷에 막혀 '텅' 하고 빗맞는다."""
    clunk = metal_clang(0.5, 420, 0.12, 0.5) * 0.7
    dull = thump(0.25, 160, 90, 0.04, 0.2)
    return finish(reverb(mix((clunk, 0, 1), (dull, 0, 1)), 0.4, 0.12), 0.65)


def wave_charge_loop():
    """참격의 기를 모으는 동안 이어지는 소리: 낮게 웅웅거리는 기운과 몸 주위에서 타닥거리는 불꽃. 끊김 없이 되풀이된다."""
    sec = 3.0
    t = tvec(sec)
    drone = hum(sec, 55, 1 / 3.0) * 0.45
    roar = svf(brown(sec), 600 + 250 * np.sin(2 * np.pi * t / sec * 2), 0.7, 'lp') * 0.5
    sizzle = crackle_loop(sec) * 0.7
    out = stereo(drone + roar + sizzle, 0.6)
    xf = n_of(0.4)
    head = out[:xf].copy()
    out = out[xf:]
    out[-xf:] = out[-xf:] * np.linspace(1, 0, xf)[:, None] + head * np.linspace(0, 1, xf)[:, None]
    return out * (0.6 / np.abs(out).max())


def wave_level(level):
    """참격의 기가 한 단 오를 때: 불길이 '화륵' 일고 칼이 높게 울린다. 단이 오를수록 크고 높다."""
    flare = fire_roar(0.5 + 0.2 * level, 0.8 + 0.4 * level) * 0.9
    ring = katana_ring(1.2, 1800 * 1.26 ** level, 1.0, 0.4) * 0.25
    lift = svf(white(0.5), curve(0.5, ((0, 600), (1, 3500 + 1000 * level))), 4) * env(0.5, 0.3, 0.08) * 0.3
    return finish(reverb(stereo(mix((flare, 0, 1), (ring, 0.05, 1), (lift, 0, 1)), 0.5), 0.9, 0.2), 0.6 + 0.12 * level)


def wave_release(level):
    """참격: 칼로 땅을 내리베어 불길을 날린다. 무거운 칼바람, 화염, 땅을 가르는 충격이 단만큼 커진다."""
    sec = 0.45 + 0.1 * level
    slash = whoosh(sec, ((0, 400), (0.35, 3200), (1, 900)), q=1.3, peak=0.3, sharp=2.0, body=0.8) * 1.2
    fire = fire_roar(0.9 + 0.3 * level, 1 + level * 0.5)
    impact = boom(0.8 + 0.4 * level, 85, 35, 0.5 * level, 0.6) * (0.25 + 0.2 * level)
    ring = katana_ring(1.0, 2200, 1.0, 0.35) * 0.15
    out = mix((slash, 0, 1), (fire, 0.05, 0.9), (impact, 0.08, 1), (ring, 0.02, 1))
    return finish(reverb(pan_sweep(out, -0.3, 0.4), 1.0 + 0.3 * level, 0.22), 0.8 + 0.06 * level)


def iai_draw():
    """발도: 칼이 칼집에서 '스릉' 뽑히며 '칭' 울리고, 한순간에 바람을 가른다."""
    scrape = svf(white(0.14), curve(0.14, ((0, 1800), (1, 7500))), 4) * env(0.14, 0.11, 0.02, 1.3) * 0.6
    ring = katana_ring(1.6, 2650, 1.0, 0.7) * 0.35
    cut = whoosh(0.16, ((0, 1200), (0.6, 7000), (1, 3000)), q=1.6, peak=0.6, sharp=3, body=0.4)
    crack = hp(white(0.02), 4000) * decay(0.02, 0.003)
    out = mix((scrape, 0, 1), (ring, 0.12, 1), (cut, 0.1, 1.1), (crack, 0.2, 0.8))
    return finish(reverb(pan_sweep(out, -0.4, 0.4), 1.1, 0.2), 0.9)


def iai_sheathe():
    """칼을 칼집에 다 넣는 순간 코등이가 칼집 입구에 닿아 '찰칵' 하고 맞물린다."""
    slide_in = svf(white(0.22), curve(0.22, ((0, 6000), (1, 2500))), 3) * env(0.22, 0.18, 0.02, 0.7) * 0.25
    click1 = mix((modal(0.12, [(2700, 1, 0.012), (4400, 0.7, 0.008), (6900, 0.5, 0.005)]), 0), (hp(white(0.01), 3000) * decay(0.01, 0.001), 0))
    click2 = modal(0.2, [(1900, 1, 0.025), (3150, 0.6, 0.015), (5200, 0.4, 0.01)]) * 0.8
    knock = thump(0.15, 300, 180, 0.02, 0) * 0.4
    out = mix((slide_in, 0, 1), (click1, 0.22, 1), (click2, 0.245, 1), (knock, 0.245, 1))
    return finish(reverb(out, 0.6, 0.15), 0.8)


def iai_slice():
    """칼을 다 넣은 순간 늦게 터지는 베기: 벤 자리가 '촤악' 갈라지며 깊게 울린다."""
    rip = svf(white(0.35), curve(0.35, ((0, 8000), (0.3, 3000), (1, 900))), 1.2) * env(0.35, 0.004, 0.09) * 1.2
    body = flesh_cut()
    shock = boom(1.0, 80, 30, 0.2, 0.3) * 0.45
    ring = katana_ring(1.6, 2350, 1.0, 0.6) * 0.2
    return finish(reverb(stereo(mix((rip, 0, 1), (body, 0, 1), (shock, 0, 1), (ring, 0.02, 1)), 0.5), 1.2, 0.2), 0.95)


def iai_echo():
    """잔영 발도: 잔상이 한 번 더 지나가며 흐릿하게 벤다."""
    cut = whoosh(0.25, ((0, 1500), (0.5, 6000), (1, 2500)), q=2, peak=0.5) * 0.8
    ghost = katana_ring(1.2, 3000, 0.6, 0.5) * 0.15
    return finish(lp(reverb(pan_sweep(mix((cut, 0, 1), (ghost, 0.08, 1)), 0.5, -0.5), 1.4, 0.45), 5000), 0.6)


def shield_on():
    """방어막: 맑은 종 화음이 겹쳐 울리며 빛의 막이 '위잉' 하고 펼쳐진다."""
    chord = sum(bell(f, 2.0, 1.1, 0.6) * a for f, a in ((523, 0.6), (784, 0.5), (1047, 0.4), (1568, 0.25)))
    glass = svf(white(1.6), curve(1.6, ((0, 2000), (0.2, 7000), (1, 4500))), 8) * env(1.6, 0.2, 0.5) * 0.2
    base = hum(1.6, 110, 1.5) * env(1.6, 0.25, 0.6) * 0.35
    rise = swell(0.3, 600, 5000, 3) * 0.3
    out = mix((rise, 0, 1), (chord, 0.22, 0.5), (glass, 0.18, 1), (base, 0.15, 1))
    return finish(reverb(stereo(out, 0.7), 1.8, 0.35), 0.75)


def shield_block():
    """방어막에 공격이 막힐 때: 유리 같은 막이 '팅' 하고 울리며 충격을 흘린다."""
    ting = bell(1900, 1.2, 0.35) * 0.5
    thud = thump(0.3, 180, 90, 0.05, 0.3) * 0.7
    ripple = svf(white(0.5), curve(0.5, ((0, 6000), (1, 2000))), 6) * env(0.5, 0.005, 0.12) * 0.3
    return finish(reverb(stereo(mix((ting, 0, 1), (thud, 0, 1), (ripple, 0, 1)), 0.6), 1.0, 0.3), 0.75)


def shield_off():
    """방어막이 꺼질 때: 빛이 흩어지며 내려앉는다."""
    fall = svf(white(0.7), curve(0.7, ((0, 6000), (1, 1500))), 6) * env(0.7, 0.02, 0.2) * 0.5
    glint = bell(1568, 0.9, 0.25, 0.4) * 0.2
    return finish(reverb(stereo(mix((fall, 0, 1), (glint, 0, 1)), 0.6), 1.0, 0.3), 0.45)


def revive():
    """부활: 합창이 부풀어 오르고 종소리가 퍼지며 빛 속에서 일어선다."""
    voices = choir((262, 330, 392, 523), 3.0, 0.7, 1.4)
    rise = swell(0.8, 200, 5000, 2) * 0.4
    bells = sum(bell(f, 2.5, 1.2) * 0.25 for f in (1047, 1319, 1568))
    lift = boom(1.5, 60, 30, 0.1, 0.2) * 0.3
    out = mix((rise, 0, 1), (voices, 0.2, 0.6), (bells, 0.8, 1), (lift, 0.8, 1))
    return finish(reverb(stereo(out, 0.8), 2.5, 0.4), 0.9)


def cut_charge():
    """차원 절단의 기를 모을 때: 주위의 공기가 빨려 들고 땅이 점점 크게 울린다."""
    sec = 1.7
    t = tvec(sec)
    rumble = lp(brown(sec), 140) * (t / sec) ** 1.5 * 1.5
    suck = svf(white(sec), curve(sec, ((0, 300), (1, 5000))), 2.5) * (t / sec) ** 3 * 0.7
    whine = sine(curve(sec, ((0, 220), (1, 880))), sec) * (t / sec) ** 2 * 0.08
    return finish(reverb(stereo(rumble + suck + whine, 0.5), 1.2, 0.25), 0.85)


def cut_boom():
    """차원 절단이 터질 때: 공간이 찢어지는 굉음."""
    blast = boom(3.0, 80, 26, 1.0, 1.0)
    tear = svf(white(0.8), curve(0.8, ((0, 9000), (1, 600))), 0.9) * env(0.8, 0.002, 0.2) * 0.8
    ring = katana_ring(2.5, 2200, 1.0, 1.0) * 0.18
    return finish(reverb(stereo(mix((blast, 0, 1), (tear, 0, 1), (ring, 0, 1)), 0.7), 2.4, 0.3), 0.97)


def bullet_time():
    """불릿 타임이 걸릴 때: 시간이 '우웅' 하고 늘어지며 심장이 크게 뛴다."""
    sec = 1.6
    slow = svf(white(sec), curve(sec, ((0, 4000), (0.4, 500), (1, 300))), 2) * env(sec, 0.02, 0.35) * 0.5
    sub = sine(curve(sec, ((0, 90), (1, 40))), sec) * env(sec, 0.05, 0.5) * 0.5
    beat1 = thump(0.3, 70, 45, 0.08, 0) * 0.9
    beat2 = thump(0.3, 65, 42, 0.08, 0) * 0.7
    return finish(reverb(stereo(mix((slow, 0, 1), (sub, 0, 1), (beat1, 0.25, 1), (beat2, 0.52, 1)), 0.5), 1.5, 0.3), 0.85)


def coin():
    """동전이 짤랑이는 소리."""
    f = rng.uniform(3600, 4400)
    a = modal(0.4, [(f, 1, 0.09), (f * 1.52, 0.6, 0.06), (f * 2.13, 0.4, 0.04), (f * 0.63, 0.3, 0.05)])
    g = f * rng.uniform(1.06, 1.14)
    b = modal(0.4, [(g, 1, 0.07), (g * 1.48, 0.5, 0.05)]) * 0.6
    return finish(reverb(stereo(mix((a, 0, 1), (b, rng.uniform(0.03, 0.06), 1)), 0.4), 0.5, 0.15), 0.4)


def heal():
    """HP가 차오를 때: 고토 두 음과 은은한 종."""
    notes = koto_run((587, 880), 0.09, 1.2, 0.6)
    glow = bell(1760, 1.4, 0.6) * 0.15
    return finish(reverb(stereo(mix((notes, 0, 1), (glow, 0.1, 1)), 0.5), 1.2, 0.3), 0.6)


# 히라조시 음계(D, Eb, G, A, Bb)
HIRAJOSHI = (293.7, 311.1, 392.0, 440.0, 466.2, 587.3, 622.3, 784.0, 880.0, 932.3, 1174.7)


def ui_move():
    """메뉴에서 고르는 칸이 옮겨질 때: 나무를 가볍게 두드리는 '톡'."""
    return finish(reverb(mix((rim(0.2, 1500), 0, 0.6), (modal(0.15, [(2300, 0.4, 0.015)]), 0)), 0.3, 0.08), 0.35)


def ui_select():
    """결정: 고토 한 음과 나무 딱따기."""
    note = pluck(587.3, 1.2, 0.996, 0.7)
    clap = rim(0.3, 1100) * 0.5
    return finish(reverb(mix((clap, 0, 1), (note, 0.005, 1)), 0.8, 0.2), 0.55)


def ui_back():
    note = pluck(392.0, 0.9, 0.995, 0.5)
    return finish(reverb(mix((rim(0.25, 900), 0, 0.4), (note, 0, 0.8)), 0.6, 0.18), 0.45)


def ui_deny():
    """살 수 없을 때: 눌린 줄을 퉁긴 듯 둔하게 '퉁'."""
    a = pluck(155.6, 0.5, 0.97, 0.2)
    b = pluck(146.8, 0.5, 0.97, 0.2)
    return finish(reverb(mix((a, 0, 1), (b, 0.07, 0.8)), 0.4, 0.12), 0.5)


def ui_start():
    """게임 시작: 큰 북 한 번과 고토가 위로 흩뿌려진다."""
    drum = taiko(70, 2.0, 0.8)
    run = koto_run(HIRAJOSHI[2:9], 0.055, 1.4)
    return finish(reverb(stereo(mix((drum, 0, 1), (run, 0.05, 0.45)), 0.5), 1.8, 0.3), 0.9)


def upgrade():
    """강화: 고토가 차례로 올라가고 금빛 종이 울린다."""
    run = koto_run(HIRAJOSHI[3:10], 0.06, 1.4, 0.8)
    chime = bell(1760, 2.0, 1.0) * 0.25
    sparkle = svf(white(1.0), curve(1.0, ((0, 4000), (1, 9000))), 6) * env(1.0, 0.3, 0.3) * 0.12
    return finish(reverb(stereo(mix((run, 0, 1), (chime, 0.4, 1), (sparkle, 0.1, 1)), 0.6), 1.6, 0.3), 0.75)


def skill_learn():
    """스킬을 배울 때: 북, 징, 고토가 함께 울린다."""
    drum = taiko(75, 2.0, 0.7)
    shimmer = gong_rec(0, 3.0, 1.3)
    run = koto_run(HIRAJOSHI[4:], 0.05, 1.5, 0.8)
    out = mix((stereo(drum), 0, 0.9), (shimmer, 0.02, 0.5), (stereo(run, 0.5), 0.08, 0.5))
    return finish(reverb(out, 1.8, 0.25), 0.9)


def thunder():
    """천둥: 하늘이 '콰광' 갈라지고 멀리까지 우르릉 울린다."""
    sec = 4.5
    t = tvec(sec)
    crack = svf(white(sec), curve(sec, ((0, 5000), (0.05, 1500), (1, 200))), 0.8, 'lp') * np.exp(-t / 0.15) * 1.2
    rumble = lp(brown(sec), 180) * (np.exp(-t / 1.4) * (0.6 + 0.4 * lp(rng.standard_normal(len(t)), 3) * 8))
    rolls = sum(lp(brown(sec), 300) * np.exp(-np.maximum(t - d, 0) / 0.5) * (t > d) * rng.uniform(0.3, 0.7) for d in rng.uniform(0.2, 2.0, 3))
    return finish(reverb(stereo(crack + rumble + rolls * 0.6, 0.9), 2.5, 0.4), 0.9)


def rain_loop():
    """빗소리. 굵은 빗방울이 땅과 돌에 떨어지고 그 뒤로 빗줄기가 쏴아 이어진다. 끊김 없이 되풀이된다."""
    sec = 10.0
    bed = bp(pink(sec), 400, 7000) * 0.5 + lp(brown(sec), 300) * 0.25
    drops = silence(sec)
    times = rng.uniform(0, sec, 2600)
    for t0 in times:
        f = rng.uniform(1800, 6000)
        d = mix((modal(0.03, [(f, 1, 0.004)]), 0), (hp(white(0.01), 2000) * decay(0.01, 0.0015), 0, 0.5))
        i = int(t0 * SR)
        end = min(len(drops), i + len(d))
        drops[i:end] += d[:end - i] * rng.uniform(0.05, 0.4)
    out = stereo(bed + drops, 1.0)
    xf = n_of(1.0)
    head = out[:xf].copy()
    out = out[xf:]
    out[-xf:] = out[-xf:] * np.sqrt(np.linspace(1, 0, xf))[:, None] + head * np.sqrt(np.linspace(0, 1, xf))[:, None]
    return out * (0.5 / np.abs(out).max())


def portal_open():
    """포털이 열릴 때: 공간이 소용돌이치며 부풀어 오르다 '펑' 하고 뚫린다. 펑은 config.PORTAL_OPEN_SOUND_LEAD에 터진다."""
    sec = 1.6
    t = tvec(sec)
    swirl = svf(white(sec), 900 + 600 * np.sin(2 * np.pi * curve(sec, ((0, 1), (1, 6))).cumsum() / SR), 4) * (t / sec) ** 1.5
    drone = hum(sec, 73, 2) * (t / sec) * 0.4
    burst = boom(1.2, 110, 40, 0.3, 0.8) * 0.6
    out = mix((swirl, 0, 0.6), (drone, 0, 1), (burst, sec - 0.05, 1))
    return finish(reverb(stereo(out, 0.8), 1.8, 0.3), 0.85)


def portal_enter():
    """포털로 들어갈 때: 몸이 빨려 들어가며 소리가 멀어진다."""
    suck = swell(0.6, 300, 6000, 2)
    fall = svf(white(0.9), curve(0.9, ((0, 6000), (1, 200))), 2) * env(0.9, 0.01, 0.3)
    return finish(reverb(stereo(mix((suck, 0, 0.8), (fall, 0.58, 1)), 0.8), 2.0, 0.4), 0.75)


def gate_open():
    """무거운 성문이 '그그긍' 하고 열린다."""
    sec = 2.6
    t = tvec(sec)
    grind = lp(brown(sec), 400) * (0.6 + 0.4 * (lp(rng.standard_normal(len(t)), 25) > 0)) * env(sec, 0.3, 1.2)
    creak = svf(saw(curve(sec, ((0, 55), (1, 42))), sec, 25), 600 + 200 * np.sin(t * 7), 6) * env(sec, 0.4, 1.0) * 0.4
    thud = thump(0.8, 70, 35, 0.25, 0.3)
    return finish(reverb(stereo(mix((grind, 0, 1), (creak, 0, 1), (thud, sec - 0.3, 1.2)), 0.6), 1.6, 0.3), 0.85)


def seal_break():
    """봉인 장벽이 깨질 때: 유리처럼 금이 가다 와르르 부서지고 마력이 터진다."""
    crack = metal_clang(0.6, 2100, 0.1, 1.2) * 0.5
    shards = silence(1.5)
    for _ in range(40):
        f = rng.uniform(1800, 8000)
        shards = mix((shards, 0, 1), (modal(0.3, [(f, 1, 0.05), (f * 1.37, 0.6, 0.03)]), rng.uniform(0.05, 0.6), rng.uniform(0.1, 0.5)))[:len(shards)]
    blast = boom(1.6, 90, 35, 0.6, 0.8) * 0.6
    return finish(reverb(stereo(mix((crack, 0, 1), (shards, 0.05, 1), (blast, 0.05, 1)), 0.8), 1.8, 0.3), 0.95)


def rock_fall():
    """돌덩이가 떨어져 부서진다."""
    return finish(reverb(stereo(mix((thump(0.6, 90, 40, 0.12, 0.6), 0, 1.2), (rocks(1.2, 50, 1.0), 0.01, 1)), 0.5), 1.0, 0.2), 0.85)


def boulder():
    """큰 바위가 굴러온다."""
    sec = 1.8
    t = tvec(sec)
    roll = lp(brown(sec), 220) * (0.7 + 0.3 * np.sin(2 * np.pi * 6 * t)) * env(sec, 0.2, 0.9)
    knocks = rocks(sec, 18, 0.3) * 0.6
    return finish(reverb(stereo(roll + knocks, 0.5), 1.0, 0.2), 0.8)


def portcullis():
    """쇠창살 문이 '쿵' 내려꽂힌다."""
    clang = metal_clang(1.4, 320, 0.6, 1.0)
    slam = thump(0.6, 80, 40, 0.15, 0.6)
    chain = grains(0.5, 200, 2000, 7000, 0.004) * decay(0.5, 0.15)
    return finish(reverb(stereo(mix((chain, 0, 0.8), (clang, 0.35, 0.7), (slam, 0.35, 1.2)), 0.5), 1.4, 0.25), 0.9)


def pendulum():
    """거대한 진자 칼날이 '부웅' 하고 지나간다."""
    swoop = whoosh(0.9, ((0, 200), (0.5, 900), (1, 250)), q=1.2, peak=0.5, sharp=1.6, body=1.0)
    return finish(reverb(pan_sweep(swoop, -0.6, 0.6), 0.9, 0.2), 0.7)


def zap_hit():
    """전기에 감전될 때 '지직' 튀는 소리."""
    return finish(reverb(stereo(mix((zap(0.45, 110), 0, 1), (thump(0.2, 140, 70, 0.04, 0.4), 0, 0.6)), 0.4), 0.6, 0.15), 0.8)


def plasma_shot():
    """마력 탄이 날아가기 시작할 때 '퓨웅'."""
    sec = 0.45
    tone = sine(curve(sec, ((0, 1400), (1, 300))), sec) * env(sec, 0.005, 0.12) * 0.4
    fizz = svf(white(sec), curve(sec, ((0, 6000), (1, 1500))), 3) * env(sec, 0.005, 0.1) * 0.6
    return finish(reverb(stereo(tone + fizz, 0.4), 0.7, 0.2), 0.55)


def magic_burst():
    """마력 탄이 터질 때."""
    pop = boom(0.9, 150, 60, 0.2, 1.0) * 0.6
    fizz = svf(white(0.6), curve(0.6, ((0, 8000), (1, 2000))), 3) * env(0.6, 0.003, 0.15)
    return finish(reverb(stereo(mix((pop, 0, 1), (fizz, 0, 0.7)), 0.5), 1.0, 0.25), 0.8)


def explosion():
    return finish(reverb(stereo(boom(2.4, 75, 28, 1.0, 1.0), 0.6), 1.8, 0.25), 0.95)


def fire_burst():
    """불기둥이 '화르륵' 솟는다."""
    return finish(reverb(stereo(mix((fire_roar(1.3, 1.6), 0, 1), (thump(0.4, 90, 45, 0.1, 0.3), 0, 0.6)), 0.6), 1.0, 0.2), 0.85)


def chest_open():
    """나무 상자가 삐걱 열리고 금화가 반짝인다."""
    creak = svf(saw(curve(0.6, ((0, 180), (1, 240))), 0.6, 20), curve(0.6, ((0, 700), (1, 1200))), 8) * env(0.6, 0.15, 0.2) * 0.5
    lid = thump(0.3, 200, 120, 0.04, 0.5) * 0.7
    shine = koto_run((880, 1174.7, 1760), 0.07, 1.2, 0.8) * 0.5
    coins = mix(*[(coin(), 0.5 + i * 0.05, 0.4) for i in range(4)])
    return finish(reverb(mix((stereo(creak), 0, 1), (stereo(lid), 0.55, 1), (stereo(shine), 0.6, 1), (coins, 0, 1)), 1.0, 0.25), 0.85)


def bones(sec=0.9, rate=40):
    out = silence(sec)
    for t0 in np.sort(rng.uniform(0, sec * 0.7, int(rate * sec))):
        f = rng.uniform(900, 2400)
        knock = mix((modal(0.06, [(f, 1, 0.01), (f * 2.3, 0.5, 0.006)]), 0), (hp(white(0.006), 1500) * decay(0.006, 0.001), 0))
        out = mix((out, 0, 1), (knock, t0, rng.uniform(0.2, 1)))[:len(out)]
    return out


def skeleton_rise():
    """해골이 바닥에서 '달그락' 거리며 일어난다."""
    dirt = rocks(0.8, 20, 0.6) * 0.4
    return finish(reverb(stereo(mix((dirt, 0, 1), (bones(1.0, 35), 0.15, 1)), 0.5), 1.0, 0.3), 0.7)


def skeleton_die():
    """해골이 베여 와르르 무너진다."""
    return finish(reverb(stereo(mix((flesh_cut(0), 0, 0.6), (bones(0.8, 70), 0.02, 1)), 0.5), 0.9, 0.25), 0.8)


def fountain():
    """분수의 물을 마셔 HP를 채운다: 물이 찰랑이고 맑은 종이 울린다."""
    splash = grains(0.6, 120, 600, 4000, 0.008) * env(0.6, 0.01, 0.2) * 2
    chime = bell(1318.5, 2.0, 0.9) * 0.3
    return finish(reverb(stereo(mix((splash, 0, 1), (chime, 0.1, 1), (heal(), 0, 0.5)), 0.6), 1.4, 0.3), 0.7)


def relic():
    """빛을 흡수할 때: 합창과 종이 부풀며 몸에 스며든다."""
    voices = choir((330, 440, 554), 3.0, 1.2, 1.0)
    bells = sum(bell(f, 2.5, 1.0) * 0.25 for f in (880, 1108, 1319))
    rise = swell(1.2, 200, 4000, 2) * 0.3
    return finish(reverb(stereo(mix((rise, 0, 1), (voices, 0, 0.6), (bells, 1.0, 1)), 0.8), 2.4, 0.4), 0.85)


def evolve():
    """힘을 흡수해 다음 모습으로 바뀔 때: 큰 북과 징, 빛이 터지는 소리."""
    drum = taiko(58, 2.5, 1.1)
    gong = gong_rec(3, 6.0, 0.9)
    shine = swell(0.6, 400, 6000, 2) * 0.4
    out = mix((stereo(shine), 0, 1), (stereo(drum), 0.55, 1), (gong, 0.55, 0.6), (stereo(choir((294, 440, 587), 3.0, 0.4, 1.5), 0.8), 0.55, 0.35))
    return finish(reverb(out, 2.2, 0.3), 0.95)


def spirit_chime():
    """길잡이 혼령이 다음 문으로 이끌 때 울리는 맑은 방울."""
    return finish(reverb(stereo(mix((bell(1760, 1.4, 0.5) * 0.5, 0, 1), (bell(2349, 1.2, 0.4) * 0.3, 0.12, 1)), 0.7), 1.6, 0.45), 0.4)


def barrier_drop():
    """결계가 꺼지며 바닥이 무너져 떨어진다."""
    crack = seal_break()
    fall = svf(white(1.6), curve(1.6, ((0, 3000), (1, 250))), 1.5) * env(1.6, 0.1, 0.6) * 0.6
    return finish(reverb(mix((crack, 0, 1), (stereo(fall, 0.6), 0.4, 1)), 1.5, 0.3), 0.95)


def tear():
    """공간을 찢고 들어가거나 나올 때."""
    rip = svf(white(0.9), curve(0.9, ((0, 400), (0.5, 6000), (1, 1500))), 1.6) * env(0.9, 0.4, 0.15, 1.5)
    drone = hum(1.2, 58, 2.5) * env(1.2, 0.3, 0.4) * 0.5
    return finish(reverb(stereo(mix((rip, 0, 1), (drone, 0, 1)), 0.8), 1.8, 0.35), 0.85)


def enemy_swing():
    """적 검사가 크게 내려베는 칼바람. 플레이어의 칼보다 무겁고 낮다."""
    air = whoosh(0.3, ((0, 400), (0.55, 2200), (1, 700)), q=1.5, peak=0.55, sharp=2.2, body=0.7)
    return finish(reverb(stereo(air, 0.3), 0.6, 0.15), 0.7)


def heavy_swing():
    """대검이나 망치가 크게 휘둘러진다."""
    air = whoosh(0.5, ((0, 150), (0.6, 1100), (1, 300)), q=1.1, peak=0.6, sharp=2.0, body=1.2)
    return finish(reverb(stereo(air, 0.4), 0.8, 0.2), 0.8)


def slam():
    """망치나 대검이 땅을 '쾅' 내려찍는다."""
    hit = thump(0.8, 85, 32, 0.2, 1.0) * 1.3
    crack = rocks(1.0, 45, 1.0) * 0.7
    blast = boom(1.2, 70, 30, 0.4, 0.5) * 0.5
    return finish(reverb(stereo(mix((hit, 0, 1), (crack, 0.005, 1), (blast, 0, 1)), 0.5), 1.3, 0.25), 0.95)


def shockwave():
    """바닥을 타고 달려가는 충격파."""
    sec = 1.0
    rush = svf(brown(sec), curve(sec, ((0, 900), (1, 250))), 0.9, 'lp') * env(sec, 0.02, 0.35) * 1.3
    grit = grains(sec, 140, 800, 5000, 0.004) * env(sec, 0.02, 0.3) * 1.5
    return finish(reverb(pan_sweep(rush + grit, -0.3, 0.3), 0.9, 0.2), 0.8)


def quake():
    """땅이 갈라지며 바위가 솟는다."""
    rumble = lp(brown(1.6), 120) * env(1.6, 0.3, 0.6) * 1.5
    spikes = mix(*[(rocks(0.7, 30, 0.6), 0.55 + i * 0.05, 0.6) for i in range(3)], (thump(0.5, 100, 45, 0.1, 0.7), 0.55, 1))
    return finish(reverb(stereo(mix((rumble, 0, 1), (spikes, 0, 1)), 0.6), 1.3, 0.25), 0.9)


def charge_rush():
    """육중한 몸이 땅을 울리며 돌진한다."""
    steps = mix(*[(thump(0.3, 80, 40, 0.07, 0.4), i * 0.16, 0.9) for i in range(6)])
    dust = bp(pink(1.1), 200, 1500) * env(1.1, 0.1, 0.5) * 0.4
    return finish(reverb(stereo(mix((steps, 0, 1), (dust, 0, 1)), 0.4), 0.9, 0.2), 0.85)


def boss_hit():
    """보스를 벨 때: 두꺼운 갑옷과 몸을 '퍽' 하고 베어 낸다."""
    cut = flesh_cut(0.5)
    plate = metal_clang(0.5, rng.uniform(500, 650), 0.12, 0.6) * 0.35
    weight = thump(0.4, 90, 40, 0.1, 0.3)
    return finish(reverb(stereo(mix((cut, 0, 1), (plate, 0, 1), (weight, 0, 0.9)), 0.4), 0.8, 0.18), 0.9)


def boss_block():
    """보스가 방패나 막으로 베기를 튕겨 낸다: 묵직한 '깡'."""
    clang = metal_clang(1.3, 620, 0.6, 1.0)
    push = thump(0.4, 110, 55, 0.08, 0.4)
    return finish(reverb(stereo(mix((clang, 0, 1), (push, 0, 0.8)), 0.4), 1.2, 0.25), 0.9)


def rage():
    """보스가 분노해 힘이 폭주한다: 낮은 포효와 불길."""
    sec = 2.2
    t = tvec(sec)
    pulses = saw(curve(sec, ((0, 70), (0.3, 95), (1, 60))) * (1 + 0.02 * np.sin(2 * np.pi * 23 * t)), sec, 40)
    growl = formant(pulses, ((400, 200, 1.0), (900, 250, 0.6), (2300, 400, 0.25))) * env(sec, 0.15, 0.9)
    growl = saturate(growl * 3, 2.5)
    flames = fire_roar(sec, 1.5) * 0.6
    sub = boom(sec, 60, 30, 0.2, 0.3) * 0.5
    return finish(reverb(stereo(mix((growl, 0, 1), (flames, 0.1, 1), (sub, 0, 1)), 0.6), 1.8, 0.3), 0.95)


def boss_death():
    """보스가 쓰러질 때: 거대한 폭발과 오래 남는 울림."""
    blast = boom(4.0, 65, 24, 1.0, 1.0)
    gong = gong_rec(3, 5.0, 0.8)
    ring = katana_ring(3.0, 2300, 1.0, 1.2) * 0.15
    return finish(reverb(mix((stereo(blast, 0.6), 0, 1), (gong, 0.05, 0.45), (stereo(ring), 0, 1)), 2.8, 0.3), 0.97)


def boss_intro(stage):
    """보스 등장. 스테이지마다 다르다.
    1(봉인의 수문장): 큰 북 세 번과 낮은 금관이 부풀고 징이 울린다. 묵직한 성의 수문장.
    2(여우 무녀): 신사의 방울과 고토가 흘러내리고, 거꾸로 빨려드는 바람 끝에 북과 징이 울린다. 요사스럽다.
       북과 징은 여우불이 모여 터지는 1.3초(config.WITCH_APPEAR_GATHER)에 울린다.
    3(심연의 집행자): 쇠를 긁는 소리와 거꾸로 부푸는 굉음 끝에 일그러진 북이 두 번 내리친다. 어둡고 거칠다.
       첫 북은 등장 연출(config.BOSS_INTRO_TIME)이 끝나기 전인 1초에 울린다."""
    if stage == 1:
        drums = mix((taiko(52, 2.6, 1.2), 0, 1), (taiko(56, 2.6, 1.2), 0.42, 0.85), (taiko(50, 3.0, 1.4), 0.84, 1.2))
        horns = brass((55, 82.4, 110), 3.6, 1.2, 1.2)
        gong = gong_rec(3, 7.0, 0.85)
        out = mix((stereo(drums, 0.3), 0, 1), (stereo(horns, 0.7), 0.5, 0.55), (gong, 0.84, 0.75))
        return finish(reverb(out, 2.6, 0.3), 0.97)
    if stage == 2:
        bells = suzu(1.3, 15, 0.8)
        fall = koto_run(tuple(reversed(HIRAJOSHI[3:])), 0.06, 1.6, 0.8)
        rise = swell(1.1, 150, 4500, 2.5) * 0.5
        voices = choir((293.7, 440, 622.3), 3.0, 1.0, 1.5, 'o') * 0.35
        drum = taiko(64, 2.6, 1.1)
        gong = gong_rec(0, 4.0, 1.25)
        out = mix((stereo(bells, 0.8), 0, 0.7), (stereo(fall, 0.6), 0.15, 0.6), (stereo(rise, 0.5), 0.2, 1), (stereo(voices, 0.8), 0.5, 1),
                  (stereo(drum, 0.3), 1.3, 1.1), (gong, 1.3, 0.6))
        return finish(reverb(out, 2.8, 0.35), 0.95)
    scrape = svf(white(1.0), curve(1.0, ((0, 1500), (1, 3500))), 7) * env(1.0, 0.6, 0.2, 1.2) * 0.4
    grind = metal_clang(1.2, 230, 0.8, 0.6) * 0.4
    rise = swell(1.0, 60, 2500, 1.2) + lp(brown(1.0), 120) * np.linspace(0, 1, n_of(1.0)) ** 2
    hits = mix((saturate(taiko(45, 3.0, 1.4), 2.5), 0, 1), (saturate(taiko(42, 3.5, 1.6), 2.5), 0.5, 1.2))
    horns = brass((41.2, 61.7, 87.3), 3.0, 0.3, 1.5) * 0.5
    gong = gong_rec(3, 6.0, 0.7)
    out = mix((stereo(scrape, 0.6), 0, 1), (stereo(grind, 0.5), 0.15, 1), (stereo(rise, 0.6), 0, 0.7), (stereo(hits, 0.3), 1.0, 1.1),
              (stereo(horns, 0.7), 1.0, 1), (gong, 1.0, 0.55))
    return finish(reverb(out, 2.8, 0.3), 0.98)


def midboss_intro():
    """빗자루 마녀가 나타날 때: 마력이 빨려 들고 반짝이다 북이 울린다. 장난스럽고 요사스럽다."""
    rise = swell(1.0, 300, 6000, 3) * 0.5
    sparkle = suzu(1.2, 10, 0.6) * 0.4
    run = koto_run(HIRAJOSHI[5:], 0.045, 1.2, 0.9) * 0.4
    drum = taiko(70, 2.0, 0.9)
    out = mix((stereo(rise), 0, 1), (stereo(sparkle, 0.8), 0.4, 1), (stereo(run, 0.5), 0.6, 1), (stereo(drum, 0.3), 1.0, 1))
    return finish(reverb(out, 2.0, 0.3), 0.9)


def lord_intro():
    """검귀가 뛰어들어 착지할 때: 천둥과 함께 큰 북이 내리친다."""
    sky = thunder()
    drum = mix((taiko(50, 2.8, 1.3), 0, 1.2), (taiko(55, 2.4, 1.0), 0.3, 0.8))
    return finish(mix((sky, 0, 0.6), (stereo(drum, 0.3), 0.15, 1)), 0.97)


def final_reveal():
    """최종 보스가 본모습을 드러낼 때: 낮은 합창이 부풀고 징이 낮게 깔린다."""
    voices = choir((73.4, 110, 146.8, 174.6), 5.0, 1.5, 2.0, 'o')
    gong = gong_rec(3, 8.0, 0.6)
    sub = boom(3.0, 55, 25, 0.1, 0.2) * 0.6
    out = mix((stereo(voices, 0.8), 0, 0.7), (gong, 0.2, 0.7), (stereo(sub), 0, 1))
    return finish(reverb(out, 3.2, 0.35), 0.95)


def final_ignite():
    """최종 보스가 칼을 바닥에 내리꽂아 화로가 붉게 붙을 때: 칼끝이 땅에 박히는 쇳소리, 큰 북, 징, 불길."""
    stab = metal_clang(1.5, 520, 0.8, 1.2) * 0.6
    drums = mix((taiko(48, 3.0, 1.5), 0, 1.3), (taiko(48, 3.0, 1.5), 0.32, 1.0))
    gong = gong_rec(3, 8.0, 0.75)
    fire = fire_roar(2.0, 2.0) * 0.6
    out = mix((stereo(stab), 0, 1), (stereo(drums, 0.3), 0, 1), (gong, 0.02, 0.8), (stereo(fire, 0.6), 0.1, 1))
    return finish(reverb(out, 3.0, 0.3), 0.98)


def standoff():
    """매복한 검사들과 마주 설 때: 바람이 스치고 칼집을 쥐는 소리."""
    wind = svf(pink(2.0), curve(2.0, ((0, 400), (0.5, 900), (1, 500))), 2) * env(2.0, 0.6, 0.8) * 0.6
    grip = metal_clang(0.4, 2200, 0.06, 0.3) * 0.5
    drum = taiko(60, 2.0, 0.8) * 0.8
    return finish(reverb(stereo(mix((wind, 0, 1), (grip, 0.9, 1), (drum, 1.1, 1)), 0.6), 1.6, 0.3), 0.8)


def clash_hit(level):
    """검귀의 참격을 맞받아칠 때 칼과 기가 부딪히는 소리. 맞출수록 높고 크다."""
    clang = metal_clang(1.0, 900 * 1.12 ** level, 0.45, 1.0)
    surge = fire_roar(0.6, 1.0) * 0.4
    return finish(reverb(stereo(mix((clang, 0, 1), (surge, 0, 1)), 0.5), 1.0, 0.25), 0.8 + 0.05 * level)


def talisman():
    """부적이 날아간다: 종이가 '팔락' 하고 바람을 가른다."""
    flap = cloth(0.25, 1500, 6000, flutter=0.7, flutter_hz=38, crackle=1.2, rub=0) * env(0.25, 0.02, 0.06)
    air = whoosh(0.3, ((0, 1500), (0.4, 4500), (1, 2000)), q=2, peak=0.35) * 0.5
    return finish(reverb(stereo(mix((flap, 0, 1), (air, 0, 1)), 0.4), 0.7, 0.2), 0.55)


def foxfire():
    """여우불이 '화륵' 일어 날아간다."""
    flame = fire_roar(0.8, 1.0)
    tone = sine(curve(0.8, ((0, 600), (1, 900))), 0.8) * env(0.8, 0.05, 0.2) * 0.12
    return finish(reverb(stereo(mix((flame, 0, 1), (tone, 0, 1)), 0.5), 1.0, 0.3), 0.65)


def summon():
    """소환진이 그려지며 마력이 웅웅거린다."""
    sec = 1.6
    drone = hum(sec, 87.3, 3.0) * env(sec, 0.4, 0.6) * 0.6
    chime = suzu(1.2, 8, 0.4) * 0.3
    swirl = svf(white(sec), curve(sec, ((0, 800), (1, 3000))), 5) * env(sec, 0.6, 0.4) * 0.3
    return finish(reverb(stereo(mix((drone, 0, 1), (chime, 0, 1), (swirl, 0, 1)), 0.7), 1.6, 0.35), 0.7)


def seal_strike():
    """봉인 부적이 내리꽂혀 빛기둥이 솟는다."""
    thunk = thump(0.4, 160, 70, 0.08, 0.8)
    pillar = svf(white(1.0), curve(1.0, ((0, 1000), (0.2, 5000), (1, 2500))), 3) * env(1.0, 0.05, 0.3) * 0.5
    return finish(reverb(stereo(mix((thunk, 0, 1), (pillar, 0.03, 1), (bell(880, 1.2, 0.4) * 0.2, 0.03, 1)), 0.5), 1.2, 0.3), 0.8)


def fox_pounce():
    """영혼 여우가 '휙' 하고 덮쳐 온다."""
    leap = whoosh(0.35, ((0, 700), (0.6, 3000), (1, 1200)), q=1.4, peak=0.6, body=0.6)
    return finish(reverb(stereo(leap, 0.4), 0.7, 0.2), 0.6)


def meteor():
    """하늘에서 불덩이가 '쉬이익' 떨어져 '쾅' 터진다."""
    fall = svf(white(1.0), curve(1.0, ((0, 5000), (1, 900))), 2) * np.linspace(0.2, 1, n_of(1.0)) ** 2 * 0.8
    blast = boom(1.8, 80, 30, 0.8, 1.0)
    return finish(reverb(stereo(mix((fall, 0, 1), (blast, 0.95, 1)), 0.6), 1.6, 0.25), 0.95)


def punch():
    """불타는 주먹이 '퍽' 꽂힌다."""
    hit = thump(0.4, 120, 50, 0.07, 1.0) * 1.3
    flame = fire_roar(0.4, 1.0) * 0.4
    return finish(reverb(stereo(mix((hit, 0, 1), (flame, 0, 1), (whoosh(0.12, ((0, 800), (1, 2500)), 1.2, 0.9) * 0.4, 0, 1)), 0.4), 0.8, 0.2), 0.9)


def sword_shatter():
    """대검이 산산조각 난다: 쇠가 깨지고 파편이 흩어진다."""
    crack = metal_clang(1.6, 480, 0.4, 1.5)
    shards = silence(1.5)
    for _ in range(30):
        f = rng.uniform(1500, 6000)
        shards = mix((shards, 0, 1), (metal_clang(0.4, f, 0.08, 0.3), rng.uniform(0.02, 0.8), rng.uniform(0.1, 0.4)))[:len(shards)]
    blast = boom(2.0, 70, 26, 0.5, 0.8) * 0.6
    return finish(reverb(stereo(mix((crack, 0, 1), (shards, 0.03, 1), (blast, 0, 1)), 0.7), 2.0, 0.3), 0.97)


def duel_clash():
    """잔상 섬광전에서 칼이 맞부딪힐 때: 날카롭게 '챙' 하고 빛이 튄다."""
    clang = metal_clang(1.2, 1350, 0.55, 1.2)
    ring = katana_ring(1.4, 2800, 1.0, 0.5) * 0.3
    zip_ = whoosh(0.15, ((0, 1500), (1, 8000)), q=2, peak=0.9) * 0.4
    return finish(reverb(stereo(mix((zip_, 0, 1), (clang, 0.12, 1), (ring, 0.12, 1)), 0.5), 1.4, 0.3), 0.9)


def streak():
    """보이지 않는 검사들이 스쳐 지나가는 빛줄기."""
    return finish(reverb(pan_sweep(whoosh(0.18, ((0, 2000), (0.5, 7000), (1, 3000)), q=2.5, peak=0.5) * 0.5, -0.7, 0.7), 0.6, 0.2), 0.4)


def beat_don():
    """심연의 시련에서 센박마다 울리는 북 가운데 소리."""
    return finish(reverb(stereo(taiko(66, 1.6, 0.7), 0.3), 1.2, 0.2), 0.85)


def beat_ka():
    """여린박에 울리는 북 테두리 소리."""
    return finish(reverb(stereo(rim(0.4, 720), 0.3), 0.9, 0.2), 0.6)


def heartbeat():
    return finish(mix((thump(0.3, 60, 40, 0.08, 0), 0, 1), (thump(0.3, 55, 38, 0.08, 0), 0.24, 0.7)), 0.8)


def abyss_rise():
    """심연의 어둠이 뒤에서 솟아오른다."""
    sec = 2.5
    rumble = lp(brown(sec), 100) * env(sec, 0.8, 1.0) * 1.5
    voices = choir((55, 58.3, 82.4), sec, 1.0, 1.0, 'o') * 0.4
    return finish(reverb(stereo(mix((rumble, 0, 1), (voices, 0, 1)), 0.7), 2.2, 0.35), 0.9)


def game_over():
    """쓰러졌을 때: 큰 북 한 번과 고토가 낮게 흘러내린다."""
    drum = taiko(50, 2.8, 1.3)
    fall = koto_run((587.3, 466.2, 440.0, 392.0, 311.1, 293.7), 0.22, 2.0, 0.5)
    return finish(reverb(stereo(mix((drum, 0, 1), (fall, 0.4, 0.6)), 0.6), 2.4, 0.35), 0.9)


def victory():
    """클리어: 큰 북 둘, 징, 고토가 밝게 올라간다."""
    drums = mix((taiko(60, 2.4, 1.0), 0, 1), (taiko(60, 2.4, 1.0), 0.28, 0.8))
    gong = gong_rec(3, 6.0, 1.0)
    run = koto_run(HIRAJOSHI[2:], 0.06, 1.6, 0.9)
    out = mix((stereo(drums, 0.3), 0, 1), (gong, 0.28, 0.6), (stereo(run, 0.6), 0.3, 0.5))
    return finish(reverb(out, 2.4, 0.3), 0.95)


SFX = {
    'jump': (jump, 3), 'jump_air': (jump_air, 2), 'land': (land, 3), 'land_heavy': (land_heavy, 1), 'slide': (slide, 1),
    'gravity_flip': (gravity_flip, 1), 'swing': (swing, 3), 'hit': (hit, 3), 'kill': (kill, 3), 'kill_spirit': (kill_spirit, 2),
    'kill_perfect': (kill_perfect, 1), 'dash': (dash, 2), 'blink': (blink, 1), 'guard': (guard, 1), 'block': (block, 3), 'parry': (parry, 1),
    'hurt': (hurt, 2), 'miss': (miss, 1), 'wave_charge': (wave_charge_loop, 1), 'wave_level': (wave_level, 3), 'wave_release': (wave_release, 3),
    'iai_draw': (iai_draw, 1), 'iai_sheathe': (iai_sheathe, 1), 'iai_slice': (iai_slice, 1), 'iai_echo': (iai_echo, 1),
    'shield_on': (shield_on, 1), 'shield_block': (shield_block, 1), 'shield_off': (shield_off, 1), 'revive': (revive, 1),
    'cut_charge': (cut_charge, 1), 'cut_boom': (cut_boom, 1), 'bullet_time': (bullet_time, 1), 'coin': (coin, 3), 'heal': (heal, 1),
    'ui_move': (ui_move, 1), 'ui_select': (ui_select, 1), 'ui_back': (ui_back, 1), 'ui_deny': (ui_deny, 1), 'ui_start': (ui_start, 1),
    'upgrade': (upgrade, 1), 'skill_learn': (skill_learn, 1), 'thunder': (thunder, 2), 'rain': (rain_loop, 1),
    'portal_open': (portal_open, 1), 'portal_enter': (portal_enter, 1), 'gate_open': (gate_open, 1), 'seal_break': (seal_break, 1),
    'rock_fall': (rock_fall, 1), 'boulder': (boulder, 1), 'portcullis': (portcullis, 1), 'pendulum': (pendulum, 1), 'zap': (zap_hit, 1),
    'plasma_shot': (plasma_shot, 1), 'magic_burst': (magic_burst, 1), 'explosion': (explosion, 1), 'fire_burst': (fire_burst, 1),
    'chest_open': (chest_open, 1), 'skeleton_rise': (skeleton_rise, 1), 'skeleton_die': (skeleton_die, 1), 'fountain': (fountain, 1),
    'relic': (relic, 1), 'evolve': (evolve, 1), 'spirit_chime': (spirit_chime, 1), 'barrier_drop': (barrier_drop, 1), 'tear': (tear, 1),
    'enemy_swing': (enemy_swing, 2), 'heavy_swing': (heavy_swing, 1), 'slam': (slam, 1), 'shockwave': (shockwave, 1), 'quake': (quake, 1),
    'charge_rush': (charge_rush, 1), 'boss_hit': (boss_hit, 2), 'boss_block': (boss_block, 1), 'rage': (rage, 1), 'boss_death': (boss_death, 1),
    'boss_intro': (boss_intro, 3), 'midboss_intro': (midboss_intro, 1), 'lord_intro': (lord_intro, 1), 'final_reveal': (final_reveal, 1),
    'final_ignite': (final_ignite, 1), 'standoff': (standoff, 1), 'clash_hit': (clash_hit, 4), 'talisman': (talisman, 1), 'foxfire': (foxfire, 1),
    'summon': (summon, 1), 'seal_strike': (seal_strike, 1), 'fox_pounce': (fox_pounce, 1), 'meteor': (meteor, 1), 'punch': (punch, 1),
    'sword_shatter': (sword_shatter, 1), 'duel_clash': (duel_clash, 1), 'streak': (streak, 1), 'beat_don': (beat_don, 1),
    'beat_ka': (beat_ka, 1), 'heartbeat': (heartbeat, 1), 'abyss_rise': (abyss_rise, 1), 'game_over': (game_over, 1),
    'victory': (victory, 1),
}

# 여러 벌을 만드는 소리 중 인자를 1부터 세는 것(단계가 있는 소리)
LEVELED = {'wave_level', 'wave_release', 'boss_intro', 'clash_hit'}


# ---------------------------------------------------------------- 배경음

# 이름: (곡 이름, 반복을 시작할 초, 반복이 끝날 초)
MUSIC = {
    'title': ('Ishikari Lore', 0, 140.48),
    'prologue': ('Tempting Secrets', 1, 159.4),
    'hideout': ('Senbazuru', 3.5, 62.6),
    'run1': ('Mountain Emperor', 0, 182),
    'lord': ('Clash Defiant', 8, 109.64),
    'castle': ('Oppressive Gloom', 0, 162.68),
    'boss1': ('Death and Axes', 18, 100.26),
    'run2': ('Big Mojo', 34, 121),
    'midboss': ('Unholy Knight', 40, 101.7),
    'maze': ('Rites', 0, 114.85),
    'boss2': ('Black Vortex', 50, 146.6),
    'memory': ('Finding Movement', 0, 109.27),
    'run3': ('Stormfront', 16, 109.97),
    'abyss': ('Ghostpocalypse - 7 Master', 0, 52.2),
    'abyss_route': ('Dark Times', 4, 141.92),
    'boss3': ('Killers', 22.5, 187.06),
    'final_intro': ('Final Battle of the Dark Wizards', 0, 54.85),
    'final': ('Final Battle of the Dark Wizards', 65.5, 223.61),
    'clear': ('Heroic Age', 1, 70.4),
    'calm': ('Ripples', 2.5, 165.5),
}
MUSIC_RMS_DB = -19.0


def load_track(path):
    x, sr = sf.read(path, dtype='float64', always_2d=True)
    if sr != SR:
        x = np.stack([resample_poly(x[:, c], SR // 100, sr // 100) for c in range(x.shape[1])], axis=1)
    return x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)


def spectral_frames(x, start, sec):
    m = x[n_of(start):n_of(start + sec)].mean(axis=1)
    hop, size = 1024, 4096
    frames = np.log1p(np.array([np.abs(np.fft.rfft(m[i:i + size] * np.hanning(size)))[:500] for i in range(0, len(m) - size, hop)]))
    # 프레임마다 평균을 빼야 음량이 아니라 음색과 화성이 닮은 곳을 찾는다.
    frames -= frames.mean(axis=1, keepdims=True)
    return frames / (np.linalg.norm(frames, axis=1, keepdims=True) + 1e-9)


def find_loop_end(x, a, b, search=0.5):
    """a에서 시작한 소리와 가장 비슷하게 이어지는 b 근처의 끝 지점(샘플)을 찾는다."""
    ref = spectral_frames(x, a, 6.0)
    best, best_t = -1, b
    for t in np.arange(b - search, b + search, 0.012):
        cand = spectral_frames(x, t, 6.0)
        score = np.mean(np.sum(ref * cand, axis=1))
        if score > best:
            best, best_t = score, t
    # 파형이 맞물리게 샘플 단위로 다듬는다.
    ia, ib = n_of(a), n_of(best_t)
    w = 2048
    ref_w = x[ia:ia + w].mean(axis=1)
    lags = range(-400, 401, 2)
    corr = [np.dot(ref_w, x[ib + lag:ib + lag + w].mean(axis=1)) for lag in lags]
    return ib + list(lags)[int(np.argmax(corr))], best


def make_music(name, src_dir):
    title, a, b = MUSIC[name]
    x = load_track(os.path.join(src_dir, f'{title}.mp3'))
    end, score = find_loop_end(x, a, b)
    start = n_of(a)
    xf = n_of(0.12)
    loop = x[start:end].copy()
    tail = x[end:end + xf]
    if len(tail) == xf:
        ramp = np.sqrt(np.linspace(0, 1, xf))[:, None]
        loop[:xf] = loop[:xf] * ramp + tail * np.sqrt(1 - ramp ** 2)
    rms = np.sqrt(np.mean(hp(loop.mean(axis=1), 80) ** 2))
    loop *= 10 ** (MUSIC_RMS_DB / 20) / rms
    peak = np.abs(loop).max()
    if peak > 0.97:
        loop *= 0.97 / peak
    path = os.path.join(ROOT, 'music', f'{name}.ogg')
    write_ogg(path, loop, 0.7)
    print(f'  music {name:12s} {title} {a}~{end / SR:.2f}s ({(end - start) / SR:.0f}s) match {score:.3f} -> {os.path.getsize(path) // 1024} KB')


def loudness(x):
    """가장 큰 50ms 구간의 RMS. 귀에 들리는 크기에 가깝다."""
    m = x.mean(axis=1)
    w = n_of(0.05)
    return max(np.sqrt(np.mean(m[i:i + w] ** 2)) for i in range(0, max(1, len(m) - w), w // 2))


def write_ogg(path, x, compression):
    # libsndfile의 Vorbis 인코더는 한 번에 긴 버퍼를 받으면 스택이 넘친다.
    with sf.SoundFile(path, 'w', SR, 2, format='OGG', subtype='VORBIS', compression_level=compression) as f:
        for i in range(0, len(x), 8192):
            f.write(np.clip(x[i:i + 8192], -1, 1).astype(np.float32))


def save_sfx(name, x):
    write_ogg(os.path.join(ROOT, 'sound', f'{name}.ogg'), x, 0.35)


def main():
    global GONG
    src_dir = sys.argv[1]
    only = set(sys.argv[2:])
    os.makedirs(os.path.join(ROOT, 'sound'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'music'), exist_ok=True)
    GONG = load_track(os.path.join(src_dir, 'gong.wav')).mean(axis=1)
    GONG /= np.abs(GONG).max()
    for name, (make, count) in SFX.items():
        if only and name not in only:
            continue
        made = []
        for i in range(count):
            rng.bit_generator.state = np.random.default_rng(zlib.crc32(name.encode()) + i).bit_generator.state
            made.append(make(i + 1) if name in LEVELED else make())
        if count > 1 and name not in LEVELED:
            # 같은 소리의 여러 벌은 번갈아 나오므로 들리는 크기를 가장 작은 것에 맞춘다.
            quiet = min(loudness(x) for x in made)
            made = [x * quiet / loudness(x) for x in made]
        for i, x in enumerate(made):
            file = name if count == 1 else f'{name}_{i + 1}'
            save_sfx(file, x)
            print(f'  sfx {file:16s} {len(x) / SR:.2f}s')
    for name in MUSIC:
        if only and name not in only:
            continue
        make_music(name, src_dir)


if __name__ == '__main__':
    main()
