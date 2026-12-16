# Sculta で作ったクランプ（右手・2本爪）

- `clamp2.glb`：Blender に読み込める形（File → Import → glTF）。部品は名前付き：jaw_r / jaw_l（爪）、cap_r / cap_l（オレンジ）、wrist（手首の箱）、pivot（爪の軸）、cyl_* / rod_*（油圧シリンダーとロッド）
- **閉じた状態で作ってある**。左右の爪の内側は、ぴったり補い合うジグザグ（すき間 0.004m）なので、閉じると歯がかみ合う
- 開くとき：爪の軸は原点付近（pivot の位置）。jaw_r を Y軸まわりに -28°、jaw_l を +28° 回すと開く（clamp_open.png）
- 大きさ：幅 約0.5m、手首の上から爪の先まで 約1m（#24 の右手と同じくらい）。#24 の機体に付けるときは、手首（wrist）を前腕の先に合わせる
- 作り直すとき：`python3 gen_clamp2.py` → `npx sculta render --scene --out clamp2.png clamp2.sculta` → `npx sculta eval --scene --out clamp2.glb clamp2.sculta`（Sculta は npm の sculta-3d）
