# Mô phỏng làn sóng xanh (Green Wave) trên tuyến 5 nút giao N1–N5

Mã nguồn mô phỏng cho **Đề tài 9** (SUMO + Python/TraCI), bám theo thiết kế ở Chương 3–4 của báo cáo.

## Chạy ngay (không cần gõ lệnh)

* **Windows:** giải nén, nhấp đúp **`run.bat`**.
* **macOS / Linux:** `bash run.sh`

Lần đầu, tệp này tự cài thư viện (`pip install -r requirements.txt`, mất vài phút, cần mạng).
Sau đó nó mở **cửa sổ điều khiển** (`launcher.py`):

| Khu vực | Làm gì |
|---|---|
| Thông số kịch bản | Lưu lượng, chu kỳ C, tốc độ thiết kế V, seed, thời gian mô phỏng, kiểu offset của KB1 |
| Hiển thị sumo-gui | Màu xe, vùng nhìn (cả tuyến / từng nút), nền sáng/tối, tốc độ phát, cỡ chữ, bám xe, tạm dừng lúc mở |
| Offset sẽ dùng | Bảng offset KB1/KB2 và phân pha, **tự tính lại ngay** khi đổi V hoặc C |
| Nút chạy | KB1 + KB2 cạnh nhau · chỉ KB1 · chỉ KB2 · so sánh nhanh (không giao diện, in bảng % thay đổi) · toàn bộ KB1–KB4 · vẽ biểu đồ không gian – thời gian · dừng tất cả |
| Kết quả / nhật ký | 5 chỉ số của từng lần chạy |

Trong lúc sumo-gui đang chạy vẫn chỉnh được trực tiếp: kéo thanh **Delay** để chậm/nhanh,
bấm ⏸ / ▶ để dừng/chạy tiếp, lăn chuột để phóng to, chuột phải vào đèn → *Show Phases*,
chuột phải vào xe → *Start Tracking* / *Show Parameter*.

Yêu cầu: Python 3.10 trở lên (bản cài từ python.org đã có sẵn tkinter). Không cần cài SUMO riêng
vì gói `eclipse-sumo` đã gồm sumo, sumo-gui và netconvert. Nếu máy đã cài SUMO bản chính thức
thì đặt biến môi trường `SUMO_HOME` trỏ tới thư mục SUMO.

## Cấu trúc

| Tệp | Vai trò |
|---|---|
| `run.bat` / `run.sh` | Tự cài thư viện lần đầu rồi mở cửa sổ điều khiển |
| `launcher.py` | **Cửa sổ điều khiển**: chỉnh thông số, chạy demo, so sánh, vẽ biểu đồ |
| `corridor.py` | Hình học tuyến, **thuật toán tính offset (Mục 3.5)**, sinh tệp `corridor.nod/edg/net/rou/add.xml` và `corridor.sumocfg` |
| `runner.py` | Chạy **một** kịch bản qua TraCI, tính 5 chỉ số MOEs, ghi `tripinfo.xml`, `metrics.json` |
| `run_experiments.py` | Chạy **toàn bộ KB1–KB4**, nhiều seed, xuất `results/summary.csv` và bảng so sánh |
| `plot_time_space.py` | Vẽ biểu đồ không gian – thời gian (Hình 2.6 / 3.3) cho KB1 và KB2 |
| `gui_view.py` | Phần **hiển thị** khi chạy sumo-gui: tô màu xe, đèn báo trên nút, bảng thông tin, bám xe, chụp ảnh. Không ảnh hưởng số liệu đo |
| `demo.py` | Mở **KB1 và KB2 cạnh nhau** trong hai cửa sổ sumo-gui bằng một lệnh |

## Chạy nhanh

```bash
python corridor.py                         # in bảng offset (khớp Bảng 3.5.6: 0, 32, 76, 22, 61)

python runner.py --mode independent        # KB1 - đèn độc lập (đối chứng)
python runner.py --mode greenwave          # KB2 - làn sóng xanh
python runner.py --mode greenwave --gui    # xem bằng sumo-gui (xem mục Demo bên dưới)

python runner.py --mode greenwave --flow 1500    # KB3: 600 / 900 / 1200 / 1500 xe/h
python runner.py --mode greenwave --cycle 100    # KB4-A: 80 / 90 / 100 s (offset tự tính lại)
python runner.py --mode greenwave --speed 60     # KB4-B: 40 / 50 / 60 km/h (offset tự tính lại)

python run_experiments.py --seeds 3        # toàn bộ KB1-KB4 (khoảng 13 s / lượt trên 1 CPU)
python run_experiments.py --jobs 4         # chạy song song
python plot_time_space.py                  # xuất time_space.png (gói nén không kèm sẵn ảnh, chạy lệnh này để tạo)
```

## Demo bằng sumo-gui

```bash
python demo.py                              # KB1 (trái) và KB2 (phải), nhìn cả tuyến
python demo.py --color stops                # tô màu xe theo số lần đã dừng
python demo.py --track auto --delay 60      # hai bên cùng bám MỘT chiếc xe (cùng seed)
python demo.py --focus N2 --theme dark      # phóng to vào nút N2, nền tối
python demo.py --screen 2560 1440           # khai báo độ phân giải màn hình để chia đôi đúng
python demo.py --only greenwave             # chỉ mở KB2, toàn màn hình
```

Trên màn hình:

* **Vòng tròn N1…N5** phía trên mỗi nút là đèn của **trục chính** (xanh / vàng / đỏ), nên nhìn cả tuyến
  vẫn thấy được "con sóng xanh" chạy từ N1 sang N5.
* **Màu xe**
  * `--color speed`: đỏ = đang đứng, vàng = chạy chậm (< 1/2 tốc độ thiết kế), xanh lá = chạy đều.
  * `--color stops`: xanh lá = chưa dừng lần nào trong đoạn N1–N5, vàng = 1 lần, cam = 2 lần, đỏ = 3 lần trở lên.
* **Bảng thông tin** (cập nhật 5 s/lần) gồm kịch bản, thời gian, số xe đang dừng, S và TT tạm tính
  của các xe đã đi hết N1–N5.
* **`--track auto`** bám theo xe đầu tiên phát sau giai đoạn khởi động (vòng tròn xanh dương).
  Khi xe đó ra khỏi mạng, chương trình tự chuyển sang xe mới.

Tùy chọn của `runner.py --gui` (demo.py dùng lại các tùy chọn này):

| Tùy chọn | Ý nghĩa | Mặc định |
|---|---|---|
| `--delay MS` | độ trễ mỗi bước, càng lớn càng chậm (chỉnh lại được bằng thanh *Delay*) | 100 |
| `--color speed/stops/none` | cách tô màu xe | speed |
| `--focus all/N1..N5` | vùng nhìn ban đầu | all |
| `--track auto` hoặc `--track main.206` | bám theo xe | không |
| `--theme light/dark` | nền sáng / tối | light |
| `--font PX` | cỡ chữ bảng thông tin | 18 |
| `--kb1-offsets random/zero` | offset của KB1 | random |
| `--paused` | mở ở trạng thái tạm dừng, bấm ▶ để chạy | |
| `--keep-open` | giữ cửa sổ sau khi chạy xong (hộp thoại cuối: chọn **No**) | |
| `--no-hud` | tắt đèn báo và bảng thông tin | |
| `--window W H X Y` | kích thước, vị trí cửa sổ | |
| `--snapshot T1 T2 …` | chụp ảnh màn hình tại các thời điểm (s), lưu vào thư mục đầu ra | |

Ví dụ chụp hình cho báo cáo:
`python runner.py --mode greenwave --gui --delay 0 --focus N2 --color stops --snapshot 900 --window 1600 900 0 0`

Phần giao diện chỉ đổi màu và vẽ thêm nhãn, không tác động lên chuyển động của xe. Cùng seed thì
5 chỉ số **giống hệt** khi chạy không giao diện (đã kiểm tra: KB2 seed 1 cho S = 0,20; D = 19,2 s; TT = 177,5 s ở cả hai chế độ).
Chữ trong sumo-gui viết không dấu vì font của sumo-gui thiếu ký tự tiếng Việt.

## Các quyết định mô hình hóa (cần nắm khi viết báo cáo)

* **Đèn**: chu kỳ 90 s = xanh chính 50 + vàng 3 + xanh phụ 34 + vàng 3, tức đỏ trục chính = 37 s (đúng Mục 3.4).
  Khi đổi chu kỳ, xanh chính = round(C·50/90), xanh phụ = phần còn lại.
* **Offset**: dùng thuộc tính `offset` của `<tlLogic>`; pha xanh chính tại nút k bắt đầu ở thời điểm `t = O_k (mod C)`.
  Đã kiểm tra bằng TraCI: N2 bắt đầu xanh tại giây 32, N3 tại 76, N4 tại 22, N5 tại 61.
* **KB1** (đối chứng): chu kỳ 90 s như KB2 nhưng offset là bộ ngẫu nhiên cố định (`--kb1-offsets random`, seed 2025
  -> `[0, 71, 10, 82, 61]`) hoặc toàn 0 (`--kb1-offsets zero`, phối hợp đồng thời). Cùng seed => cùng lịch phát xe.
* **Mốc đo**: tâm N1 (x = 0) và tâm N5 (x = 2100 m). Tuyến thẳng theo trục x nên vị trí x chính là cự ly dọc tuyến;
  mạng được tạo với `--offset.disable-normalization` để x của TraCI trùng toạ độ nút.
  Thời gian chờ đèn đỏ *trước* tâm N1 không tính vào TT; chờ ở N2–N5 thì có.
* **Nhóm thống kê**: xe phát trong [300 s, 3000 s] (bỏ 300 s khởi động), theo dõi đến hết hành trình.
  Thông lượng đo trong cửa sổ [300 s, 3600 s]. Số xe chưa hoàn thành được báo cáo riêng.
* **Hàng chờ**: `Qmax (xe)` = tổng số xe dừng (v < 0,1 m/s) trên 15 làn tiếp cận N1–N5 ở mỗi bước, lấy max
  (đúng mô tả `runner.py` ở Mục 3.7); `Q (m)` = chiều dài hàng lớn nhất từ vạch dừng đến đuôi xe dừng cuối.
* **Tốc độ mong muốn**: giữ `speedDev = 0.1` mặc định của SUMO nên đoàn xe tự phân tán dần;
  độ trễ D tính theo `v_des` của từng xe như công thức 2.8. Đặt `speed_dev=0` trong `Config` nếu muốn dòng xe đồng nhất.
* `time-to-teleport = -1` để SUMO không "dịch chuyển" xe khi kẹt (tránh làm sai thông lượng/hàng chờ).
* Chiều ngược N5 → N1 mặc định không có xe (`--reverse-flow` để bật); khi đó đèn chính hai chiều xanh cùng lúc.

## Đầu ra mỗi lượt chạy

`metrics.json`, `tripinfo.xml`, `scenario.json` (cấu hình + offset đã dùng) và `trajectories.csv` (nếu `--trajectories`).

## Kết quả chạy thử (3 seed, trường hợp cơ sở: 1200 xe/h, C = 90 s, 50 km/h)

| Chỉ số | KB1 độc lập | KB2 làn sóng xanh | Thay đổi |
|---|---|---|---|
| Số lần dừng S (lần/xe) | 2,67 | 0,20 | −92,3% |
| Độ trễ D (s/xe) | 76,8 | 19,2 | −75,0% |
| Thời gian hành trình TT (s/xe) | 235,0 | 177,4 | −24,5% |
| Số xe dừng cực đại Qmax (xe) | 56,7 | 18,3 | −67,6% |
| Hàng chờ dài nhất Q (m) | 75,7 | 40,6 | −46,4% |
| Thông lượng TH (xe/h) | 1211 | 1197 | −1,2% |
| Tỷ lệ xe đi hết tuyến không dừng | 0% | 79,8% | |

Đây là số liệu chạy trong môi trường của người viết mã (SUMO cài bằng pip); khi chạy lại trên máy bạn
có thể lệch nhẹ do phiên bản SUMO khác. Chạy `python run_experiments.py --seeds 5` để có số liệu ổn định hơn.
