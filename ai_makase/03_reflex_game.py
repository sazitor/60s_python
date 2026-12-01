# AIに任せてみた #3「AIに60秒でゲームを作らせてみた」
# 反射神経ゲーム（修正版）
# 合図が出たら、すぐにEnterを押そう

import random, time

input("Enterでスタート")
time.sleep(random.uniform(2, 4))
start = time.time()
input("今だ！Enter！")
t = time.time() - start

# 合図の前に押した入力は残ったままになり、合図と同時に終わってしまう
# 人間は0.1秒より速くは反応できないので、0.1秒未満はフライング扱いにする
if t < 0.1:
    print("フライング！")
else:
    print(f"{t:.3f}秒")
