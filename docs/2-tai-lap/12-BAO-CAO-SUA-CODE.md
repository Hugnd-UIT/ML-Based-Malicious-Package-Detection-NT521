# Báo cáo sửa code theo kế hoạch 11

> Ngày: 2026-11-21. Code nằm trong `src/`. Repo tác giả (DySec) không bị đụng tới.
>
> ⚠️ **Báo cáo này ghi trạng thái ngày 21/11, trước khi chạy VM thật.** "Đã thử trên VM giả lập, chưa chạy trên VM thật" không còn đúng: sau đó nhóm đã thu hai run thật (Run A và Run B, 270 gói mỗi run). Xem [19](../3-thuc-nghiem/19-KET-QUA-DANH-GIA.md).
> Đọc kèm: [11-KE-HOACH-CHAY.md](../3-thuc-nghiem/11-KE-HOACH-CHAY.md) (kế hoạch), [src/trace/README.md](../../src/trace/README.md) (cách chạy).

## 1. Tóm tắt một đoạn

Trước đây phải làm tay từng lệnh trên VM, chạy xong cả mẻ mới chấm được. Giờ host điều khiển cả vòng:
mỗi gói thu xong là tách feature, kéo log về, chấm bằng 3 model và in kết quả ngay. Có dòng lũy kế
recall/FPR, và **tự dừng khi hạ tầng hỏng** (log rỗng). Danh sách 270 gói mới đã chọn xong, không trùng
tên nào của tác giả. Toàn bộ đã thử trên **VM giả lập**, **chưa chạy trên VM thật**.

## 2. Luồng chạy mới (1 gói)

```
HOST (run_remote.sh)                          VM (Ubuntu 24.04, Python 3.12)
──────────────────────                        ─────────────────────────────
kiểm netguard đang bật (gói độc)  ──ssh──►    iptables -S DYSEC_OUT
gửi queue 1 dòng                  ──ssh──►    run_batch.sh → trace_one.sh (120 s, như cũ)
                                              vm_extract.py → in RAW + HEALTH
kéo log thô + dòng manifest       ◄──scp──
score_one.py: tính lại feature từ log thô bằng extractor của host,
  chấm E0-clean GB / E1 GB / E2 GB, in "ĐỘC 0.984 đúng"
in LŨY KẾ: recall (gói độc) hoặc FPR (gói lành)
HEALTH lỗi → DỪNG          recall thấp → KHÔNG dừng
cứ 27 gói độc → quay VM-M về snapshot sạch
```

## 3. Sửa gì, ở đâu

| # | File | Việc | Mới / sửa |
|---|---|---|---|
| 1 | `trace/vm_extract.py` | Tách feature trong VM, in số thô, báo lỗi hạ tầng (thoát mã 3) | mới |
| 2 | `train/score_one.py` | Chấm 1 gói bằng nhiều model, so feature VM với host, ghi `live_scores.csv`. Dừng nếu scikit-learn khác 1.3.2 | mới |
| 3 | `trace/run_remote.sh` | Vòng lặp host (Git Bash): tiến độ, chạy tiếp được, lũy kế, dừng khi lỗi, quay snapshot | mới |
| 4 | `trace/netguard.sh` | Chặn LAN + host, giữ Internet, chỉ cho SSH từ host, chặn hết IPv6 | mới |
| 5 | `trace/download_selection.sh` | Tải gói độc **trong VM-M**, tính sha256, sinh queue | mới |
| 6 | `selection/select_new_packages.py` | Chọn 270 gói mới + kiểm trùng | mới |
| 7 | `extractor/build_dataset.py` | Gộp log thô thành 1 CSV kèm cột manifest | mới |
| 8 | `trace/trace_one.sh` | Kiểm sha256 gói độc trước khi trace (lệch thì `bad_input`); biến `FORCE_SDIST` (mặc định 1 = như cũ); cột `install_mode` trong manifest | sửa |
| 9 | `extractor/parse_install.py` | Nhận ra lỗi thiếu build backend (`hatchling`...) → `build_backend_missing` thay vì `unknown` | sửa |
| 10 | `trace/run_batch.sh`, `setup_vm.sh`, `trace/README.md` | Đổi chú thích sang 24.04/3.12; `run_batch` nhận `PROGRESS_FILE`; `setup_vm` cài thêm iptables, wget | sửa |

Hành vi thu trace **không đổi** khi để mặc định: cùng lệnh pip, cùng cửa sổ 120 s, cùng 4 bộ theo dõi.

## 4. Đã thử những gì, ra sao

| Phép thử | Kết quả |
|---|---|
| Chấm lại toàn bộ tập test của tác giả (2.141 dòng) bằng Python 3.12 + sklearn 1.3.2 | **0.9809**, khớp đúng lúc train |
| `vm_extract.py` + `score_one.py` trên log 14 gói của mẻ test 08 | Điểm E0 khớp file kết quả cũ (aaiohttp 0.984, aiotoolsbox 0.006, amtplotlib 0.988); feature VM = host ở cả 36 cột |
| `colorama` (lỗi hatchling) | Trước: `unknown` → giờ: `build_backend_missing` |
| Đối chiếu extractor với log gốc tác giả sau khi sửa `parse_install` | Install vẫn 100 / 98 / 98% như trước |
| `run_remote.sh` với VM giả lập: 3 gói | Chạy hết, in đủ RAW / SCORE / LŨY KẾ, quay snapshot sau gói 2 |
| Chạy lại cùng queue | Bỏ qua gói đã xong |
| Netguard tắt | Dừng ngay, không trace |
| Gói mất hết strace | `HEALTH LOI syscalls=0`, dừng mã 3, gói không vào tiến độ và không vào CSV cuối |
| `bash -n` mọi script | Không lỗi cú pháp |

**Chưa thử được (cần VM thật):** `trace_one.sh` với kiểm sha256 và `FORCE_SDIST`, `netguard.sh`, `download_selection.sh`,
quay snapshot Hyper-V, SSH thật.

## 5. Danh sách 270 gói đã chọn

| | Gói độc | Gói lành |
|---|---|---|
| Nguồn | `pypi_malregistry`, file thêm vào **từ 01/12/2024** (23 commit, 1.561 file) | Top 5.000 gói tải nhiều nhất PyPI (cập nhật 01/11/2026) |
| Ứng viên sau khi loại tên tác giả | 1.189 tên | — |
| Lọc thêm | Mỗi "cụm tên" (cùng 5 ký tự đầu hoặc giống ≥ 80%) lấy 1 gói. Bỏ 43 gói cùng cụm với gói độc trong tập train, 15 gói trùng cụm | Có sdist và thuần Python (có wheel `py3-none-any`). Bỏ 45 trùng tên, 6 không có sdist, 34 không thuần Python |
| Chọn | 135 chính + 30 dự phòng | 135 chính + 30 dự phòng |
| Trùng với 13.929 tên của tác giả | **0** | **0** |

File: `src/selection/selection.csv` (toàn bộ), `malicious_download_list.csv` (đưa vào VM-M),
`work_queue_benign.csv`, `selection_report.txt`. Chạy lại cùng `--seed 42` ra đúng danh sách cũ (có cache).

Ví dụ gói độc: `mcp-runcmd-server`, `telethon-pro-safe`, `web3-checksums`, `Pymem-win`, `anthropic-sdk`…
Đa dạng hơn hẳn mẻ test cũ (8/10 là biến thể `aiohttp`).

## 6. Bốn điều nhóm cần biết

1. **Model tự tin cả khi dữ liệu hỏng.** Trong phép thử mất strace, model vẫn chấm "ĐỘC 0.988". Vì vậy
   phải nhìn dòng `RAW/HEALTH` chứ không nhìn điểm. Nên đưa ví dụ này vào báo cáo.
2. **File 10 §3.2 sai một chỗ.** Không cần Python 3.8 để chấm: chỉ cần đúng scikit-learn 1.3.2.
   Máy này chưa có Python 3.8, nên phải tạo venv theo `trace/README.md` mục 2.
3. **Gói lành có thể fail nhiều.** `--no-binary :all:` ép cả dependency build từ nguồn. Gói lành thuần
   Python nhưng kéo theo numpy/pyarrow… sẽ fail hoặc quá 110 s. Pilot phải đo tỉ lệ này. Nếu quá cao, đem
   ra bàn D2 (chạy `FORCE_SDIST=0`).
4. **Ngày "thêm vào registry"** là ngày commit vào `pypi_malregistry`, không phải ngày gói lên PyPI.
   Kiểm sha256 chỉ đảm bảo file lúc trace đúng là file đã tải, vì registry không công bố hash.

## 7. Việc tiếp theo (theo 11 §3-4)

1. Tạo venv chấm điểm trên host, chạy self-test phải ra 0.9809.
2. Dựng VM-M, VM-B (24.04), bật netguard, tải gói độc trong VM-M, tạo snapshot `clean`.
3. Pilot 5 + 5 gói, kiểm 6 tiêu chí ở 11 §4.
4. Chạy Run A, khoảng 5 giờ nếu chạy 2 VM song song.

## 8. Bổ sung sau khi đối chiếu YC_R49 (2026-11-21)

Đối chiếu [../YC_R49.txt](../yeu-cau/YC_R49.txt) thấy kế hoạch còn thiếu các phần phân tích. Đã thêm code, chi tiết và lệnh chạy ở [11-KE-HOACH-CHAY.md](../3-thuc-nghiem/11-KE-HOACH-CHAY.md) §10. Về mạng: theo Hoàng, thầy xác nhận cô lập chỉ cần không ảnh hưởng máy khác, nên giữ `netguard` như cũ.

| File mới / sửa | Đáp ứng |
|---|---|
| `extractor/static_scan.py` (mới) | quét tĩnh archive, không chạy: cờ install hook, mã chạy lúc import, regex nghi ngờ; dùng cho static baseline và phân tầng |
| `analysis/tags.py`, `analysis/analyze_run.py` (mới) | CI (Wilson, bootstrap), phân tầng, phân loại FN/FP, latency/chi phí |
| `analysis/baselines_cv.py` (mới) | static vs dynamic vs kết hợp, 10 seed × CV 5 fold |
| `analysis/window_experiment.py` (mới) | cắt strace ở các mốc thời gian (chỉ strace, 16/36 cột) |
| `train/seed_check.py` (mới) | train lại E0-clean GB với nhiều seed |
| `selection/make_data_card.py` (mới) | data card: nguồn, nhãn, license, giới hạn, an toàn |
| `train/score_one.py`, `trace/vm_extract.py`, `extractor/build_dataset.py` (sửa) | ghi `t_extract_ms`, `t_predict_ms`, `duration_s` |
| `trace/download_selection.sh` (sửa) | quét tĩnh các archive vừa tải, trong VM-M |

**Đã thử:** toàn bộ chạy được trên 13 gói log test cũ (10 độc + 3 lành) kèm archive giả để thử quét tĩnh. Cửa sổ T=120 cho đúng feature gốc ở 13/13 gói; `seed_check` seed 0 ra accuracy 0,9902 (recall 0,9953, FPR 0,0149), ~142 s/seed. Các con số của 13 gói chỉ chứng minh script chạy, không có ý nghĩa thống kê.

**Phát hiện khi viết:** cả hai repo nguồn (`pypi_malregistry`, `top-pypi-packages`) **không khai báo license** trên GitHub (kiểm ngày 2026-11-21). Data card ghi đúng điều đó và chỉ công bố tên, sha256, log text, không phát hành lại archive độc.

