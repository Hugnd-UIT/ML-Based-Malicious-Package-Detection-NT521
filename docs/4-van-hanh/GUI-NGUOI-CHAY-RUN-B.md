# Gửi người chạy Run B: cập nhật script trước khi pilot

Pilot Run A (24.04) lộ ra 2 lỗi. Đã sửa, **Run B phải dùng đúng bản này**, nếu không A↔B không ghép cặp được.

## 1. Đổi gì
1. **`trace_one.sh`: chờ bcc gắn xong.** Trên VM 2 vCPU, 3 công cụ bcc mất ~20 s mới gắn xong (đo thật: 19,5 / 20,7 / 20,7 s). `sleep 2` cũ làm pip cài xong trước khi công cụ nghe được. Giờ script chờ cả 3 in header (tối đa 90 s), rồi mới bật strace và pip. Cửa sổ 120 s tính từ lúc sẵn sàng. Mỗi gói in `[bcc san sang sau Ns]`.
2. **Cách cài.** Pilot: 5/5 gói lành fail vì ép `--no-binary :all:` + thiếu build backend. Đối chiếu 100 log thô của tác giả: họ không ép sdist. Chi tiết và số liệu: `15-CACH-CAI-DAT.md`.
   - Gói độc: `FORCE_SDIST=0` (mặc định mới), dependency lấy wheel.
   - Gói lành chia 2 queue: 85 wheel (`FORCE_SDIST=0`) / 50 sdist (`FORCE_SDIST=main`, chỉ gói chính build từ sdist). Tỉ lệ 37% sdist lấy theo log tác giả.
   - Lần ① fail vì build (thiếu `hatchling`...) thì `run_remote.sh` tự chạy lần ② có build isolation, giống lần ② ③ trong script tác giả.

## 2. Việc của bạn
1. Lấy 3 file mới: `trace/trace_one.sh`, `trace/run_remote.sh`, `selection/split_benign.py`, và `15-CACH-CAI-DAT.md`.
2. So hash, phải trùng với bên A:
   ```
   sha256sum trace/trace_one.sh trace/run_remote.sh
   ```
   (hash ghi trong `sha256-scripts.txt` mới bên A gửi kèm)
3. Sinh 4 file queue lành: `python -m selection.split_benign` (seed 42). Kết quả phải ra **85/50** và **19/11**, và nội dung phải trùng file bên A gửi. So bằng `md5sum selection/work_queue_benign_*_*.csv`.
4. Copy `trace_one.sh` mới vào **cả 2 VM 20.04** (`~/analysis/trace_one.sh`), `chmod +x`, kiểm hash trong VM.
5. **Chụp lại snapshot `clean`** cho cả 2 VM. Snapshot cũ chứa script cũ: quay về đó là chạy bằng script cũ. Xoá snapshot `clean` cũ trước, vì 2 snapshot trùng tên thì `vmrun` có thể báo lỗi.
6. bcc 0.12 trên 20.04: kiểm header có đúng các chữ script đang chờ. Chạy tay `sudo timeout 30 filetop-bpfcc 5`, `opensnoop-bpfcc -d 10`, `tcpstates-bpfcc`, rồi xem dòng đầu có chữ `Tracing`, `PID`, `SKADDR` không. Thiếu chữ nào thì mỗi gói sẽ chờ đủ 90 s rồi cảnh báo. Báo lại bên A trước khi chạy.
7. Lệnh chạy: `15-CACH-CAI-DAT.md` §4, thêm `PY_VM=/usr/bin/python3.8`, `VM_NAME`, `HOST_OUT=../runs/runB_*`.
