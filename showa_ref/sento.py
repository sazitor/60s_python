# 昭和の銭湯：6ステップで組み立てる（壁は奥と左だけ＝中が見える）
import sys, json, math
sys.path.insert(0, '/home/claude/ai_series/blender/showa')
from kit import *

sc = reset()
island(10, 10, seed=11)
B = 30; STEP = 90
land = []; steps = []
def put(objs, f, snd='kacha'):
    e = group(objs if isinstance(objs, list) else [objs]); drop(e, f); land.append((f, snd)); return e

WALL, DARK, YEL = '#F4E9D6', '#6B4A2E', '#FFD93B'
# ① タイルの床
s = B; steps.append((s, 'タイルの床', '水色と白を、交互に敷く'))
put(box((0, 0, 0.2), (5.6, 3.8, 0.2), '#5E6B70', 0.02), s + 14)
k = 0
for r in range(4):
    for c in range(6):
        col = '#6CCBE8' if (r + c) % 2 else '#FFFFFF'
        put(box((-2.333 + c * 0.933, -1.425 + r * 0.95, 0.33), (0.89, 0.9, 0.06), col, 0.01), s + 24 + k * 2, 'pita'); k += 1
# ② 大きな湯船
s = B + STEP; steps.append((s, '大きな湯船', 'お湯は、ちょっと熱め'))
put([box((0.9, 0.95, 0.62), (3.3, 1.6, 0.56), '#3E9FC6', 0.04), box((0.9, 0.95, 0.91), (3.4, 1.7, 0.04), '#F2F7F8', 0.02)], s + 18, 'kachin')
put(box((0.9, 0.95, 0.94), (3.0, 1.3, 0.04), '#4FC3F7'), s + 36, 'suchat')
for i, (dx, dz) in enumerate([(-0.8, 0.0), (0.2, 0.15), (1.1, 0.05)]):
    put([sph((0.9 + dx, 0.9, 1.15 + dz), 0.16, '#FFFFFF', 10), sph((1.05 + dx, 0.95, 1.28 + dz), 0.11, '#FFFFFF', 10)], s + 50 + i * 6, 'pita')
# ③ 富士山の壁画
s = B + STEP * 2; steps.append((s, '富士山の壁画', '銭湯といえば、この絵'))
back = [box((0, 1.95, 1.55), (5.6, 0.12, 2.4), WALL), box((0, 1.9, 2.8), (5.6, 0.18, 0.12), DARK)]
for x in (-2.75, 2.75): back.append(box((x, 1.9, 1.55), (0.14, 0.18, 2.5), DARK))
put(back, s + 14)
put(box((0.6, 1.88, 2.0), (4.2, 0.03, 1.45), '#A5DCF7'), s + 28, 'suchat')
fuji = [cyl((0.6, 1.9, 1.78), 1.3, 1.0, '#3F6FA8', 48), cyl((0.6, 1.9, 2.13), 0.46, 0.3, '#FFFFFF', 48)]
fuji[0].scale = (1, 0.18, 1); fuji[1].scale = (1, 0.2, 1)
fuji[0].data.vertices[0].co  # 円柱の上面を点にして、山の形にする
for o, top in ((fuji[0], 0.0), (fuji[1], 0.0)):
    for v in o.data.vertices:
        if v.co.z > 0: v.co.x *= top; v.co.y *= top
put(fuji, s + 42, 'kachin')
put([sph((-0.9, 1.86, 2.45), 0.16, '#FFFFFF', 10), sph((-0.68, 1.86, 2.5), 0.2, '#FFFFFF', 10), sph((2.0, 1.86, 2.4), 0.17, '#FFFFFF', 10)], s + 56, 'pita')
# ④ カランと鏡
s = B + STEP * 3; steps.append((s, 'カランと鏡', '体を洗う場所が、ずらり'))
put(box((-2.85, 0, 1.55), (0.12, 3.8, 2.4), WALL), s + 14)
for i, y in enumerate((-1.25, 0.0, 1.25)):
    put([box((-2.78, y, 1.55), (0.03, 0.74, 0.62), '#CFE6EE'), box((-2.8, y, 1.55), (0.02, 0.82, 0.7), '#B8B8B8'),
         box((-2.72, y, 0.92), (0.12, 0.9, 0.06), '#DADADA'),
         sph((-2.7, y - 0.18, 1.05), 0.06, '#D9433A', 8), sph((-2.7, y + 0.18, 1.05), 0.06, '#3A6FD9', 8),
         box((-2.62, y, 1.02), (0.16, 0.04, 0.04), '#C9C9C9')], s + 30 + i * 10, 'kachin')
# ⑤ 黄色い桶とイス
s = B + STEP * 4; steps.append((s, '黄色い桶とイス', '積み上げると、カコーン'))
for i, y in enumerate((-1.25, 0.0, 1.25)):
    put(cyl((-2.2, y, 0.48), 0.2, 0.26, '#F0F0F0', 16), s + 14 + i * 5, 'pita')
k = 0
for lvl, row in enumerate([(-0.5, 0.0, 0.5), (-0.25, 0.25), (0.0,)]):
    for x in row:
        put(cyl((-1.1 + x, -1.35, 0.46 + lvl * 0.25), 0.22, 0.22, YEL, 20), s + 34 + k * 5, 'kachin'); k += 1
# ⑥ 煙突と番台
s = B + STEP * 5; steps.append((s, '煙突と番台', 'お金は番台で払う'))
chim = [cyl((-3.4, 3.4, 1.9), 0.36, 3.6, '#8A4B3B', 20), cyl((-3.4, 3.4, 3.4), 0.38, 0.22, '#F2F2F2', 20)]
put(chim, s + 16, 'kachin')
bd = [box((2.3, -1.45, 0.85), (0.9, 0.7, 1.0), '#A06A3C', 0.03), box((2.3, -1.45, 1.38), (1.0, 0.8, 0.06), DARK)]
put(bd, s + 34)
put([box((2.3, -1.45, 1.47), (0.3, 0.22, 0.1), '#D8C9A0'), cyl((2.05, -1.5, 1.44), 0.06, 0.04, '#C9A84E', 16)], s + 46, 'pita')
END = B + STEP * 6 + 10
steps.append((END, '完成！', '次は昭和の何を作る？コメントで教えて'))
FRAMES = 720
camera(target=(0, 0.3, 1.7), dist=15.5, el=26, az0=24, az1=12, frames=FRAMES, lens=45)
json.dump({'land': land, 'steps': steps, 'B': B, 'frames': FRAMES}, open('/home/claude/ai_series/blender/showa/sento.json', 'w'), ensure_ascii=False)
if __name__ == '__main__':
    mode = sys.argv[-1]
    if mode == 'test': render('/home/claude/ai_series/blender/showa/sento_test', None, stills=[100, 290, 420, 600, 719])
    elif mode.startswith('range'):
        a, b = map(int, mode[5:].split('-')); render('/home/claude/ai_series/blender/showa/sento_f', (a, b))
