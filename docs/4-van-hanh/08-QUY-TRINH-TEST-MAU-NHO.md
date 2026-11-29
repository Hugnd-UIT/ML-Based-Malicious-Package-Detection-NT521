# Quy trình test mẻ nhỏ (14 gói) trên VM — Bàn giao

> **Tài liệu này là gì:** hướng dẫn đầy đủ, từng bước, để lặp lại bài test đã làm:
> thu trace thật trên 1 VM Linux cho một mẻ nhỏ gói PyPI (3 gói lành + 10 gói độc thật),
> trích 36 feature, chấm điểm bằng model đã huấn luyện sẵn.
> **Đọc kèm:** [05-THIET-KE-THU-TRACE.md](../2-tai-lap/05-THIET-KE-THU-TRACE.md) (đặc tả gốc) ·
> [06-THIET-KE-EXTRACTOR.md](../2-tai-lap/06-THIET-KE-EXTRACTOR.md) ·
> file 09 (danh sách việc còn lại lúc đó, đã gỡ khỏi repo)
> **Ngày thực hiện:** 2026-11-20

> ⚠️ **Tài liệu lịch sử của mẻ test 14 gói (20/11).** Đã chạy xong, không phải quy trình hiện hành (xem [14](14-HUONG-DAN-DUNG-VM.md) và [src/trace/README.md](../../src/trace/README.md)). Thư mục `src/trace_test/` và các mô hình E1/E2 mà file này nhắc **không có trong repo** (E1/E2 huấn luyện lại bằng `python -m train.fit_pipeline --variants E1,E2 --models GB`).

---

## 0. Kết quả đã đạt được (để biết đích đến trước khi đọc quy trình)

- Thu trace thật thành công trên **VMware Workstation, 1 VM Ubuntu 24.04**.
- 3 gói lành (`cowsay`, `six`, `colorama`) + 10 gói độc thật (tải từ kho nghiên cứu công khai
  `lxyeternal/pypi_malregistry`) → đủ cả 5 loại log (strace, opensnoop, filetop, tcpstates, install log).
- Trích 36 feature bằng `extractor/`, chấm điểm bằng 2 model đã train (`E0-clean`, `E1`) — cả 2 đoán đúng
  13/14 gói (gói sai là `aiotoolsbox`, lý do đã phân tích ở §9).
- 5 lỗi hạ tầng thật được tìm ra và sửa trong lúc test (xem bảng §8).

---

## 1. Yêu cầu tiên quyết

| Mục | Giá trị |
|---|---|
| Máy ảo | VMware Workstation, Ubuntu 24.04 (hoặc 20.04 nếu test gói độc đúng môi trường — xem file 09 mục 2) |
| Mạng VM | NAT/Bridged bình thường (đủ để SSH + tải mẫu độc) — **không có lớp cách ly egress** (xem file 09 mục 7 về rủi ro) |
| Tài khoản VM | 1 tài khoản quản trị có `sudo` (vd `hoang`) — dùng để setup và vận hành |
| Máy host | Windows, có Claude Code / terminal chạy được `ssh`, `scp` |
| Code nguồn | Toàn bộ `src/trace/*.sh` đã có sẵn trong repo |

---

## 2. Kết nối SSH từ host vào VM (một lần)

Trên **host**:
```bash
ssh-keygen -t ed25519 -f ~/.ssh/dysec_vm_test -N "" -C "trace-transfer"
cat ~/.ssh/dysec_vm_test.pub
```

Lấy IP của VM (trong VM): `ip addr` → cột `inet` của interface chính (vd `ens33`).

Trong **VM**, cài SSH server và nạp khoá công khai vừa tạo:
```bash
sudo apt update && sudo apt install -y openssh-server
mkdir -p ~/.ssh && chmod 700 ~/.ssh
echo '<noi-dung-file-.pub-vua-in>' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

Từ host, kiểm tra kết nối không cần mật khẩu:
```bash
ssh -i ~/.ssh/dysec_vm_test -o StrictHostKeyChecking=accept-new <user>@<ip-vm> "echo ok"
```

> ⚠️ Khoá SSH này chỉ xác thực cho user quản trị VM (vd `hoang`) — **không** dùng để SSH trực tiếp vào `dysec`
> (xem §4, `dysec` không có mật khẩu và không cần SSH riêng).

---

## 3. Copy code thu trace vào VM

Từ host:
```bash
cd src/trace
scp -i ~/.ssh/dysec_vm_test setup_vm.sh trace_one.sh monitor.sh run_batch.sh \
    work_queue_sample.csv download_10_malicious.sh \
    <user>@<ip-vm>:~/
```

---

## 4. Setup VM (một lần)

Trong VM (user quản trị, vd `hoang`):
```bash
sudo bash ~/setup_vm.sh
```
Script này cài `bpfcc-tools`, `strace`, `python3-venv`, tạo tài khoản **`dysec`** (không mật khẩu, dùng
`sudo su - dysec` để vào) và thư mục `/home/dysec/analysis/{archives,wheelhouse,env,out}`.

**Ba bước cấu hình bắt buộc thêm** (không có trong `setup_vm.sh`, phải làm tay — xem lý do ở §8):

```bash
# 1. Cho phep strace gan vao tien trinh khong phai con truc tiep
sudo sysctl -w kernel.yama.ptrace_scope=0

# 2. Cho dysec chay sudo khong can mat khau (VM nay chi dung de thu trace,
#    chap nhan quyen rong de don gian hoa)
echo 'dysec ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/dysec-bcc
sudo visudo -c   # phai thay "parsed OK"

# 3. Copy 4 script vao dung cho cua dysec
sudo cp ~/trace_one.sh ~/monitor.sh ~/run_batch.sh ~/work_queue_sample.csv /home/dysec/analysis/
sudo chmod +x /home/dysec/analysis/{trace_one,monitor,run_batch}.sh
```

---

## 5. Chạy mẻ test gói LÀNH (3 gói mẫu)

**Quy tắc vàng — đọc kỹ trước khi gõ lệnh (xem lý do ở §8, mục "lỗi hay gặp nhất"):**
> `sudo cp/chmod` (sửa file) chạy ở shell **`hoang`**. Chỉ `bash run_batch.sh` chạy ở shell **`dysec`**.
> Hai việc này **không được gộp chung** trong cùng một lần dán lệnh — `exit` ra khỏi `dysec` có thể
> không có tác dụng ngay (bash báo "There are stopped jobs"), phải gõ `exit` **thêm một lần nữa** và
> luôn kiểm tra bằng `whoami` trước khi chạy lệnh `sudo` tiếp theo.

```bash
sudo su - dysec
```
Đợi prompt đổi thành `dysec@...` rồi mới chạy tiếp:
```bash
rm -rf /home/dysec/analysis/out/* /home/dysec/analysis/progress_benign.txt
cd /home/dysec/analysis
export CLASS=benign PY=/usr/bin/python3.12 VM_NAME=VM-test01
bash run_batch.sh work_queue_sample.csv
```
Mất ~6 phút (3 gói × 120 giây). Xong, thoát về `hoang`:
```bash
exit
exit   # lan 2 neu can, kiem tra bang `whoami` phai ra "hoang"
```

---

## 6. Lấy mẫu gói ĐỘC thật

Nguồn: **`lxyeternal/pypi_malregistry`** — kho nghiên cứu công khai (paper ASE 2023 "An Empirical Study
of Malicious Code In PyPI Ecosystem"), tổ chức theo `<tên>/<phiên bản>/<tên>-<phiên bản>.tar.gz`.

Script `download_10_malicious.sh` đã có sẵn 10 tên gói mẫu (lấy trùng tên với gói độc trong
`QUT-DV25_Datasets` của tác giả — các biến thể gõ nhầm của `aiohttp`). Chạy **trong VM**, ở `hoang`:
```bash
bash ~/download_10_malicious.sh
```
Script tự tải, tính sha256, và sinh sẵn `~/work_queue_malicious10.csv`. Sau đó chuyển vào `dysec`:
```bash
sudo cp ~/mal_samples/*.tar.gz /home/dysec/analysis/archives/
sed 's#/home/hoang/mal_samples/#/home/dysec/analysis/archives/#' \
    ~/work_queue_malicious10.csv > ~/work_queue_malicious10_fixed.csv
sudo cp ~/work_queue_malicious10_fixed.csv /home/dysec/analysis/work_queue_malicious10.csv
```

> 📌 Muốn đổi sang gói độc khác: sửa mảng `PACKAGES` trong `download_10_malicious.sh`
> (định dạng `"ten:phien_ban"`), tên gói lấy từ thư mục `QUT-DV25_Datasets/QUT-DV_Raw_Datasets/
> QUT-DV25_Malicious_Raw_Data_Samples/QUT-DV25_Pattern_Traces/` (mỗi thư mục con là 1 tên gói độc
> đã xác nhận tồn tại trong `pypi_malregistry`).

---

## 7. Chạy mẻ test gói ĐỘC (10 gói)

```bash
sudo su - dysec
```
Đợi đổi prompt, rồi:
```bash
rm -rf /home/dysec/analysis/out/* /home/dysec/analysis/progress_malicious.txt
cd /home/dysec/analysis
export CLASS=malicious PY=/usr/bin/python3.12 VM_NAME=VM-test01
bash run_batch.sh work_queue_malicious10.csv
```
Mất ~20 phút (10 gói × 120 giây). Xong, thoát về `hoang` (kiểm tra `whoami`).

> ⚠️ **Sai môi trường đã biết, chấp nhận cho mục đích test:** VM dùng Python 3.12/Ubuntu 24.04 cho CẢ
> HAI lớp. Theo thiết kế gốc, gói độc phải chạy Python 3.8/Ubuntu 20.04 riêng — xem file 09 mục 2.

---

## 8. Lấy kết quả ra khỏi VM, đưa vào extractor

Trên VM (`hoang`, đã xác nhận `whoami`):
```bash
sudo cp -r /home/dysec/analysis/out ~/trace_test_out_ALL
sudo cp /home/dysec/analysis/manifest.csv ~/trace_test_manifest_ALL.csv
sudo chown -R hoang:hoang ~/trace_test_out_ALL ~/trace_test_manifest_ALL.csv
```

Trên **host**:
```bash
scp -i ~/.ssh/dysec_vm_test -r <user>@<ip-vm>:~/trace_test_out_ALL  src/trace_test/out_all
scp -i ~/.ssh/dysec_vm_test    <user>@<ip-vm>:~/trace_test_manifest_ALL.csv src/trace_test/manifest_all.csv
```

Trích 36 feature (chạy từ thư mục `src`):
```python
from pathlib import Path
from extractor.extract_one import extract_one
import pandas as pd

root = Path("trace_test/out_all")
rows = [extract_one(p, p.name) for p in sorted(root.iterdir()) if p.is_dir()]
pd.DataFrame(rows).to_csv("results/batch_test.csv", index=False)
```

Chấm điểm bằng model đã train sẵn (so sánh 2 cấu hình):
```bash
python -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --input results/batch_test.csv --output results/scored_E0.csv
python -m train.score --artifact artifacts/pipeline_E1_GB.pkl       --input results/batch_test.csv --output results/scored_E1.csv
```

---

## 9. 5 lỗi hạ tầng thật đã gặp và cách sửa (đã vá sẵn trong `trace_one.sh`)

| # | Triệu chứng | Nguyên nhân | Đã sửa trong code |
|---|---|---|---|
| 1 | `strace: attach: ptrace(PTRACE_SEIZE,...): Operation not permitted` | Kernel Yama mặc định chặn `strace` gắn vào tiến trình không phải con trực tiếp | `sudo sysctl kernel.yama.ptrace_scope=0` (§4, làm tay, không ở trong script) |
| 2 | `filetop/opensnoop/tcpstates: could not open bpf map ... Operation not permitted` | 3 công cụ eBPF cần quyền root (CAP_BPF) | `trace_one.sh` gọi qua `sudo` |
| 3 | File `*_tcptraces.txt` luôn 0 byte dù không báo lỗi | Output của Python không flush trước khi `timeout` gửi SIGTERM giết tiến trình; `stdbuf` (thử trước) không có tác dụng vì chỉ can thiệp buffer C, không phải buffer nội bộ Python | `sudo env PYTHONUNBUFFERED=1 <lenh>` |
| 4 | Gói lành cài bằng `.whl` thay vì sdist (đáng lẽ phải đối xứng với gói độc) | Thiếu cờ ép sdist, pip tự chọn wheel có sẵn | Thêm `--no-binary :all:` vào lệnh `pip install` |
| 5 | Manifest ghi nhầm `status=bad_input` cho lỗi build bình thường của pip | Mã thoát tự đặt (`rc=2`) trùng với mã thoát thật của pip cho lỗi khác | Đổi mã tự đặt thành `rc=97` (không trùng mã chuẩn của pip) |

**Lỗi thao tác hay gặp nhất (không phải lỗi code):** gõ `exit` để thoát khỏi shell `dysec` nhưng bash
báo "There are stopped jobs" và **không thực sự thoát** — nếu không để ý, lệnh `sudo` tiếp theo sẽ chạy
NHẦM dưới quyền `dysec` (không có mật khẩu) → treo/lỗi vô nghĩa. **Luôn `whoami` để xác nhận** trước khi
chạy lệnh `sudo cp/chmod` cập nhật file.

---

## 10. Kết quả chấm điểm (tham khảo, xem chi tiết trong `results/`)

| Gói | Nhãn thật | E0-clean | E1 |
|---|---|---|---|
| cowsay, six, colorama | lành | lành (~1-2% độc) | lành (~16-19% độc) |
| aaiohttp, aihottp, aiohhttp, aiohtpt, aiohtt, aiohttpp, aioohttp, aiothtp, amtplotlib (9 gói) | độc | độc (98-99%) | độc (79-94%) |
| **aiotoolsbox** | độc | ⚠️ lành (SAI, 0.6%) | ⚠️ lành (SAI, 5.4%) |

**Phát hiện quan trọng về `aiotoolsbox`:** package này khai `aiohttp` THẬT làm dependency (kỹ thuật nguỵ
trang). `--no-binary :all:` ép pip build `aiohttp` thật từ sdist, việc này fail vì lý do đóng gói không
liên quan tới mã độc (`setuptools` 75.1.0 từ chối metadata license cũ của `aiohttp`). Log trace vẫn ĐẦY
ĐỦ (10,653 syscall, gấp 10 lần các gói cùng họ) nhưng phần lớn là dấu vết tải/build gói thật — khiến
feature mạng/cài đặt trông giống một lần cài lành mạnh, che lấp hành vi độc. Đây là minh chứng rõ nhất
cho luận điểm chính của đồ án (confound môi trường/cách cài lấn át tín hiệu hành vi).

---

> 📌 Việc còn thiếu, chưa làm trong mẻ test này: lúc đó ghi ở file 09 (đã gỡ khỏi repo); phần lớn đã làm xong ở hai run thật.
