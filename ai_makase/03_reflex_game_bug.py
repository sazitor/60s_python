# AIに任せてみた #3「AIに60秒でゲームを作らせてみた」
# 反射神経ゲーム（バグありの最初のバージョン）
# 合図の前にEnterを押すと「0.000秒」の世界記録が出てしまう

import random, time

input("Enterでスタート")
time.sleep(random.uniform(2, 4))
start = time.time()
input("今だ！Enter！")
print(f"{time.time() - start:.3f}秒")
