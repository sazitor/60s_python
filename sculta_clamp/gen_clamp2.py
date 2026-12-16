# 爪の内側を、左右でぴったり補い合うジグザグにする（閉じると歯がかみ合い、すき間は0.004）
import math
P, AMP, GAP = 0.13, 0.032, 0.002
def zig(y):
    if y > -0.10 or y < -0.60: return 0.0
    f = ((-y - 0.10) / P) % 1.0
    return AMP * (4 * abs(f - 0.5) - 1)
def outer(side):
    pts = []
    for i in range(15):
        t = i / 14; y = -0.70 * t
        x = 0.19 + 0.06 * math.sin(math.pi * t * 0.9) - 0.17 * t ** 2.4
        pts.append((side * x, y))
    return pts
def inner(side):
    ys = [-0.70 + k * 0.005 for k in range(0, 141)]
    return [(round(zig(y) + side * GAP + (side * 0.0 if y > -0.66 else side * (0.66 + y) * -0.5), 4), round(y, 4)) for y in ys]
def poly(side):
    o = outer(side); i = inner(side)          # 外側（付け根→先端）＋ 内側（先端→付け根）
    P_ = o + sorted(i, key=lambda p: p[1])[1:]
    return P_ if side > 0 else list(reversed(P_))
fmt = lambda Q: '[' + ','.join(f'({x},{y})' for x, y in Q) + ']'
S, O, F = 'mat("silver", color=(0.68,0.71,0.75), metallic=0.9, roughness=0.3)', 'mat("orange", color=(0.89,0.38,0.10), roughness=0.4)', 'mat("frame", color=(0.11,0.12,0.13), roughness=0.45)'
s = f'''units("m")
jaw_r = extrude2d({fmt(poly(1))}, -0.08, 0.08) | rot(90,0,0) | {S}
jaw_l = extrude2d({fmt(poly(-1))}, -0.08, 0.08) | rot(90,0,0) | {S}
cap_r = box(0.06,0.17,0.16, at=(0.17,0,-0.30)) | bevel(all,0.01) | {O}
cap_l = box(0.06,0.17,0.16, at=(-0.17,0,-0.30)) | bevel(all,0.01) | {O}
wrist = box(0.52,0.46,0.30, at=(0,0,0.16)) | bevel(all, 0.03, segs=2) | {F}
pivot = cyl(0.05,0.50,axis=y, at=(0,0,-0.02)) | {S}
cyl_r = cyl(0.05,0.26,axis=z, at=(0.24,0.17,0.17)) | {S}
rod_r = cyl(0.025,0.24,axis=z, at=(0.24,0.17,-0.08)) | {S}
cyl_l = cyl(0.05,0.26,axis=z, at=(-0.24,0.17,0.17)) | {S}
rod_l = cyl(0.025,0.24,axis=z, at=(-0.24,0.17,-0.08)) | {S}
'''
open('clamp2.sculta', 'w').write(s)
