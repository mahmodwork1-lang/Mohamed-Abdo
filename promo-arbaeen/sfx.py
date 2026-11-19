"""مؤثرات صوتية طبيعية هادئة (بدون موسيقى): هواء، تقليب صفحات، انتقالات خفيفة، صوت قلم.
الإخراج: build/sfx.wav (60 ثانية، 48kHz، ستيريو)."""
import numpy as np, wave, os, sys

SR = 48000
DUR = 60.0
N = int(SR * DUR)
rng = np.random.default_rng(42)
out = np.zeros((N, 2))


def onepole_lp(x, a):
    """مرشح تمرير منخفض أحادي القطب؛ a قد يكون ثابتًا أو مصفوفة."""
    y = np.empty_like(x)
    acc = 0.0
    a = np.broadcast_to(a, x.shape)
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def add(sig, t0, gain=1.0, pan=0.0):
    i0 = int(t0 * SR)
    i1 = min(N, i0 + len(sig))
    if i1 <= i0:
        return
    s = sig[: i1 - i0] * gain
    out[i0:i1, 0] += s * (1 - pan) ** 0.5
    out[i0:i1, 1] += s * (1 + pan) ** 0.5


def env(n, att, rel):
    e = np.ones(n)
    a = int(att * SR); r = int(rel * SR)
    if a: e[:a] = np.linspace(0, 1, a) ** 2
    if r: e[-r:] *= np.linspace(1, 0, r) ** 2
    return e


# 1) هواء خفيف طوال الفيديو
def wind():
    n = N
    w = rng.standard_normal(n)
    # تمرير منخفض متغير ببطء
    t = np.arange(n) / SR
    cut = 0.004 + 0.003 * (np.sin(t * 0.37) + 1) / 2 + 0.002 * (np.sin(t * 0.11 + 1) + 1) / 2
    b = onepole_lp(onepole_lp(w, cut), cut)
    b /= np.max(np.abs(b))
    amp = 0.55 + 0.45 * (np.sin(t * 0.23 + 0.5) + 1) / 2
    fade = np.minimum(1, t / 1.5) * np.minimum(1, (DUR - t) / 2.0)
    return b * amp * fade


wd = wind()
out[:, 0] += wd * 0.050
out[:, 1] += np.roll(wd, 900) * 0.050


# 2) انتقالات خفيفة (هواء متحرك)
def whoosh(dur=1.0, up=True):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    p = np.linspace(0, 1, n)
    cut = (0.01 + 0.10 * (np.sin(np.pi * p) ** 2))
    y = onepole_lp(x, cut)
    y = y - onepole_lp(y, 0.01)  # إزالة الترددات المنخفضة جدًا
    e = np.sin(np.pi * p) ** 2.2
    y = y * e
    return y / (np.max(np.abs(y)) + 1e-9)


for t0, g, d in [(7.6, .16, 1.2), (17.6, .16, 1.2), (20.3, .08, .8), (23.1, .08, .8), (26.1, .08, .8),
                 (29.3, .08, .8), (32.6, .16, 1.2), (37.2, .09, .9), (41.2, .10, .9), (44.6, .16, 1.2), (51.2, .14, 1.4)]:
    add(whoosh(d), t0, g)


# 3) تقليب صفحات
def page_flip(dur=0.55):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    hp = x - onepole_lp(x, 0.08)
    p = np.linspace(0, 1, n)
    # خشخشة متقطعة
    crackle = (rng.random(n) < 0.02).astype(float)
    crackle = onepole_lp(crackle, 0.3) * 4
    e = (np.sin(np.pi * p) ** 1.5) * (0.6 + 0.4 * np.sin(p * 30) ** 2)
    y = (hp * 0.7 + crackle * hp) * e
    # نقرة نهاية الصفحة
    thump = onepole_lp(rng.standard_normal(int(0.08 * SR)), 0.02) * np.exp(-np.linspace(0, 8, int(0.08 * SR)))
    y[-len(thump):] += thump * 6
    return y / (np.max(np.abs(y)) + 1e-9)


add(page_flip(0.7), 0.95, .30, -.2)
add(page_flip(0.5), 1.55, .18, .2)
add(page_flip(0.5), 8.35, .22, .1)   # فتح المخطوطة
add(page_flip(0.6), 33.15, .22, -.1)  # الدفتر

# حفيف ورق المخطوطة أثناء الانفتاح
roll = rng.standard_normal(int(1.5 * SR)); roll = roll - onepole_lp(roll, 0.05)
roll *= env(len(roll), .3, .6) * 0.5
add(roll / np.max(np.abs(roll)), 8.4, .07)


# 4) صوت القلم على الدفتر
def pencil(dur):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    hp = x - onepole_lp(x, 0.25)
    t = np.arange(n) / SR
    strokes = (np.sin(2 * np.pi * 5.5 * t + np.sin(t * 3) * 2) > -0.2).astype(float)
    strokes = onepole_lp(strokes, 0.004)
    y = hp * strokes * env(n, .05, .1)
    return y / (np.max(np.abs(y)) + 1e-9)


for i in range(4):
    add(pencil(0.85), 33 + 0.5 + i * 0.95, .05, .15)


# 5) نقرات ناعمة لظهور العناصر (ليست نغمية)
def soft_tap():
    n = int(0.12 * SR)
    x = rng.standard_normal(n)
    y = onepole_lp(x, 0.06) * np.exp(-np.linspace(0, 10, n))
    return y / (np.max(np.abs(y)) + 1e-9)


for t0 in [2.3, 2.72, 3.14, 3.56, 3.98]:  # الكلمات المضيئة
    add(soft_tap(), t0, .10, np.random.default_rng(int(t0 * 10)).uniform(-.5, .5))
for i in range(4):  # نحفظ نفهم نتدبر نعمل
    add(soft_tap(), 33 + 8.7 + i * 0.72, .16)
add(soft_tap(), 51.6 + 0.3, .14)  # الشعار

# تطبيع
peak = np.max(np.abs(out))
out *= 0.5 / peak
os.makedirs('build', exist_ok=True)
pcm = (np.clip(out, -1, 1) * 32767).astype('<i2')
with wave.open('build/sfx.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('sfx ok', out.shape)
