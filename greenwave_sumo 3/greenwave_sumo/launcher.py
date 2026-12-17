#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
launcher.py - Cửa sổ điều khiển mô phỏng làn sóng xanh (không cần gõ lệnh).

Chạy:   python launcher.py        (hoặc nhấp đúp run.bat trên Windows)

Trong cửa sổ:
  * Chỉnh thông số kịch bản: lưu lượng, chu kỳ, tốc độ thiết kế, seed, thời gian mô phỏng.
    Bảng offset được tính lại ngay khi đổi tốc độ / chu kỳ.
  * Chỉnh cách hiển thị sumo-gui: màu xe, vùng nhìn, bám xe, nền, tốc độ phát, cỡ chữ.
  * Nút chạy: KB1 + KB2 cạnh nhau, chỉ KB1, chỉ KB2, so sánh nhanh không giao diện,
    toàn bộ KB1-KB4, vẽ biểu đồ không gian - thời gian.
  * Kết quả in vào khung nhật ký bên dưới.

Mỗi lần chạy là một tiến trình riêng (gọi demo.py / runner.py / run_experiments.py),
nên cửa sổ điều khiển không bị treo và có thể bấm "Dừng tất cả" bất cứ lúc nào.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path

import tkinter as tk
from tkinter import messagebox, ttk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from corridor import NODE_IDS, Config, compute_offsets, resolve_offsets  # noqa: E402

PY = sys.executable

COLOR_CHOICES = {"Theo tốc độ": "speed", "Theo số lần dừng": "stops", "Màu mặc định": "none"}
FOCUS_CHOICES = {"Cả tuyến": "all", **{f"Nút {n}": n for n in NODE_IDS}}
THEME_CHOICES = {"Nền sáng": "light", "Nền tối": "dark"}
KB1_CHOICES = {"Ngẫu nhiên (mặc định)": "random", "Bằng 0 (cùng lúc)": "zero"}

DEFAULTS = dict(flow=1200, cycle=90, speed=50, seed=1, end=3600, kb1="Ngẫu nhiên (mặc định)",
                color="Theo số lần dừng", focus="Cả tuyến", theme="Nền sáng", track=False,
                delay=80, font=16, paused=False, hud=True, keep=True, seeds=3)

METRICS = [("S_stops_per_veh", "Số lần dừng S (lần/xe)", "{:.2f}"),
           ("D_delay_s", "Độ trễ D (s/xe)", "{:.1f}"),
           ("TT_s", "Thời gian hành trình TT (s)", "{:.1f}"),
           ("Qmax_veh", "Hàng chờ lớn nhất (xe)", "{:.0f}"),
           ("TH_vph", "Thông lượng TH (xe/h)", "{:.0f}"),
           ("pct_no_stop", "Xe không dừng (%)", "{:.1f}")]


class Launcher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Mô phỏng làn sóng xanh N1–N5 · SUMO")
        self.minsize(1020, 700)
        self.procs: list[subprocess.Popen] = []
        self.logq: "queue.Queue[str]" = queue.Queue()
        self.v = {}                                   # các biến tkinter
        self._build()
        self._reset()
        self.after(100, self._drain_log)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------ giao diện
    def _build(self):
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Run.TButton", padding=(10, 6))
        style.configure("Big.TButton", padding=(10, 8), font=("TkDefaultFont", 10, "bold"))

        top = ttk.Frame(self, padding=10)
        top.pack(fill="both", expand=True)
        top.columnconfigure(0, weight=1)
        top.columnconfigure(1, weight=1)
        top.rowconfigure(3, weight=1)

        # --- khung 1: thông số kịch bản ---------------------------------------------
        f1 = ttk.LabelFrame(top, text=" Thông số kịch bản ", padding=10)
        f1.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self._spin(f1, 0, "Lưu lượng N1→N5 (xe/h)", "flow", 100, 2800, 100)
        self._spin(f1, 1, "Chu kỳ đèn C (s)", "cycle", 60, 150, 5)
        self._spin(f1, 2, "Tốc độ thiết kế V (km/h)", "speed", 30, 80, 5)
        self._spin(f1, 3, "Seed ngẫu nhiên", "seed", 1, 100, 1)
        self._spin(f1, 4, "Thời gian mô phỏng (s)", "end", 1800, 3600, 300)
        self._combo(f1, 5, "Offset của KB1", "kb1", KB1_CHOICES)
        ttk.Button(f1, text="Khôi phục mặc định", command=self._reset).grid(
            row=6, column=0, sticky="w", pady=(10, 0))

        # --- khung 2: hiển thị ----------------------------------------------------------
        f2 = ttk.LabelFrame(top, text=" Hiển thị sumo-gui ", padding=10)
        f2.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self._combo(f2, 0, "Màu xe", "color", COLOR_CHOICES)
        self._combo(f2, 1, "Vùng nhìn", "focus", FOCUS_CHOICES)
        self._combo(f2, 2, "Giao diện", "theme", THEME_CHOICES)
        ttk.Label(f2, text="Tốc độ phát (ms/bước)").grid(row=3, column=0, sticky="w", pady=3)
        self.v["delay"] = tk.IntVar()
        sc = ttk.Frame(f2)
        sc.grid(row=3, column=1, sticky="ew")
        ttk.Scale(sc, from_=0, to=400, variable=self.v["delay"], orient="horizontal",
                  ).pack(side="left", fill="x", expand=True)
        self.delay_lbl = ttk.Label(sc, width=7)
        self.delay_lbl.pack(side="left")
        self.v["delay"].trace_add("write", lambda *_: self.delay_lbl.config(
            text=f"{int(float(self.v['delay'].get()))} ms"))
        self._spin(f2, 4, "Cỡ chữ bảng thông tin", "font", 10, 30, 1)
        cb = ttk.Frame(f2)
        cb.grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))
        for key, text in (("track", "Bám theo 1 xe"), ("hud", "Đèn báo + bảng thông tin"),
                          ("paused", "Mở ở trạng thái tạm dừng"), ("keep", "Giữ cửa sổ khi chạy xong")):
            self.v[key] = tk.BooleanVar()
            ttk.Checkbutton(cb, text=text, variable=self.v[key]).pack(anchor="w")
        f2.columnconfigure(1, weight=1)

        # --- khung 3: bảng offset (tự cập nhật) -------------------------------------------
        f3 = ttk.LabelFrame(top, text=" Offset sẽ dùng (tự tính lại khi đổi V, C) ", padding=8)
        f3.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self.offset_lbl = ttk.Label(f3, font=("Courier New", 10), justify="left")
        self.offset_lbl.pack(anchor="w")
        for key in ("speed", "cycle", "kb1"):
            self.v[key].trace_add("write", lambda *_: self._update_offsets())

        # --- khung 4: các nút chạy ----------------------------------------------------------
        f4 = ttk.Frame(top)
        f4.grid(row=2, column=0, columnspan=2, sticky="ew", pady=8)
        row1 = ttk.Frame(f4)
        row1.pack(fill="x")
        ttk.Button(row1, text="▶  Mở KB1 + KB2 cạnh nhau", style="Big.TButton",
                   command=lambda: self.run_gui(None)).pack(side="left", padx=(0, 6))
        ttk.Button(row1, text="▶  Chỉ KB1 (độc lập)", style="Run.TButton",
                   command=lambda: self.run_gui("independent")).pack(side="left", padx=3)
        ttk.Button(row1, text="▶  Chỉ KB2 (làn sóng xanh)", style="Run.TButton",
                   command=lambda: self.run_gui("greenwave")).pack(side="left", padx=3)
        ttk.Button(row1, text="■  Dừng tất cả", style="Run.TButton",
                   command=self.stop_all).pack(side="right")
        ttk.Button(row1, text="Mở thư mục", style="Run.TButton",
                   command=lambda: self._open(HERE)).pack(side="right", padx=6)
        row2 = ttk.Frame(f4)
        row2.pack(fill="x", pady=(6, 0))
        ttk.Button(row2, text="So sánh nhanh KB1 vs KB2 (không giao diện)", style="Run.TButton",
                   command=self.run_compare).pack(side="left", padx=(0, 6))
        ttk.Button(row2, text="Chạy toàn bộ KB1–KB4", style="Run.TButton",
                   command=self.run_all).pack(side="left", padx=3)
        ttk.Label(row2, text="số seed").pack(side="left", padx=(6, 2))
        self.v["seeds"] = tk.StringVar()
        ttk.Spinbox(row2, from_=1, to=10, width=4, textvariable=self.v["seeds"]).pack(side="left")
        ttk.Button(row2, text="Vẽ biểu đồ không gian–thời gian", style="Run.TButton",
                   command=self.run_plot).pack(side="left", padx=6)

        # --- khung 5: nhật ký ---------------------------------------------------------------
        f5 = ttk.LabelFrame(top, text=" Kết quả / nhật ký ", padding=6)
        f5.grid(row=3, column=0, columnspan=2, sticky="nsew")
        self.log = tk.Text(f5, height=14, wrap="word", font=("Courier New", 10),
                           background="#fbfbfb", relief="flat")
        sb = ttk.Scrollbar(f5, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        self.log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _spin(self, parent, row, label, key, lo, hi, step):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=3)
        self.v[key] = tk.StringVar()
        ttk.Spinbox(parent, from_=lo, to=hi, increment=step, width=10,
                    textvariable=self.v[key]).grid(row=row, column=1, sticky="w", padx=6)
        parent.columnconfigure(1, weight=1)

    def _combo(self, parent, row, label, key, choices):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", pady=3)
        self.v[key] = tk.StringVar()
        ttk.Combobox(parent, textvariable=self.v[key], values=list(choices), state="readonly",
                     width=22).grid(row=row, column=1, sticky="w", padx=6)

    def _reset(self):
        for k, val in DEFAULTS.items():
            self.v[k].set(val)
        self._update_offsets()

    # ------------------------------------------------------------------ đọc & kiểm tra thông số
    def _num(self, key, lo, hi, cast=int):
        raw = str(self.v[key].get()).strip().replace(",", ".")
        try:
            val = cast(float(raw))
        except ValueError:
            raise ValueError(f"'{raw}' không phải là số")
        if not lo <= val <= hi:
            raise ValueError(f"giá trị {val} nằm ngoài khoảng {lo}–{hi}")
        return val

    def params(self):
        """Trả về dict thông số đã kiểm tra; báo lỗi và trả None nếu nhập sai."""
        try:
            p = dict(flow=self._num("flow", 100, 2800, float), cycle=self._num("cycle", 60, 150),
                     speed=self._num("speed", 30, 80, float), seed=self._num("seed", 1, 10000),
                     end=self._num("end", 1800, 3600), font=self._num("font", 8, 40),
                     seeds=self._num("seeds", 1, 10))
        except ValueError as e:
            messagebox.showerror("Thông số chưa hợp lệ", str(e))
            return None
        p["delay"] = int(self.v["delay"].get())
        p["kb1"] = KB1_CHOICES[self.v["kb1"].get()]
        p["color"] = COLOR_CHOICES[self.v["color"].get()]
        p["focus"] = FOCUS_CHOICES[self.v["focus"].get()]
        p["theme"] = THEME_CHOICES[self.v["theme"].get()]
        for k in ("track", "hud", "paused", "keep"):
            p[k] = bool(self.v[k].get())
        return p

    def _scenario_args(self, p):
        return ["--flow", str(p["flow"]), "--cycle", str(p["cycle"]), "--speed", str(p["speed"]),
                "--seed", str(p["seed"]), "--end", str(p["end"])]

    def _update_offsets(self):
        try:
            v = float(str(self.v["speed"].get()).replace(",", "."))
            c = int(float(self.v["cycle"].get()))
            if not (30 <= v <= 80 and 60 <= c <= 150):
                raise ValueError
        except (ValueError, tk.TclError):
            self.offset_lbl.config(text="(nhập V trong 30–80 km/h, C trong 60–150 s)")
            return
        o2 = compute_offsets(v, c)["offset_cfg"]
        kb1 = KB1_CHOICES.get(self.v["kb1"].get(), "random")
        o1 = resolve_offsets(Config(mode="independent", cycle=c, kb1_offsets=kb1))
        g = round(c * 50 / 90)
        head = "        " + "".join(f"{n:>6}" for n in NODE_IDS)
        line2 = "KB2   : " + "".join(f"{o:>6}" for o in o2)
        line1 = "KB1   : " + "".join(f"{o:>6}" for o in o1)
        info = (f"Pha: xanh chính {g} s · vàng 3 s · xanh phụ {c - g - 6} s · vàng 3 s"
                f"   |   dải xanh lý tưởng {g} s → E = {100 * g / c:.1f}%")
        self.offset_lbl.config(text="\n".join([head, line2, line1, info]))

    # ------------------------------------------------------------------ chạy tiến trình
    def _spawn(self, cmd, title):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self._log(f"\n▶ {title}\n")
        p = subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace", env=env,
                             creationflags=flags, start_new_session=(os.name != "nt"))
        self.procs.append(p)
        threading.Thread(target=self._pump, args=(p,), daemon=True).start()
        return p

    def _pump(self, p):
        for line in p.stdout:
            if any(k in line for k in ("Retrying in", "Could not connect to TraCI", "Fontconfig")):
                continue                       # thông báo bình thường khi sumo-gui đang khởi động
            self.logq.put(line)
        p.wait()

    def run_gui(self, only):
        p = self.params()
        if not p:
            return
        cmd = [PY, str(HERE / "demo.py"), "--screen", str(self.winfo_screenwidth()),
               str(self.winfo_screenheight()), "--delay", str(p["delay"]), "--color", p["color"],
               "--focus", p["focus"], "--theme", p["theme"], "--font", str(p["font"]),
               "--kb1-offsets", p["kb1"]] + self._scenario_args(p)
        if only:
            cmd += ["--only", only]
        if p["track"]:
            cmd += ["--track", "auto"]
        if p["paused"]:
            cmd.append("--paused")
        if not p["hud"]:
            cmd.append("--no-hud")
        if not p["keep"]:
            cmd.append("--close-on-end")
        name = {None: "KB1 + KB2 cạnh nhau", "independent": "KB1", "greenwave": "KB2"}[only]
        self._spawn(cmd, f"Mở sumo-gui: {name}  (Q={p['flow']:.0f} xe/h, C={p['cycle']} s, "
                         f"V={p['speed']:.0f} km/h, seed {p['seed']})")

    def run_compare(self):
        p = self.params()
        if not p:
            return

        def job():
            res = {}
            for mode in ("independent", "greenwave"):
                out = HERE / "runs" / f"compare_{mode}"
                cmd = [PY, str(HERE / "runner.py"), "--mode", mode, "--out", str(out),
                       "--kb1-offsets", p["kb1"]] + self._scenario_args(p)
                self.logq.put(f"\n▶ Đang chạy {'KB1' if mode == 'independent' else 'KB2'} "
                              f"(không giao diện, khoảng 15 giây)...\n")
                proc = subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.DEVNULL,
                                        stderr=subprocess.PIPE, text=True,
                                        encoding="utf-8", errors="replace",
                                        env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                                        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                                        start_new_session=(os.name != "nt"))
                self.procs.append(proc)
                _, err = proc.communicate()
                mfile = out / "metrics.json"
                if proc.returncode != 0 or not mfile.exists():
                    self.logq.put(f"LỖI khi chạy {mode}:\n{err[-1500:]}\n")
                    return
                res[mode] = json.loads(mfile.read_text(encoding="utf-8"))
            self.logq.put(self._compare_table(res, p))

        threading.Thread(target=job, daemon=True).start()

    @staticmethod
    def _compare_table(res, p):
        a, b = res["independent"], res["greenwave"]
        lines = [f"\nSO SÁNH KB1 vs KB2   (Q={p['flow']:.0f} xe/h, C={p['cycle']} s, "
                 f"V={p['speed']:.0f} km/h, seed {p['seed']}, {p['end']} s)",
                 f"{'Chỉ số':<30}{'KB1':>10}{'KB2':>10}{'Thay đổi':>12}", "-" * 62]
        for key, label, fmt in METRICS:
            x, y = a[key], b[key]
            ch = f"{100 * (y - x) / x:+.1f}%" if x else "—"
            lines.append(f"{label:<30}{fmt.format(x):>10}{fmt.format(y):>10}{ch:>12}")
        lines.append(f"Nhóm thống kê: KB1 {a['cohort_done']}/{a['cohort_n']} xe, "
                     f"KB2 {b['cohort_done']}/{b['cohort_n']} xe hoàn thành")
        if p["end"] < 3600:
            lines.append("Lưu ý: thời gian mô phỏng < 3600 s nên nhóm thống kê ít xe hơn, "
                         "số liệu kém ổn định hơn so với báo cáo.")
        return "\n".join(lines) + "\n"

    def run_all(self):
        p = self.params()
        if not p:
            return
        n = 8 * 2 * p["seeds"]
        if not messagebox.askyesno("Chạy toàn bộ KB1–KB4",
                                   f"Sẽ chạy {n} lượt mô phỏng (8 trường hợp × 2 kịch bản × "
                                   f"{p['seeds']} seed).\nMất khoảng vài phút. Tiếp tục?"):
            return
        jobs = max(1, min(4, (os.cpu_count() or 2) - 1))
        self._spawn([PY, str(HERE / "run_experiments.py"), "--seeds", str(p["seeds"]),
                     "--jobs", str(jobs)], f"Chạy toàn bộ KB1–KB4 ({n} lượt, {jobs} luồng)")

    def run_plot(self):
        p = self.params()
        if not p:
            return
        png = HERE / "time_space.png"

        def job():
            proc = self._spawn([PY, str(HERE / "plot_time_space.py"), "--seed", str(p["seed"]),
                                "--out", str(png)], "Vẽ biểu đồ không gian – thời gian (KB1, KB2)")
            proc.wait()
            if proc.returncode == 0 and png.exists():
                self.logq.put(f"Đã lưu {png.name} - đang mở ảnh.\n")
                self.after(0, lambda: self._open(png))

        threading.Thread(target=job, daemon=True).start()

    def stop_all(self):
        n = 0
        for p in self.procs:
            if p.poll() is None:
                self._kill_tree(p)
                n += 1
        self.procs = []
        self._log(f"\n■ Đã dừng {n} tiến trình (kể cả các cửa sổ sumo-gui).\n" if n
                  else "\n(Không có gì đang chạy.)\n")

    @staticmethod
    def _kill_tree(p):
        """Dừng tiến trình cùng mọi tiến trình con (runner.py, sumo-gui)."""
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                import signal
                os.killpg(os.getpgid(p.pid), signal.SIGTERM)
        except Exception:
            p.kill()

    # ------------------------------------------------------------------ tiện ích
    def _log(self, text):
        self.log.insert("end", text)
        self.log.see("end")

    def _drain_log(self):
        try:
            while True:
                self._log(self.logq.get_nowait())
        except queue.Empty:
            pass
        self.after(100, self._drain_log)

    @staticmethod
    def _open(path):
        path = str(path)
        if os.name == "nt":
            os.startfile(path)                                    # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def _on_close(self):
        if any(p.poll() is None for p in self.procs):
            if not messagebox.askyesno("Thoát", "Vẫn còn mô phỏng đang chạy. Dừng tất cả và thoát?"):
                return
            self.stop_all()
        self.destroy()


if __name__ == "__main__":
    Launcher().mainloop()
