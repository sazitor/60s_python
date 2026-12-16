# 昭和のラーメン屋台：6ステップで組み立てる
import sys, json, math
sys.path.insert(0, '/home/claude/ai_series/blender/showa')
from kit import *

sc = reset()
island(9, 9, seed=5)
B = 30; STEP = 90
land = []; steps = []
def put(objs, f, snd='kacha'):
    e = group(objs if isinstance(objs, list) else [objs]); drop(e, f); land.append((f, snd)); return e

WOOD, DARK, RED = '#C08A52', '#5E3A22', '#D63A2F'
R90 = math.radians(90)
# ① 木の台車と車輪
s = B; steps.append((s, '木の台車と車輪', 'ひっぱって動かす、屋台の土台'))
put(box((0, 0, 0.95), (3.2, 1.6, 1.1), WOOD, 0.03), s + 16)
put([box((0, -0.81, 0.95), (3.22, 0.02, 0.06), DARK), box((0, -0.81, 0.6), (3.22, 0.02, 0.06), DARK)], s + 30, 'pita')
for i, x in enumerate((-1.0, 1.0)):
    put([cyl((x, -0.86, 0.48), 0.42, 0.1, DARK, 24, rot=(R90, 0, 0)), cyl((x, -0.92, 0.48), 0.1, 0.06, '#C9C9C9', 12, rot=(R90, 0, 0))], s + 44 + i * 8, 'kachin')
put([box((2.3, 0, 0.75), (1.6, 0.08, 0.08), DARK), box((3.05, 0, 0.75), (0.08, 1.2, 0.08), DARK)], s + 64, 'pita')
# ② 屋根とのれん
s = B + STEP; steps.append((s, '屋根とのれん', '赤いのれんが、目じるし'))
posts = [box((x, y, 2.2), (0.1, 0.1, 1.4), DARK) for x in (-1.5, 1.5) for y in (-0.7, 0.7)]
put(posts, s + 14)
put([box((0, 0, 2.95), (3.7, 2.1, 0.1), '#8C5A34', 0.03, rot=(math.radians(-6), 0, 0)), box((0, -1.02, 2.88), (3.7, 0.06, 0.16), DARK)], s + 28)
nr = []
for i in range(4):
    x = -1.2 + i * 0.8
    nr.append(box((x, -1.04, 2.48), (0.74, 0.03, 0.62), RED))
put(nr, s + 44, 'suchat')
for i, ch in enumerate('らーめん'):
    put(text(ch, (-1.2 + i * 0.8, -1.07, 2.5), 0.42, '#FFFFFF'), s + 54 + i * 4, 'pita')
# ③ 寸胴なべとコンロ
s = B + STEP * 2; steps.append((s, '寸胴なべ', 'スープは、ひと晩煮こむ'))
put(box((0.8, 0.25, 1.62), (1.2, 0.9, 0.24), '#4A4A4A', 0.03), s + 16)
put(cyl((0.55, 0.25, 2.0), 0.34, 0.55, '#C9CED2', 32), s + 30, 'kachin')
put(cyl((1.15, 0.25, 1.88), 0.22, 0.3, '#B8BDC1', 24), s + 40, 'kachin')
put([sph((0.55, 0.25, 2.45), 0.13, '#FFFFFF', 10), sph((0.62, 0.3, 2.6), 0.1, '#FFFFFF', 10)], s + 52, 'pita')
# ④ ちょうちん
s = B + STEP * 3; steps.append((s, 'ちょうちん', '夜道に、赤い灯り'))
for i, x in enumerate((-1.6, 1.6)):
    ch = [cyl((x, -1.08, 2.62), 0.02, 0.2, DARK, 6), sph((x, -1.08, 2.25), 0.26, RED, 16), cyl((x, -1.08, 2.5), 0.12, 0.05, '#1C1C1C', 16),
          cyl((x, -1.08, 2.0), 0.12, 0.05, '#1C1C1C', 16)]
    ch[1].scale = (1, 1, 1.25)
    put(ch, s + 18 + i * 12, 'kachin')
    put(text('ら' if i == 0 else 'め', (x, -1.34, 2.25), 0.22, '#FFFFFF'), s + 42 + i * 4, 'pita')
# ⑤ カウンターと丸イス
s = B + STEP * 4; steps.append((s, 'カウンターと丸イス', 'すわれるのは、4人だけ'))
put(box((0, -1.05, 1.53), (3.3, 0.55, 0.07), '#D9A86A', 0.02), s + 14)
for i, x in enumerate((-1.2, -0.4, 0.4, 1.2)):
    put([cyl((x, -1.75, 0.38), 0.04, 0.62, DARK, 8), cyl((x, -1.75, 0.72), 0.22, 0.08, RED, 20)], s + 30 + i * 6, 'kachin')
# ⑥ ラーメンどんぶり
s = B + STEP * 5; steps.append((s, 'ラーメンどんぶり', 'ナルトとチャーシューをのせて'))
for i, x in enumerate((-0.8, 0.4)):
    bw = [cyl((x, -1.05, 1.66), 0.2, 0.18, '#F3EEE2', 24), cyl((x, -1.05, 1.73), 0.17, 0.04, '#C98A3E', 24)]
    put(bw, s + 14 + i * 10, 'kachin')
    put([cyl((x - 0.06, -1.07, 1.76), 0.08, 0.02, '#B8754A', 16), cyl((x + 0.08, -1.0, 1.76), 0.05, 0.02, '#FFFFFF', 16),
         cyl((x + 0.08, -1.0, 1.775), 0.025, 0.01, '#E86A9A', 12), box((x + 0.04, -1.12, 1.765), (0.1, 0.04, 0.02), '#4E8A3A')], s + 36 + i * 6, 'pita')
    put([cyl((x + 0.12, -1.05, 1.82), 0.01, 0.35, '#E3C9A0', 6, rot=(0, math.radians(70), 0)),
         cyl((x + 0.12, -1.0, 1.82), 0.01, 0.35, '#E3C9A0', 6, rot=(0, math.radians(70), 0))], s + 52 + i * 4, 'pita')
END = B + STEP * 6 + 10
steps.append((END, '完成！', '次は昭和の何を作る？コメントで教えて'))
FRAMES = 720
camera(target=(0, -0.3, 1.5), dist=12.5, el=22, az0=-26, az1=-14, frames=FRAMES, lens=45)
json.dump({'land': land, 'steps': steps, 'B': B, 'frames': FRAMES}, open('/home/claude/ai_series/blender/showa/yatai.json', 'w'), ensure_ascii=False)
if __name__ == '__main__':
    mode = sys.argv[-1]
    if mode == 'test': render('/home/claude/ai_series/blender/showa/yatai_test', None, stills=[100, 200, 380, 560, 719])
    elif mode.startswith('range'):
        a, b = map(int, mode[5:].split('-')); render('/home/claude/ai_series/blender/showa/yatai_f', (a, b))
