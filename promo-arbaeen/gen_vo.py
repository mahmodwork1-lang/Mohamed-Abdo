"""تعليق صوتي آلي مجاني (eSpeak-NG) مع كتابة صوتية يدوية لضبط النطق.
الإخراج: vo/s1.wav … vo/s5.wav (يلتقطها build.sh تلقائيًا).
بديل مؤقت: يُفضَّل استبداله بتسجيل قارئ حقيقي لنفس الأسماء."""
import subprocess, os, sys, wave, tempfile

SPEED = int(os.environ.get('VO_SPEED', 128))
PITCH = int(os.environ.get('VO_PITCH', 38))
VOICE = os.environ.get('VO_VOICE', 'ar')

SAW = "s['a.lla lla:h'u Aal'aihi w'asallam"
C, P = 0.22, 0.45  # وقفة الفاصلة، وقفة النقطة
SCENES = {
 1: [("k'aifa n'abni: dZ'i:lan j'aArifu d'i:nah", C),
     ("wajaqt'adi: binab'ijjih", C),
     ("wajataH'alla: bimak'a:Rimi l?aXl'a:q", 0)],
 2: [("min h'adji nnab'ijji " + SAW, C),
     ("wamin ?'aAZa.mi ma: dZ'umiAa min dZaw'a:miAi kal'imih", C),
     ("t'a?ti l?aRbaA'u:na nnawaw'ijjah", C),
     ("?aH'a:di:Tu AaZ'i.:matunixt'a:Raha l?im'a:mu nnaw'awijj", C),
     ("dZ'amaAat ?us['u.:lan muh'immatan min d'i:ni l?isl'a:m", 0)],
 3: [("nataA'allamu f'i:ha l?iXl'a:s[", C),
     ("wamuRa:q'abata lla:h", C),
     ("waH'ubba lX'aiRi linn'a:s", C),
     ("waRRaHm'ah", C),
     ("waH'usna lX'uluq", C),
     ("wanataAaRR'afu A'ala: qaw'a:Aida AaZ'i.:matin fi lAib'a:dati walmuAa:mal'a:t", C),
     ("wan'afhamu k'aifa nut[a.bb'iqu s'unnata nab'ijjina " + SAW + "a fi: Haj'a:tina ljawm'ijjah", 0)],
 4: [("l'aisat Qa:j'atuna: ?an n'aHfaZ.a l?aH'a:di:Ta f'aHasb", C),
     ("bal ?an n'afhama maA'a:nijah", C),
     ("wan'aAmala bih'a:", C),
     ("wan'adZAalaha: ?aXl'a:qan naA'i:Su bih'a:", C),
     ("wa?aAm'a:lan nataqaRR'abu bih'a: ?ila lla:h", 0)],
 5: [("j'adAu:kum m'asdZidu lj'usRi lilindHim'a:mi ?ila: d'awRati l?aRbaA'i:na nnawaw'ijjah", C),
     ("R'iHlatun ?i:ma:n'ijjatun watarbaw'ijjatun nataA'allamu f'i:ha: Had'i:Tan b'aAda Had'i:T", C),
     ("wan'aHfaZ.", C),
     ("wanatad'abbaR", C),
     ("wanatan'a:fasu fi lX'aiR", P),
     ("fah'ajja: b'ina: naqt'aRibu min h'adji nab'ijjina " + SAW, C),
     ("wan'abda?u R'iHlata lA'ilmi walA'amal", 0)],
}

SLOTS = {1: 7.2, 2: 9.6, 3: 14.6, 4: 11.6, 5: 14.4}  # المدة المتاحة لكل مشهد (انظر build.sh)
FILL = 0.93  # نسبة الملء من المدة المتاحة


def dur(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)


def synth(phrases, speed, n):
    out = []
    for i, (ph, pause) in enumerate(phrases):
        f = f"{tmp}/s{n}_{i}.wav"
        subprocess.run(['espeak-ng', '-v', VOICE, '-s', str(speed), '-p', str(PITCH), '-g', '1', '-w', f, f'[[{ph}]]'], check=True)
        out.append((f, pause))
    return out


os.makedirs('vo', exist_ok=True)
tmp = tempfile.mkdtemp()
for n, phrases in SCENES.items():
    # ضبط السرعة تلقائيًا ليملأ الكلام مدة المشهد
    speed = SPEED
    for _ in range(4):
        parts = synth(phrases, speed, n)
        total = sum(dur(f) for f, _ in parts) + sum(p for _, p in parts)
        target = SLOTS[n] * FILL
        if abs(total - target) < 0.15:
            break
        speech = total - sum(p for _, p in parts)
        speed = int(min(450, speed * speech / max(0.5, target - sum(p for _, p in parts))))
    # ربط العبارات مع وقفات ثم معالجة الصوت
    inputs, flt = [], ''
    k = 0
    for f, pause in parts:
        inputs += ['-i', f]
        flt += f'[{k}:a]aresample=48000,apad=pad_dur={pause}[p{k}];'
        k += 1
    flt += ''.join(f'[p{i}]' for i in range(k)) + f'concat=n={k}:v=0:a=1,'
    flt += 'highpass=f=90,lowpass=f=7500,equalizer=f=220:t=q:w=1:g=3,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,'
    flt += 'aecho=0.8:0.6:35|60:0.12|0.07,loudnorm=I=-16:TP=-1.5:LRA=7[a]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', flt, '-map', '[a]', '-ac', '2', f'vo/s{n}.wav'], check=True)
    d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'vo/s{n}.wav'], capture_output=True, text=True).stdout.strip()
    print(f's{n}: {float(d):.2f}s (slot {SLOTS[n]}s, speed {speed})')
