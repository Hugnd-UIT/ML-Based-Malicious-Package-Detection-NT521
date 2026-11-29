# Việc cần bật VM Run A (Ubuntu 24.04): giao cho Ngô Xuân Minh Hoàng

> Chỉ những ảnh/thông tin **phải mở VM hoặc máy chạy Run A** mới cần làm. Mọi biểu đồ, sơ đồ khác đã vẽ sẵn từ số liệu.
> Việc này **nằm ngoài khối slide S16–S25** của Hoàng: làm trước khi Hưng chốt S11, S12 (hoặc song song, đưa ảnh cho Hưng trước khi ráp).
> Hoàng chụp xong thì bỏ ảnh vào folder này (`anh-chup-RunA/`) **và gửi cho Hưng** (Hưng dùng ở S11, S12 và báo cáo mục B).

## Quy tắc an toàn (bắt buộc)

- Chỉ dùng VM **lành (VM-B)** để chụp; **không chụp VM-M khi đang có gói độc**, không chụp nội dung log/mã của gói độc.
- Chỉ chụp kết quả lệnh nêu dưới đây; **che địa chỉ IP** của host và VM (làm mờ) trước khi đưa lên slide.
- Bật VM bằng cách thủ công (VMware Workstation), xong thì **quay về snapshot `clean`** và tắt.

## Danh sách ảnh cần chụp

| # | Tên file lưu | Chụp gì | Lệnh / thao tác trong VM | Dùng ở |
|---|---|---|---|---|
| 1 | `anh-01_phien-ban.png` | Phiên bản hệ điều hành và công cụ Run A (phải khớp bảng: Ubuntu 24.04.4, kernel 6.8.0-151, Python 3.12.3, pip 24.0, strace 6.8, bcc 0.29.1) | `lsb_release -d; uname -r; python3 --version; pip --version; strace -V \| head -1; dpkg -l \| grep bpfcc-tools` | S11 |
| 2 | `anh-02_netguard.png` | Chặn mạng nội bộ đang bật mà vẫn vào được PyPI | `sudo bash /root/netguard.sh status` (phải ra `NETGUARD ON`); `curl -sI https://pypi.org \| head -1` | S11, S12 |
| 3 | `anh-03_snapshot-clean.png` | Hộp thoại Snapshot Manager của VMware, thấy snapshot `clean` | VMware: VM → Snapshot → Snapshot Manager | S11, S12 |
| 4 | `anh-04_ba-tracer.png` | Ba công cụ giám sát có sẵn, ptrace mở | `which tcpstates-bpfcc filetop-bpfcc opensnoop-bpfcc; cat /proc/sys/kernel/yama/ptrace_scope` (ptrace_scope = 0) | S12 |
| 5 | `anh-05_thu-trace-goi-lanh.png` | (tùy chọn) Một vòng thu trace **gói lành** đang chạy trên host | trên host: `export CLASS=benign ...; bash trace/run_remote.sh <queue 1 dòng>` rồi chụp terminal | S12 |
| 6 | `thong-tin-may-RunA.txt` | Cấu hình **máy chạy Run A** (CPU, RAM, hệ điều hành host, phiên bản VMware) để điền `[[cấu hình máy Run A]]` trong báo cáo mục G | Windows: Settings → System → About, và VMware → Help → About. Nếu Run A chạy trên máy của bạn khác thì **xin bạn đó** | báo cáo mục G |

Đối chiếu số trong ảnh 1 với `1_Hung/du-lieu/bang-phien-ban.csv`; nếu khác thì **báo lại**, đừng sửa số trên slide.

## Khi xong

1. Ảnh bỏ trong folder này, đúng tên file như bảng.
2. Chép ảnh 1–5 sang `../../1_Hung/hinh/` (S11, S12 của Hưng).
3. Chép nội dung `thong-tin-may-RunA.txt` cho người đang hoàn thiện báo cáo.
