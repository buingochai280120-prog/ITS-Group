#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
demo.py - Mở 2 cửa sổ sumo-gui đặt cạnh nhau: KB1 (bên trái) và KB2 (bên phải).

Hai kịch bản dùng cùng seed nên lịch phát xe giống hệt nhau -> khi bám theo xe
(--track auto) thì hai cửa sổ cùng bám MỘT chiếc xe, thấy ngay khác biệt:
bên KB1 xe dừng ở nhiều nút, bên KB2 xe đi một mạch.

Ví dụ:
    python demo.py                                  # cả tuyến, tô màu theo tốc độ
    python demo.py --color stops                    # tô màu theo số lần đã dừng
    python demo.py --track auto --delay 60          # bám theo cùng một xe ở hai bên
    python demo.py --focus N2 --theme dark          # phóng to vào nút N2, nền tối
    python demo.py --screen 2560 1440               # màn hình lớn
    python demo.py --only greenwave                 # chỉ mở KB2, toàn màn hình
    python demo.py --flow 1500 --cycle 100          # đổi tham số kịch bản như runner.py

Kết quả 5 chỉ số của từng kịch bản vẫn được in ra terminal khi chạy xong.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Demo KB1 và KB2 cạnh nhau bằng sumo-gui")
    p.add_argument("--only", choices=["independent", "greenwave"], default=None,
                   help="chỉ mở một kịch bản (toàn màn hình)")
    p.add_argument("--screen", type=int, nargs=2, default=[1920, 1080], metavar=("W", "H"),
                   help="độ phân giải màn hình để chia đôi cửa sổ")
    p.add_argument("--delay", type=int, default=80, help="độ trễ mỗi bước (ms)")
    p.add_argument("--color", choices=["speed", "stops", "none"], default="speed")
    p.add_argument("--focus", choices=["all", "N1", "N2", "N3", "N4", "N5"], default="all")
    p.add_argument("--track", default=None, help="'auto' hoặc id xe, vd main.206")
    p.add_argument("--theme", choices=["light", "dark"], default="light")
    p.add_argument("--font", type=int, default=16, help="cỡ chữ bảng thông tin (pixel)")
    p.add_argument("--paused", action="store_true", help="mở ở trạng thái tạm dừng")
    p.add_argument("--no-hud", action="store_true")
    p.add_argument("--close-on-end", action="store_true", help="tự đóng cửa sổ khi chạy xong")
    # tham số kịch bản - chuyển thẳng cho runner.py
    p.add_argument("--flow", type=float, default=1200)
    p.add_argument("--cycle", type=int, default=90)
    p.add_argument("--speed", type=float, default=50)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--kb1-offsets", choices=["random", "zero"], default="random")
    p.add_argument("--end", type=int, default=3600)
    return p.parse_args(argv)


def main(argv=None):
    a = parse_args(argv)
    sw, sh = a.screen
    modes = [a.only] if a.only else ["independent", "greenwave"]
    w = sw if a.only else sw // 2
    h = sh - 80                                   # chừa chỗ cho thanh tác vụ
    procs = []
    for i, mode in enumerate(modes):
        cmd = [sys.executable, str(HERE / "runner.py"), "--mode", mode, "--gui",
               "--delay", str(a.delay), "--color", a.color, "--focus", a.focus,
               "--theme", a.theme, "--font", str(a.font),
               "--window", str(w), str(h), str(i * w), "0",
               "--flow", str(a.flow), "--cycle", str(a.cycle), "--speed", str(a.speed),
               "--seed", str(a.seed), "--end", str(a.end), "--kb1-offsets", a.kb1_offsets,
               "--out", str(HERE / "runs" / f"demo_{mode}")]
        if a.track:
            cmd += ["--track", a.track]
        if a.paused:
            cmd.append("--paused")
        if a.no_hud:
            cmd.append("--no-hud")
        if not a.close_on_end:
            cmd.append("--keep-open")
        print("[demo] mo:", "KB1 (doc lap)" if mode == "independent" else "KB2 (lan song xanh)")
        procs.append(subprocess.Popen(cmd, cwd=HERE))
    try:
        for p in procs:
            p.wait()
    except KeyboardInterrupt:
        for p in procs:
            p.terminate()


if __name__ == "__main__":
    main()
