# Blenderの連番 → 文字（見出し・ステップ）＋音（BGM・ハマる音）→ mp4
# 使い方: python3 compose.py dagashi "駄菓子屋の作り方" "昭和の放課後、組み立てよう" 出力.mp4
import sys, json, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/ai_series/tpl2')
from sfx_snap import snap, SR as SSR
from scipy.io import wavfile

name, TITLE, SUB, OUT = sys.argv[1:5]
D = f'/home/claude/ai_series/blender/showa/{name}_f'
J = json.load(open(f'/home/claude/ai_series/blender/showa/{name}.json'))
B, NF = J['B'], J['frames']
HOOK = 24                                   # 0秒目：完成形を0.8秒見せる
seq = [NF - 1] * HOOK + list(range(B, NF))  # 出力フレーム → Blenderのフレーム
T = lambda bf: (bf - B + HOOK) / 30         # Blenderのフレーム → 動画の秒

DISP = '/root/.fonts/DelaGothicOne-Regular.ttf'
BODY = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
NAVY, MAPLE, ORANGE = (30, 43, 77), (255, 230, 199), (255, 106, 42)
F = {s: ImageFont.truetype(DISP, s) for s in (120, 96, 84, 56)}
FB = ImageFont.truetype(BODY, 46)
FS = ImageFont.truetype(BODY, 34)

def cx(d, txt, font, y, fill, stroke=0, sf=None):
    w = d.textlength(txt, font=font); d.text(((1080 - w) / 2, y), txt, font=font, fill=fill, stroke_width=stroke, stroke_fill=sf)

def pill(d, txt, y):
    w = d.textlength(txt, font=FB); x0 = (1080 - w) / 2 - 34
    d.rounded_rectangle((x0, y, x0 + w + 68, y + 78), 39, fill=NAVY + (235,)); d.text((x0 + 34, y + 10), txt, font=FB, fill=MAPLE)

steps = J['steps']  # [開始frame, 見出し, 説明]
def overlay(i, bf):
    im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 48, 40 + d.textlength('AIがBlenderで作ってみた', font=FS) + 40, 104), 28, fill=(255, 255, 255, 200))
    d.text((60, 54), 'AIがBlenderで作ってみた', font=FS, fill=NAVY)
    if i < HOOK + 30:                                      # 冒頭：タイトル
        cx(d, TITLE, F[120] if len(TITLE) <= 7 else F[96], 170, NAVY, 0); pill(d, SUB, 330)
        return im
    cur = None
    for s in steps:
        if bf >= s[0]: cur = s
    if not cur: return im
    k = steps.index(cur); age = bf - cur[0]
    sc = min(1, 0.6 + age / 8 * 0.4) if age < 8 else 1
    if cur[1] == '完成！':
        f = ImageFont.truetype(DISP, int(130 * sc)); cx(d, '完成！', f, 170, ORANGE, 8, (255, 255, 255)); pill(d, cur[2], 350)
    else:
        n = str(k + 1); r = 46
        d.ellipse((540 - r, 150 - r + 10, 540 + r, 150 + r + 10), fill=ORANGE); cx(d, n, F[56], 120, (255, 255, 255))
        f = ImageFont.truetype(DISP, int((84 if len(cur[1]) <= 9 else 72) * sc)); cx(d, cur[1], f, 225, NAVY)
        pill(d, cur[2], 345)
    return im

tmp = f'/tmp/claude-0/-home-claude/8ea33e37-50d8-5f8f-bf5d-8171d0495f72/scratchpad/{name}_c'; os.makedirs(tmp, exist_ok=True)
for i, bf in enumerate(seq):
    base = Image.open(f'{D}/{bf:04d}.jpg').convert('RGBA')
    Image.alpha_composite(base, overlay(i, bf if i >= HOOK else -1)).convert('RGB').save(f'{tmp}/{i:04d}.jpg', quality=92)

# 音：BGM（小さめ）＋ハマる音（着地の瞬間）＋ステップ見出しのポン＋完成のジングル
dur = len(seq) / 30; n = int(dur * SSR)
sr_b, bgm = wavfile.read('/home/claude/ai_series/tpl2/assets/audio/bgm_main.wav')
bgm = bgm.astype(np.float32) / 32768; bgm = bgm.mean(1) if bgm.ndim > 1 else bgm
if sr_b != SSR: bgm = np.interp(np.arange(0, len(bgm), sr_b / SSR), np.arange(len(bgm)), bgm)
mix = np.zeros(n, np.float32); b = np.resize(bgm, n) * 0.32
fo = int(SSR * 1.2); b[-fo:] *= np.linspace(1, 0, fo); mix += b
def add(t, x, g):
    s = int(t * SSR); e = min(n, s + len(x))
    if 0 <= s < n: mix[s:e] += x[: e - s] * g
def wav(nm):
    r, x = wavfile.read(f'/home/claude/ai_series/tpl2/assets/audio/{nm}.wav'); x = x.astype(np.float32) / 32768
    x = x.mean(1) if x.ndim > 1 else x
    return np.interp(np.arange(0, len(x), r / SSR), np.arange(len(x)), x) if r != SSR else x
G = {'kacha': 0.9, 'suchat': 0.85, 'pita': 0.6, 'kachin': 0.8}
for f, kind in J['land']:
    add(T(f), snap(kind), G[kind])
for s in steps:
    if s[1] == '完成！': add(T(s[0]), wav('se_success'), 0.7)
    else: add(T(s[0]) - 0.05, wav('se_pop'), 0.35)
add(0.0, snap('kachin'), 0.7)
mix /= max(1, np.abs(mix).max() / 0.95)
wavfile.write(f'{tmp}.wav', SSR, (mix * 32767).astype(np.int16))
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', '30', '-i', f'{tmp}/%04d.jpg', '-i', f'{tmp}.wav', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast',
                '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', OUT + '.tmp.mp4'], check=True)
os.replace(OUT + '.tmp.mp4', OUT); print('ok', round(dur, 2), 's,', len(J['land']), 'snaps')
