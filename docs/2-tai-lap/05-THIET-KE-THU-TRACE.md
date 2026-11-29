# Thiết kế hệ thống thu trace — DySec Tái lập

> **Tài liệu này là gì:** đặc tả kỹ thuật đầy đủ cho hệ thống thu trace động 270 gói PyPI, tái tạo quy trình của QUT-DV25.
> **Đọc kèm:** [01](01-PHAN-TICH-BAI-BAO-DySec.md) · [02](02-PHAN-TICH-REPO-DySec.md) · [03](03-PHAN-TICH-QUT-DV25.md) · [04](../1-doi-tuong/04-BANG-36-FEATURE.md)
> **Ngày lập:** 2026-11-20

> ⚠️ **Trạng thái tài liệu: bản thiết kế viết TRƯỚC khi chạy.** Nhiều điểm đã đổi khi thực hiện. Hệ thống thực tế đã chạy:
>
> | Mục | Thiết kế trong file này | Thực tế đã chạy |
> |---|---|---|
> | Ảo hóa | Hyper-V, 6 VM + 1 VM gateway (§4) | **VMware Workstation, 4 VM** (VM-M và VM-B cho mỗi hệ điều hành), không có VM gateway |
> | Môi trường | Gói độc chạy 20.04/Py3.8, gói lành chạy 24.04/Py3.12 (§3) | **Mỗi run chạy cả độc lẫn lành trên cùng một hệ điều hành**: Run A = Ubuntu 24.04/Py3.12, Run B = Ubuntu 20.04/Py3.8 (QĐ-1, file 10) |
> | Mạng (§4, §12) | VM-GW chặn mọi egress của gói độc, kể cả PyPI | `netguard` (iptables) chặn mạng nội bộ và host, **vẫn mở Internet** cho cả độc lẫn lành. Gói độc có dependency vẫn tải được từ PyPI. Ghi là giới hạn ở file 17 |
> | Sandbox/mạng giả lập | có | **bỏ có chủ đích**, chỉ mô tả cấu hình và threat model (file 17) |
> | Chuyển file ra khỏi VM | VHDX gắn/tháo thủ công (§12) | `ssh`/`scp` chỉ log văn bản; archive gói độc không rời VM |
> | Quay snapshot | sau mọi gói lỗi (§12) | định kỳ mỗi 27 gói độc |
> | E3/E4 (§1) | "dự kiến" | đã chạy, số ở `src/results/results.csv` |
>
> Quy trình thực tế: [14-HUONG-DAN-DUNG-VM.md](../4-van-hanh/14-HUONG-DAN-DUNG-VM.md), [src/trace/README.md](../../src/trace/README.md). Kết quả: [19](../3-thuc-nghiem/19-KET-QUA-DANH-GIA.md).

---

## MỤC LỤC

- [1. Mục tiêu & phạm vi hợp lệ](#1-mục-tiêu--phạm-vi-hợp-lệ)
- [2. Cấu hình đã chốt](#2-cấu-hình-đã-chốt)
- [3. Phát hiện quyết định: hai bản OS](#3-phát-hiện-quyết-định-hai-bản-os)
- [4. Hạ tầng](#4-hạ-tầng)
- [5. Chuẩn bị hai image VM](#5-chuẩn-bị-hai-image-vm)
- [6. Chuẩn bị gói](#6-chuẩn-bị-gói)
- [7. Vòng thu trace một gói](#7-vòng-thu-trace-một-gói)
- [8. Chính sách thử lại](#8-chính-sách-thử-lại)
- [9. Điều phối](#9-điều-phối)
- [10. Lọc nhiễu](#10-lọc-nhiễu)
- [11. Manifest](#11-manifest)
- [12. An toàn](#12-an-toàn)
- [13. Ngân sách](#13-ngân-sách)
- [14. Kiểm chứng](#14-kiểm-chứng)
- [15. Mở rộng tuỳ chọn: thí nghiệm A/B](#15-mở-rộng-tuỳ-chọn-thí-nghiệm-ab)

---

## 1. Mục tiêu & phạm vi hợp lệ

### Mục tiêu — tái lập RQ3

Thu trace động cho **270 gói MỚI** (không nằm trong 14,271 gói của tác giả), trích 36 feature bằng extractor tự viết, rồi chấm bằng mô hình đã huấn luyện trên CSV của tác giả.

```
Train :  CSV tác giả  (14,271 × 36)        ← dùng sẵn, không thu lại
Test  :  270 gói MỚI  → tự thu trace → extractor tự viết → model
```

Đây là tái lập **RQ3** của bài báo (bài dùng 1,000 gói mới; ta dùng 270).

### ⚠️ Giới hạn phải ghi rõ trong báo cáo

Tập huấn luyện của tác giả có **môi trường tương quan với nhãn**: gói độc thu trên Python 3.8 / Ubuntu 20.04, gói lành trên Python 3.12 / Ubuntu 24.04 (§3). Để mẫu kiểm tra nằm **đúng phân phối** với tập huấn luyện, ta gán môi trường theo cách tương tự.

Hệ quả cần nêu thẳng:

> Vì môi trường thu trace được gán theo nhãn đã biết, con số RQ3 thu được **không tách bạch được** phần đến từ năng lực phát hiện hành vi và phần đến từ việc khớp môi trường. Đây là hạn chế **kế thừa từ thiết kế của bộ dữ liệu gốc**, không phải từ quy trình ở đây.

Hai thí nghiệm bổ trợ (chạy trên CSV có sẵn, không tốn thêm thu trace) giúp định lượng phần nhiễu này:
- **E3** — dùng duy nhất `Package_Name.endswith('.tar.gz')` làm feature, kết quả đã chạy: test 1,0000 (RF/DT; `src/results/results.csv`)
- **E1/E2** — bỏ nhóm TCP + Install + 3 cột Filetop dạng text, đo mức sụt accuracy

Chi tiết ở §11 của [04-BANG-36-FEATURE.md](../1-doi-tuong/04-BANG-36-FEATURE.md).

---

## 2. Cấu hình đã chốt

| Hạng mục | Giá trị |
|---|---|
| **Số gói** | 270 **gói MỚI** (đề xuất 135 độc / 135 lành) — **không trùng** 14,271 gói của tác giả |
| **Nhãn** | biết trước (từ công bố mối đe doạ / danh sách gói phổ biến) |
| **Gói độc** | Python **3.8** · Ubuntu **20.04** · cài từ file local `.tar.gz` |
| **Gói lành** | Python **3.12** · Ubuntu **24.04** · cài theo **tên** từ PyPI |
| **Kiến trúc** | **x86_64** (khớp log của tác giả) |
| **Cửa sổ quan sát** | 120 giây tổng · `opensnoop -d 10` (giữ nguyên tham số tác giả) |
| **Công cụ** | `filetop-bpfcc 5` · `opensnoop-bpfcc -d 10` · `tcpstates-bpfcc` · `strace -f -ff -s 4096 -t -v` |
| **Chế độ strace** | attach qua `pgrep` (giữ nguyên cách tác giả) |

---

## 3. Phát hiện quyết định: hai bản OS

Đo trên log thô của tác giả:

| | Đường dẫn Python hệ thống | Số lần | ⇒ Bản OS |
|---|---|---|---|
| **Malicious** | `/usr/lib/python3.8` · `python38.zip` · `python3.8/dist-packages` | 41,694 · 2,410 · 7,066 | **Ubuntu 20.04** |
| **Benign** | `/usr/lib/python3.12` · `python312.zip` · `python3.12/dist-packages` | 16,898 · 1,612 · 2,489 | **Ubuntu 24.04** |

`dist-packages` là quy ước riêng của Debian/Ubuntu ⇒ đây là **Python hệ thống của distro**, không phải pyenv hay build từ nguồn.

### Hệ quả bắt buộc

Python 3.8 **không có trong kho Ubuntu 24.04**, và 3.8 đã hết hạn hỗ trợ (10/2024). Ba cách, chỉ một cách đúng:

| Cách | Đường dẫn stdlib sinh ra | Khớp log tác giả? |
|---|---|---|
| **Ubuntu 20.04 (python3.8 hệ thống)** | `/usr/lib/python3.8/` | ✅ **khớp** |
| deadsnakes trên 24.04 | không hỗ trợ 3.8 cho noble | ❌ không khả dụng |
| pyenv / build nguồn | `~/.pyenv/versions/3.8.x/lib/` | ❌ sai hẳn → hỏng `User_DIR_Access` |

⇒ **Bắt buộc dùng hai image VM riêng.**

> 📌 **Ghi nhận cho báo cáo:** hai lớp không chỉ khác phiên bản Python mà khác **toàn bộ môi trường** — kernel (5.4/5.15 vs 6.8), glibc (2.31 vs 2.39), phiên bản `bcc-tools`, phiên bản `strace`. Khác biệt glibc đặc biệt đáng chú ý vì nó quyết định syscall nào được gọi (ví dụ `clone` vs `clone3`), tức ảnh hưởng trực tiếp tới 10 feature PatternTraces.

---

## 4. Hạ tầng

```
Windows 11 (host) — Ryzen 7 255 · 8C/16T · 31 GB RAM · D: 92 GB trống
│
├── Hyper-V Virtual Switch "DySecLab"   (loại Private — KHÔNG nối host/LAN)
│
├── VM-GW          1 vCPU · 1 GB · Ubuntu 24.04 — gateway, nftables, log
│
├── VM-M01..M03    2 vCPU · 4 GB · Ubuntu 20.04 + Python 3.8   → gói ĐỘC
└── VM-B01..B03    2 vCPU · 4 GB · Ubuntu 24.04 + Python 3.12  → gói LÀNH
                   (tổng 13 vCPU / 25 GB — host còn 3 nhân + 6 GB)
```

**Chính sách mạng của VM-GW:**

| Hướng | Gói độc (VM-M) | Gói lành (VM-B) |
|---|---|---|
| → `pypi.org`, `files.pythonhosted.org` (443) | **DROP + LOG** | **ALLOW** (cần tải gói theo tên) |
| → mọi đích khác | **DROP + LOG** | **DROP + LOG** |
| ← vào | DROP | DROP |

> `tcpstates-bpfcc` vẫn ghi được `SYN_SENT` ở các kết nối bị chặn ⇒ feature `Remote_IPs_Access`/`Remote_Port_Access` **vẫn có tín hiệu C2**, mà dữ liệu không bao giờ thực sự rời máy.

---

## 5. Chuẩn bị hai image VM

### 5.1 Chung cho cả hai

```bash
apt-get update
apt-get install -y bpfcc-tools linux-headers-$(uname -r) linux-tools-$(uname -r)
apt-get install -y strace
pip3 install virtualenv --break-system-packages   # 24.04; trên 20.04 bỏ cờ này

# Tài khoản DUY NHẤT, cùng tên trên mọi VM
useradd -m -s /bin/bash dysec
mkdir -p /home/dysec/analysis/{archives,wheelhouse,env,out}

# Ghi lại phiên bản để đưa vào manifest
uname -r; python3 -V; pip3 -V; strace --version; dpkg -l | grep bpfcc
```

### 5.2 VM-M (gói độc) — Ubuntu 20.04

```bash
# python3.8 là Python hệ thống → không cần cài thêm
/usr/bin/python3.8 -V        # kỳ vọng: Python 3.8.10
# kiểm tra đường dẫn stdlib phải là /usr/lib/python3.8/
```

### 5.3 VM-B (gói lành) — Ubuntu 24.04

```bash
/usr/bin/python3.12 -V       # kỳ vọng: Python 3.12.3
```

### 5.4 Pin phiên bản công cụ build

```bash
# chạy BÊN TRONG venv, TRƯỚC khi bật tracer → không lọt vào trace
$VENV/bin/pip install pip==24.0 setuptools==75.1.0 wheel==0.44.0
```

> ⚠️ **Phải pin `setuptools`.** Bản mới đã bỏ hẳn `setup.py install`; nếu không pin thì sdist cũ (phần lớn gói độc là 2021–2024) sẽ build fail, tạo bất đối xứng theo tuổi gói.
> Trace của tác giả có dòng `SetuptoolsDeprecationWarning: setup.py install is deprecated` ⇒ họ dùng bản còn cảnh báo nhưng vẫn chạy được.
> Trên Ubuntu 20.04, `setuptools==75.1.0` yêu cầu Python ≥3.8 ✅. Nếu không cài được, hạ xuống `setuptools==68.*` và **ghi rõ vào manifest**.

---

## 6. Chuẩn bị gói

Chạy **một lần, có mạng**, trên host hoặc VM riêng — tách khỏi giai đoạn trace.

```
[S0] Dựng DANH SÁCH LOẠI TRỪ từ Combined Dataset.xlsx
     → 7,127 tên gói độc + 7,144 tên gói lành của tác giả
     → chuẩn hoá tên (lowercase, '-' ↔ '_' theo PEP 503) trước khi so

[S1] Chọn 270 gói MỚI, KHÔNG nằm trong danh sách loại trừ
     ĐỘC (135) : các mục mới trong pypi_malregistry thêm sau mốc dữ liệu tác giả
                 (12/2024 trở đi), hoặc công bố từ Fortinet / BleepingComputer /
                 The Hacker News / ReversingLabs / Kaspersky
     LÀNH (135): top gói tải nhiều trên PyPI (pypistats.org/top) chưa có trong
                 danh sách lành của tác giả
     → ghi selection.csv: tên, phiên bản, nhãn, nguồn, ngày công bố
     → ⚠️ KIỂM TRA LẠI phần giao với danh sách loại trừ = RỖNG

[S2] GÓI ĐỘC — tải từ archive pypi_malregistry
     cấu trúc: <tên>/<phiên bản>.tar.gz
     → lưu thành archives/<tên>-<phiên bản>.tar.gz
     → tính sha256

[S3] GÓI LÀNH — KHÔNG tải trước
     cài theo tên trực tiếp từ PyPI lúc trace (giữ nguyên cách tác giả)
     → chỉ cần ghi lại tên + phiên bản vào work_queue

[S4] Chuyển archives vào VM-M qua đĩa ảo VHDX gắn một lần
     TUYỆT ĐỐI KHÔNG dùng shared folder
```

> 📌 Bất đối xứng ở S2/S3 (độc tải trước, lành cài theo tên) là **có chủ đích** — đây chính là cách tác giả làm, và là thứ đang tái tạo.

---

## 7. Vòng thu trace một gói

### 7.1 Tham số

```bash
W=120                  # cửa sổ tổng (giây)
DOS=10                 # opensnoop -d 10   ← giữ nguyên tham số tác giả
FILETOP_INTERVAL=5
PY=/usr/bin/python3.8  # VM-M   |   /usr/bin/python3.12 trên VM-B
```

### 7.2 `trace_one.sh`

```bash
#!/bin/bash
PKG="$1"            # VM-M: "aaiohttp-0.1.tar.gz"   VM-B: "1337x"
ARCHIVE="$2"        # VM-M: đường dẫn file local    VM-B: rỗng
OUT="$HOME/analysis/out/$PKG"
VENV="$HOME/analysis/env/${PKG}_env"

cleanup() {
    kill $(jobs -p) 2>/dev/null
    deactivate 2>/dev/null
    rm -rf "$VENV" "$PIP_CACHE_DIR"
}
trap cleanup EXIT INT TERM

# ── T0: CHUẨN BỊ ────────────────────────────────────────────────
rm -rf "$VENV" "$OUT"; mkdir -p "$OUT"
export PIP_CACHE_DIR=$(mktemp -d)        # cache RIÊNG mỗi gói → luôn "lạnh"
$PY -m venv "$VENV"
"$VENV/bin/pip" install pip==24.0 setuptools==75.1.0 wheel==0.44.0 \
    > "$OUT/prewarm.log" 2>&1
#   ↑ chạy TRƯỚC khi bật tracer → không lọt vào trace
#   ↑ làm cho CẢ HAI LỚP (tác giả chỉ làm cho lớp độc — đây là chỗ ta sửa)

# ── T1: BẬT 4 LUỒNG GHI ─────────────────────────────────────────
T_START=$(date +%s)
timeout $W  filetop-bpfcc $FILETOP_INTERVAL > "$OUT/${PKG}_filetop_trace.txt"   2>&1 &
timeout $W  opensnoop-bpfcc -d $DOS         > "$OUT/${PKG}_opensnoop_trace.txt" 2>&1 &
timeout $W  tcpstates-bpfcc                 > "$OUT/${PKG}_tcptraces.txt"       2>&1 &
"$HOME/analysis/monitor.sh" "$PKG" "$OUT" &
sleep 2                                   # cho probe gắn xong

# ── T2: CÀI ĐẶT ─────────────────────────────────────────────────
TARGET="${ARCHIVE:-$PKG}"                 # file local (độc) hoặc tên gói (lành)
timeout $((W-10)) "$VENV/bin/pip" install "$TARGET" \
    --no-build-isolation --no-cache-dir \
    2>&1 | tee "$OUT/${PKG}_install_log.txt"
rc=${PIPESTATUS[0]}                       # ← KHÔNG dùng $? (sẽ lấy mã của tee)

# ── T3: CHỜ HẾT CỬA SỔ RỒI TẮT ─────────────────────────────────
while [ $(( $(date +%s) - T_START )) -lt $W ]; do sleep 1; done
kill $(jobs -p) 2>/dev/null; wait 2>/dev/null

# ── T4: DỌN & GHI SỔ ───────────────────────────────────────────
gzip -1 "$OUT"/strace_output_* 2>/dev/null       # giảm ~10 lần
case $rc in
  0)   status=success ;;
  124) status=timeout ;;
  *)   status=failed  ;;
esac
DUR=$(( $(date +%s) - T_START ))
echo "$PKG,$CLASS,$SHA256,$ATTEMPT,$status,$rc,$DUR,$(hostname),$($PY -V 2>&1),$("$VENV/bin/pip" -V 2>/dev/null | cut -d' ' -f2)" \
    >> "$HOME/analysis/manifest.csv"
```

### 7.3 `monitor.sh` (giữ nguyên cơ chế của tác giả)

```bash
#!/bin/bash
PKG="$1"; OUT="$2"
PIDFILE="$OUT/traced_pids_${PKG}.txt"; : > "$PIDFILE"

while true; do
  for proc in python python3 pip pip3; do
    for pid in $(pgrep -x $proc); do
      grep -q "^$pid$" "$PIDFILE" || {
        strace -f -ff -o "$OUT/strace_output_${pid}" -s 4096 -t -v -p "$pid" &
        echo "$pid" >> "$PIDFILE"
      }
    done
  done
  sleep 1
done
```

> 🔧 **Một sửa so với bản gốc:** thêm `&` sau lệnh `strace`. Bản của tác giả gọi `strace` ở foreground nên vòng lặp **bị kẹt ở PID đầu tiên** và không bắt được tiến trình anh em. Sửa chỗ này làm trace **đầy đủ hơn** bản gốc — phải ghi rõ là deviation, và nên chạy thử cả hai biến thể trên vài gói để đo mức chênh lệch.

---

## 8. Chính sách thử lại

| Loại | Dấu hiệu | Xử lý |
|---|---|---|
| 🔄 Hạ tầng | SSH đứt · hết đĩa · VM treo · `ConnectionError`/`ReadTimeoutError` khi tải | **thử lại**, **cùng cờ**, môi trường mới, tối đa **3 lần** |
| 📌 Lỗi của gói | `error: subprocess-exited-with-error` · thiếu `setup.py` · `No matching distribution` | **KHÔNG thử lại** — là **kết cục cần ghi nhận** (Table II của bài) |
| ⏱ Hết giờ | exit code **124** | **KHÔNG thử lại** — chính là "treo máy"/"chờ vô hạn" |

**Nguyên tắc:** cờ **cố định mọi lần thử**. Teardown toàn bộ giữa các lần, **kể cả thư mục strace**. Ghi `attempt` + `status` vào manifest.

> ⚠️ Bản gốc đổi cờ giữa các lần thử (lần ① có `--no-build-isolation --no-cache-dir`, lần ②③ không) ⇒ retry biến thành **thí nghiệm khác**. Đây là chỗ ta sửa.
> Ngoài ra bản gốc dùng `if ! pip ... | tee ...` nên lấy nhầm mã thoát của `tee` ⇒ nhánh retry gần như **không bao giờ chạy**. Ta dùng `${PIPESTATUS[0]}`.

---

## 9. Điều phối

```
Host (PowerShell)
  │
  ├── work_queue_malicious.csv  →  VM-M01, M02, M03   (45 gói/VM)
  ├── work_queue_benign.csv     →  VM-B01, B02, B03   (45 gói/VM)
  │
  └── mỗi gói:
        ssh dysec@<vm> "bash trace_one.sh <pkg> <archive>"
        scp -r dysec@<vm>:analysis/out/<pkg>  D:\traces\<class>\
        ssh dysec@<vm> "rm -rf analysis/out/<pkg>"
        ghi tiến độ → progress.json  (dừng/chạy tiếp được)

  revert checkpoint: mỗi 50 gói, HOẶC ngay sau gói có status ∈ {timeout, failed}
```

Revert checkpoint mất ~15–30 giây. 45 gói/VM ⇒ tối đa 1–2 lần revert mỗi VM. Không đáng kể.

---

## 10. Lọc nhiễu

Ba tầng, áp dụng ở khâu **parser** (không sửa dữ liệu thô):

| Tầng | Cách làm | Loại bỏ được |
|---|---|---|
| 1 | Dùng **Ubuntu Server**, không cài desktop environment | `gnome-system-mo`, Firefox (`StreamTrans`, `sqldb:c~lite`), `wireplumber` — nguồn nhiễu lớn nhất trong dữ liệu gốc |
| 2 | Hậu lọc theo cây tiến trình, dùng `traced_pids_<pkg>.txt` | hoạt động ngoài phạm vi pip |
| 3 | Danh sách đen trong parser: `*-bpfcc`, `strace`, `pgrep` | **chính thiết bị đo** |

> Tầng 3 **bắt buộc**. Trong dữ liệu gốc, `Read_Processes` của phần lớn gói là:
> `opensnoop-bpfcc, filetop-bpfcc, tcpstates-bpfcc, pgrep, gnome-system-mo` — tức top-5 tiến trình đọc file **không hề có `pip`**.
>
> 📌 Vì tầng 1 làm môi trường sạch hơn hẳn bản gốc, feature Filetop của ta sẽ **khác phân phối** so với dữ liệu tác giả. Đây là deviation có chủ đích, phải ghi rõ và định lượng ở §14.

---

## 11. Manifest

`manifest.csv` — một dòng mỗi lần thử:

| Cột | Ví dụ |
|---|---|
| `package` | `aaiohttp-0.1.tar.gz` |
| `class` | `malicious` / `benign` |
| `source` | `pypi_malregistry` / `pypi_index` |
| `sha256` | `e200c71b…` (chỉ gói độc) |
| `attempt` | `1` |
| `status` | `success` / `failed` / `timeout` / `transient_retry` |
| `pip_exit_code` | `0` / `1` / `124` |
| `duration_s` | `118` |
| `vm` | `VM-M01` |
| `os_release` | `Ubuntu 20.04.6 LTS` |
| `kernel` | `5.4.0-…` |
| `python` | `Python 3.8.10` |
| `pip` | `24.0` |
| `setuptools` | `75.1.0` |
| `bcc` | `0.12.0` |
| `strace` | `5.5` |
| `timestamp` | ISO-8601 |

> Manifest là thứ cho phép **chứng minh tính đối xứng** (hoặc chỉ ra chỗ bất đối xứng) khi viết báo cáo. Không có nó thì mọi tuyên bố về quy trình đều không kiểm chứng được.

---

## 12. An toàn

| # | Biện pháp | Vì sao |
|---|---|---|
| 1 | Virtual switch loại **Private** | không có đường tới host hay LAN |
| 2 | VM-GW chặn toàn bộ egress của VM-M, chỉ mở PyPI cho VM-B | malware không exfiltrate được |
| 3 | **Không share folder**; chuyển file qua VHDX gắn/tháo thủ công | tránh lây ngược về host |
| 4 | Checkpoint revert định kỳ + sau mọi gói lỗi | môi trường không tích luỹ nhiễm |
| 5 | ⚠️ **Thêm exclusion Windows Defender** cho `D:\archives` và `D:\traces` | **nếu không, Defender sẽ cách ly file malware giữa chừng và làm hỏng dataset** |
| 6 | Không bao giờ giải nén/mở archive độc trên host | — |
| 7 | VM-M không bao giờ bật đồng thời với VM có dữ liệu cá nhân | — |

---

## 13. Ngân sách

Tính ~150 giây/gói (120s cửa sổ + venv + dọn + revert), 6 VM song song (3 độc + 3 lành):

| | Giá trị |
|---|---|
| Gói mỗi VM | 45 |
| **Thời gian chạy** | **~1.9 giờ** |
| Chuẩn bị (tải archive, dựng VM) | 3–5 giờ (một lần) |
| Dung lượng thô | ~8.6 GB (270 × ~32 MB) |
| **Sau `gzip -1`** | **~1 GB** |

> Quy mô 270 gói rất nhẹ. Nếu muốn mở rộng về sau: 2,000 gói ≈ 14 giờ / ~7 GB; 14,271 gói ≈ 99 giờ / ~45 GB (vẫn vừa ổ D:).

---

## 14. Kiểm chứng

### 14.1 Kiểm chứng extractor — làm TRƯỚC khi thu 270 gói mới

270 gói mới **không có trong CSV của tác giả**, nên không đối chiếu trực tiếp được. Vì vậy extractor phải được kiểm chứng trước, trên **bộ mẫu 200 gói** (`QUT-DV25_Datasets`) — bộ này có **cả log thô lẫn feature đã trích** của tác giả.

Chạy extractor trên log thô của 200 gói đó → so từng feature với dòng tương ứng trong `QUT-DV25_Processed_Datasets`.

| # | Phép kiểm | Kỳ vọng | Trạng thái |
|---|---|---|---|
| 1 | `Total_System_Calls` của `1337x` | **28,644** | ✅ đã xác minh |
| 2 | Top-5 3-gram của `1337x` | `newfstatat×3` · `newfstatat→openat→fstat` · `lseek×3` · `fstat→ioctl→lseek` · `openat→fstat→ioctl` | ✅ đã xác minh **5/5 đúng thứ tự** |
| 3 | Số giá trị Pattern phân biệt toàn tập | ≈ 56 | chưa kiểm |
| 4 | Mean `IO_Operations` | 5,249.67 (lành) / 794.65 (độc) | chưa kiểm |
| 5 | Mean `Security_Operations` | 76.33 / 5.32 | chưa kiểm |
| 6 | Mean `Direct_Dependency_Count` | 1.84 / 0.00 | chưa kiểm |

### 14.2 Kiểm tra tính nhất quán nội bộ

| # | Phép kiểm | Ngưỡng cảnh báo |
|---|---|---|
| 1 | **Tỉ lệ cài thất bại theo lớp** | chênh > 10 điểm phần trăm ⇒ phiên bản Python/setuptools đang tạo bất đối xứng mới |
| 2 | Số gói `status=timeout` theo lớp | chênh lớn ⇒ xem lại cửa sổ 120s |
| 3 | Số gói `attempt > 1` | nếu > 5% ⇒ hạ tầng không ổn định, kết quả kém tin cậy |
| 4 | Phân phối `Total_System_Calls` | so với bộ gốc; lệch > 1 bậc ⇒ parser hoặc môi trường sai |

### 14.3 Ba deviation có chủ đích — phải ghi vào báo cáo

| # | Deviation | Lý do |
|---|---|---|
| 1 | `monitor.sh` chạy `strace` ở **background** (thêm `&`) | bản gốc kẹt ở PID đầu tiên, bỏ lỡ tiến trình anh em |
| 2 | **Cờ pip cố định** mọi lần thử + dùng `${PIPESTATUS[0]}` | bản gốc đổi cờ giữa các lần và lấy nhầm mã thoát của `tee` |
| 3 | Pre-install `setuptools` cho **cả hai lớp** | bản gốc chỉ làm cho lớp độc → bất đối xứng trạng thái venv |

Ngoài ra, môi trường **không GUI** làm feature Filetop sạch hơn bản gốc — nên so sánh trực tiếp nhóm Filetop với dữ liệu tác giả là **không hợp lệ**. Phải định lượng chênh lệch này ở §14.1.

---

## 15. Ngoài phạm vi — ghi lại cho tương lai

> ⛔ **KHÔNG nằm trong phạm vi đồ án này.** Chép lại ở đây để không mất ý tưởng.

Cùng hạ tầng, đổi **một dòng cấu hình**, cho ra kết quả tách bạch được phần "năng lực phát hiện" khỏi phần "khớp môi trường" — thứ mà cấu hình ở §1 không làm được.

### Thiết kế

```
Cùng 270 gói, nhãn biết trước
   ├── Run A: TẤT CẢ (cả độc lẫn lành) chạy Ubuntu 24.04 + python3.12
   └── Run B: TẤT CẢ (cả độc lẫn lành) chạy Ubuntu 20.04 + python3.8
            ↓
   Đưa cả hai run qua mô hình đã train trên CSV của tác giả
            ↓
   So sánh dự đoán giữa A và B
```

### Diễn giải

| Kết quả | Kết luận |
|---|---|
| Dự đoán **đảo hàng loạt** giữa A và B | 🎯 Mô hình học **môi trường thu thập**, không học hành vi gói |
| Dự đoán **ổn định** giữa A và B | Mô hình thật sự học hành vi — bài báo được củng cố |

### Vì sao đáng làm

- Chi phí: 270 gói × 2 run ÷ 6 VM ≈ **4 giờ**
- Ghép với **E3** (dùng mỗi `Package_Name.endswith('.tar.gz')` làm feature duy nhất, kết quả đã chạy: test 1,0000 (RF/DT; `src/results/results.csv`)) thì có **hai bằng chứng độc lập** cho cùng một kết luận
- Biến toàn bộ phát hiện về confound từ "nghi ngờ" thành "đo được"

> Đây là phần có giá trị học thuật cao nhất của đồ án, và dùng lại nguyên hạ tầng đã dựng.

---

> 📌 **Trạng thái:** thiết kế đã đủ chi tiết để hiện thực hoá. Bước tiếp theo là code — theo thứ tự: script dựng VM → `trace_one.sh` + `monitor.sh` → orchestrator PowerShell → parser (kiểm chứng bằng §14.1).
