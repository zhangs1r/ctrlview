#!/usr/bin/env python3
"""把 figcaption 里的 LaTeX 换成 Unicode/纯文本。

L0 第三节写明 `<figcaption>` 里的内容是原样 HTML，不解析 `$...$`，
图注里表示符号要用 Unicode。构建不会报错，但页面上会露出 LaTeX 源码。

用法:
  python pipeline/fix_caption_tex.py <repo> [--dry-run]
"""
import glob
import os
import sys

PAIRS = {
 "2611.05910": [
  ("直流母线 $U_{\\mathrm{dc}}$ 经四个开关管 $u_{\\mathrm{S1}}$ 到 $u_{\\mathrm{S4}}$ 组成功率级，"
   "桥臂中点经 $L_{\\mathrm{f}}$ 与 $R_{\\mathrm{L}}$ 接到电网。",
   "直流母线 U_dc 经四个开关管 u_S1 到 u_S4 组成功率级，桥臂中点经 L_f 与 R_L 接到电网。"),
  ("上半是被控对象，$D(s)$ 乘 $U_{\\mathrm{dc}}$ 得桥臂电压，减去电网电压后过 "
   "$G_{\\mathrm{filt}}(s)$ 得电流。下半是数字控制器，参考与反馈相减后过 $G_{\\mathrm{c}}(z)$，"
   "再乘 $1/U_{\\mathrm{dc}}$、过 $z^{-1}$ 与 $G_{\\mathrm{pwm}}(s)$ 回到功率级。",
   "上半是被控对象，D(s) 乘 U_dc 得桥臂电压，减去电网电压后过 G_filt(s) 得电流。"
   "下半是数字控制器，参考与反馈相减后过 G_c(z)，再乘 1/U_dc、过 z⁻¹ 与 G_pwm(s) 回到功率级。"),
  ("第 $k$ 拍采样，运算是 $k$ 到 $k+1$ 之间这一段，占满一个 $T_{\\mathrm{s}}$，这就是 $z^{-1}$。"
   "占空比在 $k+1$ 写入比较寄存器，在 $k+1$ 到 $k+2$ 之间保持不变，零阶保持的等效中心再晚半拍。"
   "合起来 1.5 $T_{\\mathrm{s}}$。横轴单位是 $T_{\\mathrm{s}}$，$T_{\\mathrm{s}}$ 取 50 μs，来自论文表 II。",
   "第 k 拍采样，运算是 k 到 k+1 之间这一段，占满一个 T_s，这就是 z⁻¹。"
   "占空比在 k+1 写入比较寄存器，在 k+1 到 k+2 之间保持不变，零阶保持的等效中心再晚半拍。"
   "合起来 1.5 T_s。横轴单位是 T_s，T_s 取 50 μs，来自论文表 II。"),
  ("硬件固定的 $T_{\\mathrm{s}}$ 用灰框。中间七个绿框是离散系数，映射 $\\mathcal{C}$ 把八个压成七个，"
   "解集维数至少一维。",
   "硬件固定的 T_s 用灰框。中间七个绿框是离散系数，映射 C 把八个压成七个，解集维数至少一维。"),
  ("蓝线是 $\\beta = 1$ 的不预翘曲离散，绿线是 $\\beta = 1.007$ 的预翘曲离散。",
   "蓝线是 β = 1 的不预翘曲离散，绿线是 β = 1.007 的预翘曲离散。"),
  ("左纵轴是目标值 $J_{\\mathrm{opt}}$，右纵轴是运行时间，单位秒。",
   "左纵轴是目标值 J_opt，右纵轴是运行时间，单位秒。"),
  ("柱顶标出 $J$ 与相对 EFDAM 的变化，红色折线标出耗时。",
   "柱顶标出 J 与相对 EFDAM 的变化，红色折线标出耗时。"),
  ("右侧三组参数按 $k$ 缩放，七个系数逐个相等。",
   "右侧三组参数按 k 缩放，七个系数逐个相等。"),
 ],
 "2611.06308": [
  ("参考子图 $S_0$ 与当前子图 $S_i$ 各有一串检索帧，SALAD 从两串里挑出最像的一对，"
   "联合 VGGT 推理给一个相对尺度，然后一条边从 $S_0$ 直接跨到 $S_i$。",
   "参考子图 S_0 与当前子图 S_i 各有一串检索帧，SALAD 从两串里挑出最像的一对，"
   "联合 VGGT 推理给一个相对尺度，然后一条边从 S_0 直接跨到 S_i。"),
  ("通过之后只给中心对的两个节点 $X_h$ 与 $X_q$ 加一条鲁棒 Sim(3) 因子。",
   "通过之后只给中心对的两个节点 X_h 与 X_q 加一条鲁棒 Sim(3) 因子。"),
  ("一条边从 $S_0$ 跨到 $S_i$，原来的重叠链保留，跨视角旋转与平移不施加。",
   "一条边从 S_0 跨到 S_i，原来的重叠链保留，跨视角旋转与平移不施加。"),
 ],
}


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    dry = "--dry-run" in sys.argv

    bad = 0
    for aid, pairs in PAIRS.items():
        path = os.path.join(repo, "posts", f"{aid}.md")
        text = open(path, encoding="utf-8").read()
        for old, new in pairs:
            n = text.count(old)
            if n != 1:
                print(f"✗ {aid} 命中 {n} 次，预期 1 次：{old[:40]}…")
                bad += 1
                continue
            text = text.replace(old, new)
        if not dry:
            open(path, "w", encoding="utf-8").write(text)
        left = sum(1 for line in text.splitlines()
                   if line.startswith("<figcaption") and "$" in line)
        print(f"{'✓' if left == 0 else '✗'} {aid}　剩余含 $ 的图注 {left} 行")
        if left:
            bad += 1

    print(f"\n{'dry-run 结束' if dry else '已写盘'}，问题 {bad} 处")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
