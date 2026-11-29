# DySec: tái lập và đánh giá (NT230, đề R49)

Tái lập DySec, hệ thống phát hiện gói PyPI độc hại bằng phân tích động lúc `pip install` (strace + eBPF → 36 đặc trưng → mô hình ML). Nhóm tự hiện thực toàn bộ pipeline, thu trace 270 gói mới trên hai môi trường VM cách ly, rồi kiểm tra khi nào mô hình đúng, khi nào sai và vì sao.

- **Bài báo:** S. T. Mehedi, C. Islam, G. Ramachandran, R. Jurdak, *DySec: A Machine Learning-Based Dynamic Analysis for Detecting Malicious Packages in PyPI Ecosystem*, IEEE TIFS 21, 2026, doi:10.1109/TIFS.2026.3654388 ([PDF](docs/papers/DySec-A-Machine-Learning-Based-Dynamic-Analysis-For-Detecting-Malicious-Packages-In-PyPI-Ecosystem.pdf)).
- **Nhóm:** Nguyễn Duy Hưng, Ngô Xuân Minh Hoàng, Nguyễn Hoàng Khánh Đăng.
- **Yêu cầu đề:** [`docs/yeu-cau/YC_R49.txt`](docs/yeu-cau/YC_R49.txt).

## Kết quả chính

| | Kết quả | Chi tiết |
|---|---|---|
| Tái lập trên QUT-DV25 (test 2.141 gói) | GB 0,9809 (bài: 0,9411), DT 0,9510 (0,9402), SVM 0,9253 (0,9528), RF 0,9038 (0,9599). 6 seed GB: 0,9867 ± 0,0029 | [`19`](docs/3-thuc-nghiem/19-KET-QUA-DANH-GIA.md) §0 |
| RF không tái lập được ở cấu hình bài nêu | `max_features='sqrt'` chỉ xét ~230/52.910 cột; đặt `max_features=0.3` → 0,9673 | [`diag_rf.csv`](src/results/diag_rf.csv) |
| 270 gói mới (135 độc / 135 lành) | Run A (Ubuntu 24.04): recall 66,7%, FPR 0/135. Run B (20.04): recall 69,6%, FPR 1/135 | [`19`](docs/3-thuc-nghiem/19-KET-QUA-DANH-GIA.md) §1 |
| Gói độc có dependency | recall **0/45** (A) và **0/39** (B); gói không có dependency: 90/90 và 94/96 | [`19`](docs/3-thuc-nghiem/19-KET-QUA-DANH-GIA.md) §2 |
| Nguyên nhân | Tập huấn luyện chỉ có 1/7.127 gói độc có dependency (lành: 3.597/7.144). Phản chứng: thêm 2 dependency thật, giữ payload → **8/8 gói lật sang "lành"** (xác suất trung vị 0,973 → 0,006); nhiễu nền chạy lặp 0/20 | [`16`](docs/1-doi-tuong/16-CONCEPT-MAP-VA-NHAN.md), [`phan_chung_8_goi.csv`](src/results/phan_chung_8_goi.csv) |
| Tác động OS | 0/209 gói đổi nhãn giữa hai OS (McNemar p = 1,0), nhờ chính nhóm đặc trưng dependency | [`18`](docs/3-thuc-nghiem/18-KET-QUA-SO-SANH-A-B.md) |

## Thư mục

```
src/                         mã tái lập (chạy mọi lệnh trong thư mục này)
  trace/                     thu trace trong VM: trace_one.sh, run_remote.sh (host điều phối), netguard.sh,
                             setup_vm.sh, make_counterfactual.sh
  extractor/                 log thô -> 36 đặc trưng (5 parser) + verify_against_raw.py (đối chiếu CSV tác giả)
  train/                     huấn luyện / chấm điểm: E0-leak, E0-clean, E1, E2 × RF/DT/SVM/GB; seed_check
  analysis/                  phân tích kết quả, baseline tĩnh/động, tách biến, cửa sổ thời gian, vẽ hình
  selection/                 chọn 270 gói mới, sinh data card
  artifacts/                 4 mô hình E0-clean đã huấn luyện (RF/DT/SVM/GB, .pkl, scikit-learn 1.3.2)
  results/                   mọi số liệu (csv/json/log); runA_analysis/, runB_analysis/
  work_queue_*.csv, q_*.csv  danh sách gói của từng lượt chạy (manifest)
  demo.py                    demo một gói, hai bản
QUT-DV25_Processed_Datasets/ dữ liệu huấn luyện của tác giả (6 CSV, 14.271 gói)
docs/
  yeu-cau/                   yêu cầu đề R49 và rubric
  1-doi-tuong/               bảng 36 đặc trưng (04), concept map + định nghĩa nhãn + RQ (16), threat model (17)
  2-tai-lap/                 phân tích bài báo (01), repo tác giả (02), QUT-DV25 (03),
                             thiết kế thu trace (05), extractor (06), train/inference (07), sửa code (12)
  3-thuc-nghiem/             quyết định & kế hoạch chạy (10, 11), so sánh A/B (13, 18), kết quả đánh giá (19)
  4-van-hanh/                chạy thử mẫu nhỏ (08), dựng VM (14), cách cài gói (15), hướng dẫn người chạy run
  papers/                    bài báo DySec
figures/                     sơ đồ và biểu đồ (PNG + SVG) + số liệu của từng hình
demo/                        kết quả demo mẫu và cách chạy lại
reports/slide/               slide thuyết trình
DATA_CARD.md                 data card bộ 270 gói mới
requirements-lock.txt        phiên bản thư viện đã dùng
CHECKSUMS.sha256             sha256 mọi file trong repo
```

## Đối chiếu với rubric R49

| Rubric | Minh chứng |
|---|---|
| **1. Hiểu đối tượng** (concept map, threat model, định nghĩa nhãn, bảng đặc trưng) | [`16-CONCEPT-MAP-VA-NHAN.md`](docs/1-doi-tuong/16-CONCEPT-MAP-VA-NHAN.md), [`17-THREAT-MODEL.md`](docs/1-doi-tuong/17-THREAT-MODEL.md), [`04-BANG-36-FEATURE.md`](docs/1-doi-tuong/04-BANG-36-FEATURE.md), [`figures/so-do/`](figures/so-do) |
| **2. Tái lập** (code, môi trường, log, bảng so với bài gốc, seed/phiên bản) | [`src/`](src), [`requirements-lock.txt`](requirements-lock.txt), [`results.csv`](src/results/results.csv), [`seed_check.csv`](src/results/seed_check.csv), [`diag_rf.csv`](src/results/diag_rf.csv), [`19`](docs/3-thuc-nghiem/19-KET-QUA-DANH-GIA.md) §0 |
| **3. Dữ liệu** (manifest, schema, nhãn, data card, script thu thập) | [`DATA_CARD.md`](DATA_CARD.md), [`src/selection/`](src/selection), `src/work_queue_*.csv`, [`03-PHAN-TICH-QUT-DV25.md`](docs/2-tai-lap/03-PHAN-TICH-QUT-DV25.md) (thiên lệch, leakage của dataset gốc) |
| **4. Thực nghiệm** (P/R/F1/FPR, confusion matrix, error taxonomy, CI, threats to validity) | [`19-KET-QUA-DANH-GIA.md`](docs/3-thuc-nghiem/19-KET-QUA-DANH-GIA.md), [`18-KET-QUA-SO-SANH-A-B.md`](docs/3-thuc-nghiem/18-KET-QUA-SO-SANH-A-B.md), `src/results/run{A,B}_analysis/` |
| **5. Tái lập, đạo đức** (README, môi trường, checksum, snapshot/rollback, demo) | README này, [`14-HUONG-DAN-DUNG-VM.md`](docs/4-van-hanh/14-HUONG-DAN-DUNG-VM.md) (snapshot `clean`), [`CHECKSUMS.sha256`](CHECKSUMS.sha256), [`demo/`](demo), mục "An toàn" dưới đây |

## Chạy

Cần Python 3.8 và đúng phiên bản trong `requirements-lock.txt` (mô hình `.pkl` chỉ tải được bằng scikit-learn 1.3.2).

```bash
pip install -r demo/requirements-demo.txt matplotlib==3.7.5   # bản ghim; danh sách đầy đủ: requirements-lock.txt
cd src
python -m train.fit_pipeline --variants E0-clean --models GB      # huấn luyện lại trên QUT-DV25
python -m train.seed_check                                          # kiểm tra 6 seed
python -m analysis.diag_rf                                          # chẩn đoán RF
python -m analysis.evidence_numbers                                 # tính lại các con số dẫn chứng (tự dừng nếu lệch)
```

Repo chỉ kèm 4 mô hình E0-clean. Các biến thể khác (E0-leak, E1, E2) đã có kết quả trong `src/results/`. Cần file mô hình để chạy lại `analysis.ablate_dependency` hoặc `train/score_one.py` (mặc định nạp cả E1/E2 GB) thì huấn luyện lại:

```bash
python -m train.fit_pipeline --variants E0-leak,E1,E2 --models GB    # thêm RF,DT,SVM nếu cần
```

Thu trace gói mới cần VM. Xem [`src/trace/README.md`](src/trace/README.md) và [`docs/4-van-hanh/14-HUONG-DAN-DUNG-VM.md`](docs/4-van-hanh/14-HUONG-DAN-DUNG-VM.md). Lệnh chi tiết cho train/extractor ở [`src/README.md`](src/README.md).

## Dữ liệu

- **QUT-DV25 (đã xử lý)** có sẵn trong repo, dùng để huấn luyện.
- **Log thô mẫu của tác giả** (`QUT-DV25_Datasets/`, 6,5 GB, chỉ dùng cho `extractor.verify_against_raw`) không có trong repo. Tải từ bộ dữ liệu QUT-DV25 của tác giả rồi đặt ở gốc repo.
- **Log thô 270 gói mới** (`runs/`, vài GB) không có trong repo. Mọi đặc trưng đã trích và kết quả chấm điểm của chúng nằm trong `src/results/`.

## An toàn

- Gói độc chỉ được cài trong VM cách ly: `netguard` chặn mạng nội bộ, quay về snapshot `clean` định kỳ, không chạy trên máy thật.
- Repo **không chứa** archive gói độc hay log thô của gói độc. Danh sách gói độc (`src/selection/malicious_download_list.csv`) chỉ ghi tên và đường dẫn trong registry công khai [pypi_malregistry](https://github.com/lxyeternal/pypi_malregistry).
- Giới hạn đã biết: user `dysec` trong VM có sudo không mật khẩu trong khi pip chạy bằng chính user này. Hậu kiểm 5.650 file strace không thấy lời gọi `sudo`/`iptables`/`nft`/`ufw`. Xem [`17-THREAT-MODEL.md`](docs/1-doi-tuong/17-THREAT-MODEL.md) K4 và [`sudo_scan.txt`](src/results/sudo_scan.txt).

## Trích dẫn

```bibtex
@article{Mehedi2026DySec,
  author  = {Sk Tanzir Mehedi and Chadni Islam and Gowri Ramachandran and Raja Jurdak},
  title   = {DySec: A Machine Learning-Based Dynamic Analysis for Detecting Malicious Packages in PyPI Ecosystem},
  journal = {IEEE Transactions on Information Forensics and Security},
  volume  = {21},
  year    = {2026},
  doi     = {10.1109/TIFS.2026.3654388}
}
```
