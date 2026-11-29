# Cách cài gói khi thu trace (cập nhật 2026-11-21, sau pilot)

> Thay cho mọi chỗ nói về `FORCE_SDIST` trong 04 §12, 10, 11 D2 và `trace/README.md` §2. Áp dụng cho **cả Run A và Run B**.
> Script: `trace/trace_one.sh`, `trace/run_remote.sh` bản v2, `selection/split_benign.py`.

## 1. Vì sao phải đổi

Pilot 5 + 5 (Run A, 24.04) với cách cũ (`--no-binary :all:` + `--no-build-isolation`):

| | Kết quả |
|---|---|
| Gói lành | **5/5 cài thất bại**: thiếu `hatchling` / `poetry` / `poetry_dynamic_versioning`, `setuptools` 75.1.0 không hiểu `license = "Apache-2.0"`, metadata ra version `0.0.0` |
| Gói độc | 2/5 thành công, 2/5 thiếu `hatchling`, 1/5 `setup.py` import `requests` |

Gói fail ở bước build thì **code của gói chưa chạy**, nên trace không phải hành vi cài đặt. Ví dụ `get_incorrect_name_bob`: chết ở bước tìm `hatchling` mà E0 vẫn chấm ĐỘC 0.971. Còn `mcp_runcmd_server` cũng chết ở đó và bị bỏ sót (FN).

## 2. Tác giả thu như thế nào: đối chiếu log thô

Nguồn: 100 log cài đặt gói lành + 100 gói độc trong `QUT-DV25_Raw_Data_Samples`. Cả 200 gói đều nằm trong CSV 14.271 gói. Đây là mẫu công khai, **không phải** toàn bộ 14k gói.

| | Gói lành | Gói độc |
|---|---|---|
| Lệnh | cài theo tên | từ file `.tar.gz` local |
| Gói chính cài từ | wheel 58, sdist 34, không xác định 8 | sdist (100/100 là `setup.py` cũ) |
| Thành công | 82/100 | 100/100 |
| Dependency | để pip tự chọn (wheel nếu có) | để pip tự chọn (2/100 có tải wheel) |
| Có `Installing build dependencies` | 2/100 | 0/100 |
| Chạm `hatchling`/`poetry`/`flit_core`/`setuptools_scm` (opensnoop) | 0/100 | 0/100 |

Rút ra:

1. Tác giả **không** ép sdist. Gói chính dùng wheel khi có, dependency luôn để pip chọn. Cách cũ của nhóm ép `--no-binary :all:` cả dependency, không khớp tác giả.
2. Tác giả không gặp lỗi thiếu backend vì **gói của họ không dùng** các backend đó, không phải vì môi trường có sẵn. Gói mới của mình là gói thời 2025-2026: 76/165 gói độc mới có `pyproject.toml` (45 gói không có `setup.py`). Đây là khác biệt dân số gói, phải ghi vào báo cáo.
3. Script tác giả (02 dòng 142): lần ① có `--no-build-isolation`, lần ② ③ **bỏ cờ**. Log thô khớp với điều này: 2 đến 4/100 log lành có dấu vết build isolation.

## 3. Cách cài mới

| | Gói độc | Gói lành, nhóm wheel (85) | Gói lành, nhóm sdist (50) |
|---|---|---|---|
| Queue | `work_queue_malicious.csv` | `selection/work_queue_benign_wheel.csv` | `selection/work_queue_benign_sdist.csv` |
| `FORCE_SDIST` | `0` (mặc định cho gói độc) | `0` | `main` |
| Lệnh pip lần ① | `pip install <archive> --no-build-isolation --no-cache-dir` | `pip install <tên> --no-build-isolation --no-cache-dir` | `pip install <tên> --no-binary <tên> --no-build-isolation --no-cache-dir` |
| `install_mode` | `local_archive` | `by_name` | `sdist_main` |

- **Tỉ lệ 85/50** = tỉ lệ sdist của tác giả 34/92 = 37%. Reserve 30 gói chia 19/11 theo cùng tỉ lệ. Gán **ngẫu nhiên cố định seed 42** (`python -m selection.split_benign`), không chọn theo backend hay kết quả.
- `FORCE_SDIST=main` chỉ ép **gói chính** build từ sdist, dependency vẫn lấy wheel, giống 34 gói sdist của tác giả.
- **Lần ②** (tự động trong `run_remote.sh`, `RETRY_ISOLATION=1` mặc định): nếu lần ① có `status=failed` và `install_status` là `build_backend_missing` hoặc `build_failed`, chạy lại gói đó **có build isolation** (bỏ `--no-build-isolation`, pip tự tải backend). `install_mode` thêm hậu tố `_iso`. Log lần ① giữ ở `out_lan1/`, manifest giữ cả 2 dòng, dataset lấy lần ②.
- Lỗi khác (không có tên trên PyPI, `requests` không khai trong build requirements, timeout...) **không** retry. Đó là kết cục thật.

## 4. Lệnh chạy (host, Git Bash, thư mục `src`)

```bash
export PY_SCORE=../venv-score/Scripts/python
python -m selection.split_benign                     # 1 lan; ra 4 file queue (seed 42)

# VM-M (goi doc) - FORCE_SDIST mac dinh 0
export VM_SSH=dysec@<IP_VM_M> CLASS=malicious SNAPSHOT_CMD='...vmrun revertToSnapshot ... clean && ... start ... nogui'
bash trace/run_remote.sh work_queue_malicious.csv

# VM-B (goi lanh) - chay 2 queue noi tiep, CUNG HOST_OUT (mac dinh ../runs/runA_benign)
export VM_SSH=dysec@<IP_VM_B> CLASS=benign
FORCE_SDIST=0    bash trace/run_remote.sh selection/work_queue_benign_wheel.csv
FORCE_SDIST=main bash trace/run_remote.sh selection/work_queue_benign_sdist.csv
```

Gói lành không đặt `FORCE_SDIST` thì `run_remote.sh` dừng ngay và báo lỗi, để không chạy nhầm nhóm.

Run B: y hệt, thêm `PY_VM=/usr/bin/python3.8 VM_NAME=VM-M20|VM-B20 HOST_OUT=../runs/runB_*` như `trace/README.md` §4.4.

## 5. Phân tích sau khi chạy

- Phân tầng theo `m_install_mode` (cột manifest trong `build_dataset`): `local_archive` / `local_archive_iso` / `by_name` / `by_name_iso` / `sdist_main` / `sdist_main_iso`.
- Báo tỉ lệ fail **lần ①** (mỗi gói có 2 dòng manifest, dòng đầu là lần ①) và tỉ lệ fail sau lần ②.
- Nhóm `sdist_main` là gói lành **có chạy code lúc cài**. Mô hình chấm nhầm nhóm này nhiều hơn nhóm wheel thì đó là bằng chứng mô hình nhìn "cách cài" chứ không nhìn hành vi (E3 = 100% trên dữ liệu tác giả).

## 6. Hạn chế phải nói trong báo cáo

- Tỉ lệ 63/37 lấy từ 100 log thô công khai, không phải từ 14k gói.
- Lần ② có thêm bước tải build backend (TCP, file trong `/tmp/pip-build-env-*`). Tác giả cũng có ở 2 đến 4% log, nhưng ở mình sẽ nhiều hơn, nên phân phối feature lệch so với tập train.
- Gói lành của mình là top tải PyPI, gói lành của tác giả có nhiều gói nhỏ ít người biết. Hai dân số gói khác nhau.
- Nhóm wheel 85, nhóm sdist 50: khoảng tin cậy rộng, đọc kèm N.
