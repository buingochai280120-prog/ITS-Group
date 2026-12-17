#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gui_view.py - Phần trình diễn (demo) bằng sumo-gui cho runner.py.

Module này CHỈ lo phần hiển thị, không đụng vào phần đo đạc của runner.py:
cùng một seed thì kết quả 5 chỉ số vẫn giống hệt khi chạy không giao diện.

Tính năng:
  * Tô màu xe theo tốc độ (đỏ = đứng, vàng = chậm, xanh lá = chạy đều)
    hoặc theo số lần đã dừng trong đoạn N1-N5 (xanh lá 0, vàng 1, cam 2, đỏ >= 3).
  * Đèn báo lớn phía trên mỗi nút N1..N5, đổi màu theo đèn của trục chính
    -> nhìn cả tuyến vẫn thấy "con sóng xanh" chạy dọc theo đường.
  * Bảng thông tin trực tiếp (HUD) trên màn hình: kịch bản, thời gian, số xe đang dừng,
    S và TT tạm tính của các xe đã đi hết N1-N5.
  * Chọn vùng nhìn (cả tuyến hoặc phóng to vào một nút), bám theo một xe,
    chỉnh tốc độ phát, bắt đầu ở trạng thái tạm dừng, giữ cửa sổ sau khi chạy xong,
    chụp ảnh màn hình tại các thời điểm chọn trước (để đưa vào báo cáo).

Chữ hiển thị trong sumo-gui viết không dấu vì font của sumo-gui không có đủ ký tự tiếng Việt.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from corridor import APPROACH_EDGES, L_TOTAL, MAIN_LANES, NODE_IDS, NODE_X

VIEW = "View #0"

# Bảng màu (RGBA)
C_GREEN = (40, 180, 70, 255)
C_YELLOW = (240, 190, 30, 255)
C_ORANGE = (240, 120, 30, 255)
C_RED = (215, 40, 40, 255)
C_GREY = (150, 150, 150, 255)
C_TEXT = (20, 20, 20, 255)

SIGNAL_COLOR = {"G": C_GREEN, "g": C_GREEN, "y": C_YELLOW, "Y": C_YELLOW,
                "r": C_RED, "R": C_RED}


@dataclass
class GuiOptions:
    delay_ms: int = 100                 # độ trễ mỗi bước (ms) - chỉnh lại được bằng thanh Delay
    keep_open: bool = False             # không tự đóng cửa sổ khi chạy xong
    paused: bool = False                # mở cửa sổ ở trạng thái tạm dừng, bấm Play để chạy
    color: str = "speed"                # "speed" | "stops" | "none"
    focus: str = "all"                  # "all" | "N1".."N5"
    track: Optional[str] = None         # None | "auto" | id xe (vd "main.206")
    hud: bool = True                    # bảng thông tin + đèn báo trên mỗi nút
    scheme: str = "light"               # "light" (nền trắng) | "dark" (nền tối)
    window: Optional[Tuple[int, int, int, int]] = None   # (rộng, cao, x, y) của cửa sổ
    snapshots: List[float] = field(default_factory=list)  # các thời điểm (s) chụp ảnh màn hình
    font_px: int = 18                   # cỡ chữ (pixel) của bảng thông tin và nhãn nút


# ----------------------------------------------------------------------------------------
# 1) Tệp cấu hình giao diện (viewsettings) - nạp bằng tham số -g của sumo-gui
# ----------------------------------------------------------------------------------------
def _viewport(focus: str) -> Tuple[float, float, float]:
    """(zoom, x, y) cho vùng nhìn ban đầu.
    zoom của SUMO tính theo % so với khung "vừa toàn mạng" nên không phụ thuộc kích thước cửa sổ."""
    if focus in NODE_IDS:
        x = NODE_X[NODE_IDS.index(focus)]
        return 900.0, x - 60.0, 10.0
    return 95.0, L_TOTAL / 2.0, 60.0


def write_gui_settings(path: Path, opt: GuiOptions) -> Path:
    dark = opt.scheme == "dark"
    bg = "30,32,36" if dark else "255,255,255"
    name_col = "230,230,230" if dark else "20,20,20"
    # Lưu ý (đã thử trên SUMO 1.29): KHÔNG khai báo poi_minSize / vehicle_minSize - các thuộc tính
    # này làm sumo-gui ẩn luôn đèn báo. Cỡ chữ ở chế độ constantSize xấp xỉ 1/3,5 giá trị khai báo,
    # nên nhân font_px với 3,5 để ra đúng số pixel mong muốn.
    zoomed = opt.focus in NODE_IDS or bool(opt.track)   # phóng to vào nút hoặc bám theo xe
    exag = "1.60" if zoomed else "5.00"          # nhìn cả tuyến thì phóng to xe cho dễ thấy
    zoom, x, y = _viewport(opt.focus)
    road = "95,98,104" if dark else "110,110,110"
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<viewsettings>
    <scheme name="greenwave_demo">
        <opengl antialiase="1"/>
        <background backgroundColor="{bg}" showGrid="0"/>
        <vehicles vehicleMode="0" vehicleQuality="2"
                  vehicle_exaggeration="{exag}" vehicle_constantSize="0" showBlinker="1"
                  vehicleName_show="0"/>
        <junctions junctionMode="0" junctionName_show="0" drawLinkTLIndex_show="0"
                   drawLinkJunctionIndex_show="0"/>
        <pois poi_exaggeration="1.00" poi_constantSize="0"
              poiName_show="1" poiName_size="{opt.font_px * 3.5:.0f}" poiName_color="{name_col}"
              poiName_constantSize="1"/>
        <edges laneEdgeMode="0" laneShowBorders="1" showLinkDecals="1" showLinkRules="1"
               edgeName_show="0" streetName_show="0">
            <colorScheme name="uniform">
                <entry color="{road}" name="road"/>
            </colorScheme>
        </edges>
    </scheme>
    <delay value="{opt.delay_ms}"/>
    <viewport zoom="{zoom:.1f}" x="{x:.1f}" y="{y:.1f}"/>
</viewsettings>
"""
    path.write_text(xml, encoding="utf-8")
    return path


def sumo_gui_args(outdir: Path, opt: GuiOptions) -> List[str]:
    """Các tham số dòng lệnh bổ sung cho sumo-gui."""
    settings = write_gui_settings(outdir / "gui_settings.xml", opt)
    args = ["-g", str(settings), "--delay", str(opt.delay_ms)]
    if not opt.paused:
        args.append("--start")
    if not opt.keep_open:
        args.append("--quit-on-end")
    if opt.window:
        w, h, x, y = opt.window
        args += ["--window-size", f"{w},{h}", "--window-pos", f"{x},{y}"]
    return args


# ----------------------------------------------------------------------------------------
# 2) Cập nhật giao diện mỗi bước mô phỏng (gọi từ vòng lặp của runner.py)
# ----------------------------------------------------------------------------------------
class GuiView:
    def __init__(self, conn, cfg, opt: GuiOptions, outdir: Path):
        self.conn, self.cfg, self.opt, self.outdir = conn, cfg, opt, Path(outdir)
        self.tracked: Optional[str] = None
        self.hud_id: Optional[str] = None
        self.lamp_ids: Dict[str, str] = {}
        self.main_link: Dict[str, int] = {}
        self.snaps = sorted(opt.snapshots)
        self._last_signal: Dict[str, str] = {}
        if opt.hud:
            self._setup_lamps()

    # ---- đèn báo lớn trên mỗi nút ---------------------------------------------------
    def _setup_lamps(self):
        for nid, edge in zip(NODE_IDS, APPROACH_EDGES):
            links = self.conn.trafficlight.getControlledLinks(nid)
            idx = next(i for i, lk in enumerate(links) if lk and lk[0][0].startswith(edge + "_"))
            self.main_link[nid] = idx
            x = NODE_X[NODE_IDS.index(nid)]
            pid = f"{nid}"
            if self.opt.focus in NODE_IDS or self.opt.track:
                # phóng to vào 1 nút hoặc bám theo xe: đèn báo nhỏ, đặt cạnh vạch dừng của trục chính
                px, py, d = x - 22.0, 16.0, 7.0
            else:
                # nhìn cả tuyến: đèn báo lớn phía trên mỗi nút
                px, py, d = x, 75.0, 60.0
            self.conn.poi.add(pid, px, py, C_GREY, poiType="lamp", layer=100, width=d, height=d)
            self.lamp_ids[nid] = pid

    def _update_lamps(self):
        for nid, pid in self.lamp_ids.items():
            ch = self.conn.trafficlight.getRedYellowGreenState(nid)[self.main_link[nid]]
            if self._last_signal.get(nid) != ch:
                self.conn.poi.setColor(pid, SIGNAL_COLOR.get(ch, C_GREY))
                self._last_signal[nid] = ch

    # ---- bảng thông tin (HUD) --------------------------------------------------------
    def _update_hud(self, t: float, vehs: Dict, halted: int):
        done = [s for s in vehs.values() if s.t_out is not None]
        if done:
            s_avg = sum(s.stops for s in done) / len(done)
            tt_avg = sum(s.t_out - s.t_in for s in done) / len(done)
            stats = f"S={s_avg:.2f} lan/xe  TT={tt_avg:.0f}s  ({len(done)} xe)"
        else:
            stats = "S=--  TT=--"
        mode = "KB1 doc lap" if self.cfg.mode == "independent" else "KB2 lan song xanh"
        phase = "khoi dong" if t < self.cfg.warmup else "do dac"
        text = (f"{mode}  |  t={t:.0f}s ({phase})  |  dang dung: {halted} xe  |  {stats}")
        # ID của POI chính là chữ hiển thị -> mỗi lần đổi chữ thì xóa POI cũ, tạo POI mới
        if self.hud_id:
            self.conn.poi.remove(self.hud_id)
        if self.tracked and self.tracked in self.conn.vehicle.getIDList():
            hx, hy = self.conn.vehicle.getPosition(self.tracked)[0] - 60.0, 28.0
        elif self.opt.focus in NODE_IDS:
            hx = NODE_X[NODE_IDS.index(self.opt.focus)] - 80.0
            hy = 50.0
        else:
            hx, hy = L_TOTAL / 2.0, 330.0
        self.conn.poi.add(text, hx, hy, (0, 0, 0, 0), poiType="hud", layer=101)
        self.hud_id = text

    # ---- tô màu xe -------------------------------------------------------------------
    def _color_vehicles(self, vehs: Dict):
        mode = self.opt.color
        if mode == "none":
            return
        for vid in self.conn.vehicle.getIDList():
            if mode == "speed":
                v = self.conn.vehicle.getSpeed(vid)
                vmax = self.cfg.v_ms
                c = C_RED if v < 0.1 else C_YELLOW if v < 0.5 * vmax else C_GREEN
            else:                                     # "stops"
                s = vehs.get(vid)
                k = s.stops if s else 0
                c = (C_GREEN, C_YELLOW, C_ORANGE)[k] if k < 3 else C_RED
            self.conn.vehicle.setColor(vid, c)

    # ---- bám theo xe -----------------------------------------------------------------
    def _update_tracking(self, t: float, vehs: Dict):
        tr = self.opt.track
        if not tr:
            return
        ids = set(self.conn.vehicle.getIDList())
        if self.tracked:
            if self.tracked in ids:
                # bảng thông tin đi theo xe
                if self.hud_id:
                    x = self.conn.vehicle.getPosition(self.tracked)[0]
                    self.conn.poi.setPosition(self.hud_id, x - 60.0, 28.0)
                return
            if tr != "auto":
                return                     # xe chỉ định đã ra khỏi mạng -> thôi bám
            self.tracked = None            # chế độ auto: chuyển sang xe kế tiếp
        if tr == "auto":
            # xe mới phát gần nhất sau giai đoạn khởi động
            cand = [(s.depart, v) for v, s in vehs.items()
                    if s.depart >= self.cfg.warmup and v in ids and s.t_in is None]
            tr = max(cand)[1] if cand else None
        if tr and tr in ids:
            self.conn.gui.trackVehicle(VIEW, tr)
            self.conn.gui.setZoom(VIEW, 1400.0)
            self.conn.vehicle.highlight(tr, (30, 110, 255, 255), size=9)   # vòng xanh dương quanh xe
            self.tracked = tr
            print(f"[demo] dang bam theo xe {tr}")

    # ---- gọi mỗi bước ------------------------------------------------------------------
    def _halted(self) -> int:
        return sum(self.conn.lane.getLastStepHaltingNumber(f"{e}_{i}")
                   for e in APPROACH_EDGES for i in range(MAIN_LANES))

    def update(self, t: float, vehs: Dict):
        self._color_vehicles(vehs)
        self._update_tracking(t, vehs)
        if self.opt.hud:
            self._update_lamps()
            if int(t) % 5 == 0:                       # cập nhật chữ 5 s một lần cho đỡ nháy
                self._update_hud(t, vehs, self._halted())
        while self.snaps and t >= self.snaps[0]:
            ts = self.snaps.pop(0)
            png = self.outdir / f"snapshot_{self.cfg.mode}_{int(ts)}s.png"
            self.conn.gui.screenshot(VIEW, str(png))
            print(f"[demo] da chup man hinh: {png}")
