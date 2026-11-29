# src/ — Mã tái lập DySec

Toàn bộ mã của nhóm: thu trace trong VM (`trace/`), trích 36 đặc trưng từ log thô (`extractor/`), huấn luyện và chấm điểm (`train/`), phân tích kết quả và vẽ hình (`analysis/`), chọn 270 gói mới (`selection/`).
Đã thu trace thật cho 270 gói trên hai môi trường (Run A: Ubuntu 24.04, Run B: Ubuntu 20.04); số liệu ở `results/`, diễn giải ở [`../docs/3-thuc-nghiem/19-KET-QUA-DANH-GIA.md`](../docs/3-thuc-nghiem/19-KET-QUA-DANH-GIA.md).
Đặc tả thiết kế: [05](../docs/2-tai-lap/05-THIET-KE-THU-TRACE.md), [06](../docs/2-tai-lap/06-THIET-KE-EXTRACTOR.md), [07](../docs/2-tai-lap/07-THIET-KE-TRAIN-INFERENCE.md) (viết trước khi chạy; xem khung trạng thái ở đầu từng file).

## Cấu trúc

```
src/
├── trace/        thu trace trong VM + vòng điều phối trên host (xem trace/README.md)
├── extractor/
│   ├── syscall_categories.py        bảng phân nhóm syscall (10 nhóm, 68 syscall)
│   ├── parse_strace.py              SysCall + Pattern (43/78 feature)
│   ├── parse_opensnoop.py           12 feature
│   ├── parse_tcp.py                 8 feature
│   ├── parse_filetop.py             9 feature
│   ├── parse_install.py             6 feature + install_status
│   ├── extract_one.py               gộp 5 parser -> 1 dict/gói (layout "flat", dùng cho 270 gói mới)
│   ├── build_dataset.py             gộp log của cả một run thành 1 CSV
│   ├── static_scan.py               quét tĩnh setup.py/pyproject.toml (baseline tĩnh)
│   └── verify_against_raw.py        đối chiếu với CSV tác giả trên 100 gói mẫu (06 mục 12)
├── train/
│   ├── config.py                    36 cột (NUM_COLS/TEXT_COLS), đường dẫn, siêu tham số
│   ├── data.py                      load_joined(), build_matrix()
│   ├── experiments.py               bộ cột cho E0/E1/E2/E3/E4
│   ├── models.py                    dựng RF/DT/SVM/GB theo tên
│   ├── metrics.py                   metric + 4 phép kiểm tính nhất quán
│   ├── fit_pipeline.py              script chính: huấn luyện + đánh giá
│   ├── score.py, score_one.py       chấm điểm gói mới bằng artifact đã huấn luyện (RQ3)
│   ├── seed_check.py                kiểm tra 6 seed
│   └── calibration_full_columns.py  script chẩn đoán (xem phần "Phát hiện" dưới)
├── analysis/     analyze_run.py (metric, CI Wilson, phân tầng, phân loại lỗi), baselines_cv.py, baseline_confound.py,
│                 strata_ttp.py, ablate_dependency.py, window_experiment.py, diag_rf.py, evidence_numbers.py,
│                 make_slide_charts.py / make_slide_diagrams.py / make_extra_charts.py (vẽ hình)
├── selection/    select_new_packages.py (chọn 270 gói), split_benign.py, make_data_card.py, selection.csv, work_queue_*.csv
├── artifacts/    4 mô hình E0-clean (.pkl: vectorizer + scaler + model)
├── results/      mọi số liệu: results.csv, run{A,B}_analysis/, ablate_*.csv, baselines_*.csv ...
├── work_queue_*.csv, q_*.csv   danh sách gói của từng lượt chạy (manifest)
└── demo.py       demo một gói, hai bản (xem ../demo/README.md)
```

## Chạy

Chạy mọi lệnh từ thư mục `src/`, Python 3.8 và scikit-learn 1.3.2 (xem `../requirements-lock.txt`).

```bash
cd src
python -m train.fit_pipeline --variants E0-clean --models RF,DT,GB,SVM --svm-fast   # mô hình chính
python -m train.fit_pipeline --variants E0-leak,E1,E2,E4 --models RF,DT,GB          # biến thể: leak / bỏ nhóm đặc trưng / siêu tham số theo repo tác giả
python -m train.fit_pipeline --variants E3 --models RF,DT --no-cv                   # E3: chỉ dùng đuôi tên gói (chứng minh confound), test 1,0000
```

Tham số: `--variants` (E0-leak,E0-clean,E1,E2,E3,E4) · `--models` (RF,DT,GB,SVM) ·
`--no-cv` (bỏ 5-fold CV) · `--svm-fast` (LinearSVC+Calibrated thay cho SVC kernel
linear — SVC tuyến tính gốc mất ~4.5 giờ trên ~168k chiều, xem 07 §2.3) ·
`--no-artifact` (không ghi .pkl).

Repo chỉ kèm 4 mô hình E0-clean; muốn dùng E0-leak/E1/E2/E4 thì huấn luyện lại bằng lệnh trên.

## Extractor — kiểm chứng trên log thô

```bash
python -m extractor.verify_against_raw
```

Chạy trên 100 gói malicious mẫu (duy nhất có đủ cả 5 loại log trong bộ mẫu
`QUT-DV25_Datasets`). Tóm tắt (chi tiết: [`../06-THIET-KE-EXTRACTOR.md`](../docs/2-tai-lap/06-THIET-KE-EXTRACTOR.md) §12):

| Nhóm | Khớp chính xác |
|---|---|
| SysCall (`Total_System_Calls`, `Unique_System_Calls`, 6 cột `*_Operations`) | 94–100% |
| Pattern_1..5 | 94% |
| Install (`Total/Direct/Indirect_Dependency_Count`) | 98–100% |
| Opensnoop (`Root`, `Sys`) | 100% — còn lại (`Temp/Home/User/Etc/Other`) sai số <2%, không khớp tuyệt đối |
| TCP (`Total_Entries`, `Unique_C-COMM`, `Local_Port_Access`) | ~100% |
| TCP (`Local/Remote_IP`, `Remote_Port`) | **0%** — không tái lập được, xem giải thích dưới |

3 phát hiện mới (chỉ lộ ra khi chạy code, không thấy khi đọc đặc tả — đã sửa ngay trong `06-THIET-KE-EXTRACTOR.md` §12):
1. `strace`: CSV tác giả chỉ tính trên **1 file "chính"** (`basepid==tid`), không cộng dồn mọi tiến trình con như đặc tả ban đầu giả định.
2. `install log`: **không** loại gói đích khỏi `Total_Dependencies` — lấy thô toàn bộ dòng `Successfully installed`.
3. `opensnoop`: dòng header `PID COMM FD ERR PATH` có thể dính vào PATH **nhiều lần** trong 1 file, và các dòng đó **không** bị loại trong CSV gốc — vẫn đếm vào `Other_DIR_Installation`.

**TCP IP/Port không tái lập được** — không phải lỗi parser: log mẫu của 1 gói chỉ có 40 remote-IP phân biệt nhưng CSV ghi 367, chênh lệch không thể giải thích bằng lỗi đọc file. Giả thuyết hợp lý nhất: log mẫu khác với log thật đã tạo ra dòng CSV đó (retry, hoặc DNS/CDN trả IP khác nhau giữa 2 lần trace). **Ảnh hưởng RQ3:** nhóm TCP phụ thuộc đích mạng sẽ không ổn định giữa dữ liệu train (của tác giả) và 270 gói tự thu — cân nhắc dùng mô hình E1/E2 (đã bỏ nhóm TCP) cho RQ3 thay vì E0.

## Checksum đã xác nhận khi chạy thật (07 §11, bước 1–2)

| # | Phép kiểm | Kỳ vọng | Kết quả |
|---|---|---|---|
| 1 | Số dòng sau join 6 CSV | 14,271 | ✅ 14,271 |
| 2 | Phân bố nhãn | 7,127 / 7,144 | ✅ khớp — sau khi sửa 1 lỗi Excel (xem dưới) |
| 3 | Số chiều n-gram trên 10 cột `Pattern_*` | 1,473 | ✅ 1,473 |
| 4 | Kích thước tập test (15%) | ≈2,141 | ✅ 2,141 |

## Hai phát hiện mới khi CHẠY THẬT code (không thấy được khi chỉ đọc)

**① Lỗi Excel trong CSV gốc.** 1 gói có tên toàn chữ số (`5345345345345345`,
rõ là gói test/troll) bị `QUT-DV25_Filetop_Traces.csv` lưu lại dưới dạng khoa
học `5.35E+15`, còn 5 CSV khác giữ nguyên dạng số. Join `inner` theo
`Package_Name` ban đầu mất đúng 1 dòng (14,270 thay vì 14,271) ở ranh giới
chính xác dự đoán trong 07. Xử lý: `config.NAME_FIXES` ánh xạ ngược trước khi
merge.

**② `E0-leak` (36 cột) không ra đúng 95.99% như kỳ vọng ở 07 §11 bước 3.**
Đo được: RF theo bài (100/8) → **0.8996**; RF theo repo (10/10) → **0.8949**.//
Lý do: đọc lại `TML CombinedTraces.ipynb` (03 §8.1) cho thấy code thật của tác
giả **không** giới hạn theo 36 cột đã chọn ở file 04 — nó tự động gộp **TẤT CẢ**
cột của dataset đã ghép (`categorical_columns = [c for c in data.columns if
dtype==object]`, `numerical_columns` tương tự) làm input. Tái lập theo đúng
cách đó (`calibration_full_columns.py`, 78 cột thô → 48 số + 30 text) với
RF(10,10) + leak cho **0.9902** — gần mốc 0.9599 của bài hơn nhiều so với
0.90 khi dùng 36 cột.

→ **Kết luận giữ nguyên:** pipeline sản xuất (E0–E4, dùng cho RQ3) tiếp tục
dùng đúng 36 cột đã chốt ở file 04/07 — đây là lựa chọn phương pháp có chủ
đích, bám theo con số "36 feature" mà *bài báo* công bố, không bám theo hành
vi "gộp hết mọi cột" của code repo (vốn không khớp mô tả 36 feature trong bài,
và cũng không rõ cột nào thuộc `v3.csv` gốc mà chúng ta không có). Khoảng cách
0.8996 (36 cột) vs 0.9599 (của bài) vs 0.9902 (toàn bộ cột, mô phỏng repo) được
ghi lại trong `results/calibration_full_columns.json` làm bằng chứng, không
dùng để chỉnh lại E0–E4.

Chạy chẩn đoán: `python -m train.calibration_full_columns`

## Chấm điểm gói mới (`score.py`, RQ3)

```bash
python -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --self-test 2141
python -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --input <csv_cua_extractor>
```

- `--self-test N`: lấy N dòng **ngẫu nhiên từ tập test 15%** của chính dữ liệu tác giả để kiểm chứng `score()` hoạt động đúng. Đã xác nhận: `--self-test 2141` (toàn bộ tập test) cho đúng **0.9809** — khớp tuyệt đối với Test Acc đo được lúc train (`results.csv`, dòng `E0-clean/GB`).
- `--input <csv>`: dùng với CSV do `extractor.build_dataset` sinh ra (schema 78 cột thô, file 06 §3). Cột thiếu hẳn 1 nhóm (ví dụ thiếu log TCP) sẽ tự điền `0`/`''` và đánh dấu `partial=True`, không crash.
- Model khuyến nghị cho RQ3: **`pipeline_E0-clean_GB.pkl`** — `fit_scope=train_only` (không rò rỉ), accuracy cao nhất trong 4 model hợp pháp (0.9809).
- Artifact giữ `num_cols`/`text_cols` riêng của chính nó (không lấy từ `config.py` hiện tại) — đổi `config.py` sau này không làm hỏng artifact cũ.

## Lưu ý về phép kiểm `f1_between_p_r` (07 §10.3, phép kiểm #2)

Hầu hết các dòng kết quả (8/11) **không qua** được phép kiểm `min(P,R) ≤ F1 ≤
max(P,R)` — nhưng chỉ lệch rất nhỏ (ví dụ RF/E0-leak: P=0.9070, R=0.8996,
F1=0.8991, lệch 0.0005). Đây **không phải lỗi code**: với `average='weighted'`,
sklearn lấy trung bình có trọng số của P, R, F1 **tính riêng theo từng lớp**
(mỗi lớp tự thoả `min(Pi,Ri) ≤ F1i ≤ max(Pi,Ri)`), nhưng cộng gộp theo trọng số
thì bất đẳng thức tổng quát **không được bảo toàn**. Phép kiểm #1 (`recall ==
accuracy`), #3 (tổng ma trận nhầm lẫn = kích thước test) và #4 (`TP+FN` = số
mẫu độc trong test) vẫn phải đúng tuyệt đối — các dòng trên đều qua 3 phép này.
