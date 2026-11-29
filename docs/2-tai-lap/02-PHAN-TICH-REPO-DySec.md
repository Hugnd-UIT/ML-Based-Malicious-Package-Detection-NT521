# Phân tích repo DySec — Hồ sơ tái lập (phần 2)

> **Tài liệu này là gì:** toàn bộ thông tin trích xuất và phân tích từ **repo sản phẩm cuối của tác giả** (`DySec/`), bao gồm cả file PDF hướng dẫn môi trường.
> **Chưa đọc:** `QUT-DV25/` và `QUT-DV25_Datasets/`.
> **Đọc kèm:** [01-PHAN-TICH-BAI-BAO-DySec.md](01-PHAN-TICH-BAI-BAO-DySec.md) — từ điển thuật ngữ nằm ở §0.5 của file đó.
> **Ngày lập:** 2026-11-20

---

## MỤC LỤC

- [0. Thuật ngữ mới](#0-thuật-ngữ-mới-bổ-sung-cho-file-01)
- [1. Kiểm kê repo](#1-kiểm-kê-repo)
- [2. Quy trình thu trace thật](#2-quy-trình-thu-trace-thật)
- [3. File PDF hướng dẫn môi trường](#3-file-pdf-hướng-dẫn-môi-trường)
- [4. Schema dữ liệu thật — 189 cột](#4-schema-dữ-liệu-thật--189-cột)
- [5. ✅ Giải mã cơ chế PatternTraces](#5--giải-mã-cơ-chế-patterntraces)
- [6. 🗺️ Bản đồ 36 feature: bài báo ↔ repo](#6-️-bản-đồ-36-feature-bài-báo--repo)
- [7. 3 notebook tiền xử lý](#7-ba-notebook-tiền-xử-lý)
- [8. 🚨 Model thật train trên 168,778 feature](#8--model-thật-train-trên-168778-feature)
- [9. 🔴 Ba nguồn công bố mô tả ba quy trình khác nhau](#9--ba-nguồn-công-bố-mô-tả-ba-quy-trình-khác-nhau)
- [10. ⚠️ Ba rủi ro phương pháp luận](#10-️-ba-rủi-ro-phương-pháp-luận)
- [11. Những gì repo KHÔNG có](#11-những-gì-repo-không-có)
- [12. Bảng gap cập nhật G1–G19](#12-bảng-gap-cập-nhật-g1g19)
- [13. Đặc tả harness tự dựng](#13-đặc-tả-harness-tự-dựng)
- [14. Việc cần làm tiếp](#14-việc-cần-làm-tiếp)

---

## 0. Thuật ngữ mới (bổ sung cho file 01)

| Thuật ngữ | Giải thích ngắn |
|---|---|
| **strace** | Công cụ Linux ghi lại **mọi lời gọi hệ thống** của một tiến trình. Khác eBPF ở chỗ nó bám vào từng tiến trình cụ thể (qua `ptrace`) và làm chương trình chạy chậm đi đáng kể. |
| **`-f` / `-ff`** (cờ strace) | `-f` theo dõi cả tiến trình con sinh ra. `-ff` ghi **mỗi PID một file riêng**. |
| **attach vs launch** | *Attach* = strace bám vào một tiến trình **đang chạy** (bỏ lỡ phần đã chạy trước đó). *Launch* = strace **tự khởi động** chương trình nên bắt được từ syscall đầu tiên. |
| **pickle / `.pkl`** | Định dạng Python dùng để lưu một đối tượng ra file. **Mở file pickle sẽ THỰC THI code nằm trong đó** → file pickle lạ là nguy hiểm. |
| **`pickletools`** | Thư viện chuẩn Python cho phép **đọc cấu trúc** file pickle mà **không thực thi** nó. Đây là cách an toàn để xem bên trong một `.pkl`. |
| **MEMOIZE / BINGET** | Cơ chế của pickle: chuỗi lặp lại chỉ lưu **một lần**, các lần sau tham chiếu lại. Vì vậy quét file pickle tìm chuỗi có thể bỏ sót giá trị. |
| **`n_features_in_`** | Thuộc tính sklearn ghi lại **số chiều đầu vào** mà model đã được huấn luyện. |
| **`feature_names_in_`** | Thuộc tính sklearn ghi **tên cột** — chỉ tồn tại nếu model được `fit` bằng DataFrame; `fit` bằng mảng numpy thì không có. |
| **`LabelEncoder`** | Biến mỗi giá trị chuỗi khác nhau thành một **số nguyên tuỳ ý** (0, 1, 2…). Tạo ra thứ tự giả nếu đưa thẳng vào model dạng số. |
| **`pd.factorize`** | Tương tự `LabelEncoder` nhưng của pandas. |
| **Bag-of-n-grams** | Cách biến văn bản thành vector: đếm tần suất của từng đoạn n phần tử. Sinh ra **rất nhiều chiều** (hàng chục đến hàng trăm nghìn). |
| **`p ≫ n`** | Tình huống số **chiều đặc trưng** lớn hơn hẳn số **mẫu dữ liệu**. Rất dễ overfit. |
| **`virtualenv` vs `venv`** | Hai công cụ tạo môi trường ảo Python khác nhau. `virtualenv` là gói bên ngoài, tự seed sẵn `pip`/`setuptools`/`wheel`; `venv` là module có sẵn trong Python. |
| **UFW** | Tường lửa đơn giản của Ubuntu. Mặc định: **chặn kết nối vào, cho phép kết nối ra**. |
| **avahi-daemon** | Dịch vụ mDNS giúp truy cập máy bằng tên `.local`. Sinh traffic multicast nền. |
| **`PIPESTATUS`** | Mảng bash chứa mã thoát của **từng lệnh trong pipeline**. Cần dùng khi có `| tee`, vì `$?` chỉ trả mã thoát của lệnh **cuối** pipeline. |
| **Label leakage (rò rỉ nhãn)** | Model học được một manh mối quá dễ mà manh mối đó gắn chặt với đáp án → điểm cao giả tạo, ra thực tế thì mù. |
| **Confound (biến gây nhiễu)** | Một khác biệt hệ thống giữa hai lớp **không liên quan tới thứ ta muốn đo**, khiến model học nhầm. Ví dụ: nếu gói lành toàn là wheel còn gói độc toàn là sdist thì model học "wheel vs sdist" chứ không phải "lành vs độc". |

---

## 1. Kiểm kê repo

**315 file**, nhưng phần "thịt" chỉ có **4 file code**.

| Loại | SL | Nội dung |
|---|---|---|
| `.png` / `.jpg` | 236 | Biểu đồ. **Một số chứa tên feature** → có giá trị |
| `.pkl` | 54 | Model đã train: **6 model × 9 bộ feature** |
| `.csv` | 9 | `model_comparison_results.csv` cho từng bộ feature |
| `.log` | 6 | Log similarity (4 file) + log quét VirusTotal (2 file), 4.2–7.9 MB/file |
| `.xlsx` | 3 | Danh sách gói độc / gói lành / dataset gộp |
| `.ipynb` | 3 | `Preprocessing-0/1/2` |
| `.sh` | 1 | **Quan trọng nhất** — 3 script gộp làm một |
| `.pdf` | 1 | Hướng dẫn dựng môi trường (4 trang) |

**Cấu trúc 4 pha** khớp bài báo: Phase (i) Data Collection → (ii) Trace Extraction → (iii) Data and Model Analysis → (iv) Real-time Detection.

**Phát hiện ngay từ kiểm kê:** repo có **6 model** — `RF`, `DT`, `SVM`, `GB`, **`KNN`**, **`Logistic Regression`**. Bài báo chỉ báo cáo 4, **bỏ KNN và LR**. (LR đạt 0.9505 — gần bằng RF; KNN chỉ 0.8337 — tệ nhất.)

---

## 2. Quy trình thu trace thật

File `DySec_Phase (ii) Trace Extraction/2. .../eBPF Program Linux Kernel.sh` thực chất là **3 script nối lại**.

### 2.1 Script A — cài môi trường (một lần mỗi máy)

```bash
apt-get update
apt-get install -y python3 python3-pip
apt-get install -y bpfcc-tools linux-headers-$(uname -r)
apt-get install -y linux-tools-$(uname -r)
apt-get install -y bpftrace
pip3 install virtualenv --break-system-packages
```

### 2.2 Script B — `trace.sh <package_name>`

```
[dọn]   xoá 4 file trace cũ + venv cũ
Step 0  tạo thư mục output; virtualenv Environments/${PKG}_env
Step 1  activate; pip install setuptools        ← HARDCODE "setuptools", chạy TRƯỚC khi bật tracer
Step 2  sudo ./monitor.sh "$PKG" &              ← bật strace chạy nền
Step 3  sudo filetop-bpfcc 5        > Filetop Traces/${PKG}_filetop_trace.txt  &
        sudo opensnoop-bpfcc -d 10  > Opensnoop Traces/${PKG}_opensnoop_trace.txt &
        sudo tcpstates-bpfcc        > TCP Traces/${PKG}_tcptraces.txt &
        sleep 5
Step 4  CÀI GÓI — tối đa 3 lần thử:
          ① pip  install $PKG --break-system-packages --no-build-isolation --no-cache-dir
          ② pip3 install $PKG                       ← KHÔNG còn 2 cờ kia
          ③ pip  install $PKG --break-system-packages
          ④ thất bại → deactivate; exit 1
        mọi lần: 2>&1 | tee Installation_status/${PKG}_install_log.txt
Step 5  deactivate
Step 6  in thông báo kết thúc                   ← KHÔNG có lệnh kill nào
```

### 2.3 Script C — `monitor.sh <package_name>` (chạy nền)

```bash
mkdir -p Trace_Outputs/${PKG}       # xoá nếu đã tồn tại
touch PIDs/traced_pids_${PKG}.txt

while true; do
  for proc in python python3 pip pip3; do
    for pid in $(pgrep -x $proc); do
      if ! đã_trace $pid; then
        sudo strace -f -ff -o Trace_Outputs/${PKG}/strace_output_${pid} \
                    -s 4096 -t -v -p $pid
        echo $pid >> traced_pids
      fi
    done
  done
  sleep 1
done
```

**Ý nghĩa cờ strace:** `-f` theo tiến trình con · `-ff` mỗi PID một file · `-s 4096` in tối đa 4096 ký tự chuỗi · `-t` dấu thời gian · `-v` không rút gọn struct.

→ Sinh file `strace_output_<pid>.<pid>`, khớp chính xác cột `Filename` trong CSV: `1337x_strace_output_24584.24584`.

### 2.4 🔴 Sáu điểm bất thường trong code

| # | Vấn đề | Hệ quả |
|---|---|---|
| 1 | **Không có mốc 120 giây nào.** `opensnoop` dừng sau `-d 10`; `filetop`/`tcpstates`/`monitor.sh` chạy **vô hạn**; **không có `kill`** | Cửa sổ quan sát do người vận hành quyết định. **opensnoop chỉ có 10 giây dữ liệu** |
| 2 | `strace ... -p $pid` chạy **foreground** → **block** tới khi tiến trình chết | Vòng `while` kẹt ở PID đầu tiên; không theo dõi song song như ý định. Nhờ `-f` nên vẫn bắt được cây con |
| 3 | Lần ① có `--no-cache-dir --no-build-isolation`, lần ② ③ **không có** | Gói fail lần đầu được cài bằng **cấu hình khác** → mẫu không đồng nhất |
| 4 | `clear_package_files` **không xoá** `Trace_Outputs/` | 4 file trace giữ lần cuối, nhưng **strace có thể lẫn nhiều lần thử** |
| 5 | 3 probe eBPF **không lọc PID** (toàn hệ thống); strace **có lọc** theo tên tiến trình | Hai nguồn có phạm vi khác nhau |
| 6 | **`if ! pip ... \| tee ...`** — bash lấy mã thoát của `tee` (luôn 0), không phải của `pip` | ⚠️ **Nhánh retry gần như KHÔNG BAO GIỜ kích hoạt.** Cần kiểm chứng trên log thật — nếu đúng thì vấn đề #3 chưa từng xảy ra trên thực tế |

---

## 3. File PDF hướng dẫn môi trường

`Environment Setup with eBPF Program and Linux Kernel Installation Guidelines.pdf` — 4 trang, tiêu đề **"QUT-DV25"**, ký số 27/07/2025.

### 3.1 ✅ Làm rõ được

**Cấu hình cụm thật**
- 16 Pi chia **2 cluster**, hostname `TruNETS-QUT-1..16.local`
- IP `192.168.0.50` – `192.168.0.65`, router `192.168.0.1`
- Spec: **4 GB RAM / thẻ nhớ 32 GB** (riêng node 13: 16 GB)
- Khớp với `Local_IPs_Access = 192.168.0.105, 192.168.0.1` trong Appendix A1 ✓

**Mạng KHÔNG air-gap — xác nhận chắc chắn**
```bash
sudo ufw allow ssh
sudo ufw enable
```
UFW mặc định **chặn vào, cho phép toàn bộ ra** → dependency tải được, C2 gọi ra được.
Giải thích luôn ví dụ `Etc_DIR_Access = /etc/ufw/ufw.conf` ✓
Có cài `avahi-daemon` (mDNS) → sinh traffic multicast nền, parser cần biết để lọc nhiễu.

**Giải thích dòng "System prerequisites required: 0 độc / 37 lành" (Table II)**
```
• Install system dependencies (If applicable and note in Excel):
    sudo apt-get install libx11-dev libxtst-dev
```
→ Đây là **bước thủ công**, ghi tay vào Excel. Không phải phát hiện tự động.

**Xác nhận lần 2: cài gói THEO TÊN từ PyPI**
```
pip install packageName   or   pip3 install packageName
```

### 3.2 🔴 Và làm lộ thêm 4 mâu thuẫn

| # | Phát hiện | Vì sao quan trọng |
|---|---|---|
| 1 | **Quy trình là THỦ CÔNG.** PDF hướng dẫn: tạo venv → activate → *"mở terminal khác chạy `sudo ./monitor.sh`"* → `pip install` → `deactivate` | Không hề có pipeline tự động phân tán qua SSH như Algorithm 1 mô tả |
| 2 | PDF ghi **`pip install packageName` trần**, không có cờ nào | Cờ **khác nhau giữa PDF và `.sh`** ⇒ **G14/G15 mở lại** |
| 3 | PDF **chỉ nhắc `monitor.sh`**, không nhắc 3 probe eBPF trong quy trình chạy | 3 luồng eBPF có thể bật theo cách khác |
| 4 | **Ba quy ước đặt tên venv:** PDF `packageName_env_tr` · `.sh` `${PKG}_env` · Appendix A1 `~/Analysis/Env/1337z-4.4.7` | Ba tài liệu mô tả **ba phiên bản khác nhau** của cùng quy trình |

**Vẫn không có trong PDF:** mốc 120 giây, lệnh `kill`, phiên bản pip, phiên bản Python.

---

## 4. Schema dữ liệu thật — 189 cột

`CombinedBenignMaliciousDataset.csv`: **14,271 dòng × 189 cột**.
Con số "62 candidate features" trong bài là **đã lọc sẵn** từ 189 này, và bước lọc đó **không có trong repo**.

**Cột định danh:** `Filename`, `Package_Name` · **Nhãn:** `Level` (0 = benign)

### 4.1 Nhóm syscall — 13 nhóm, không phải 6

```
File · Memory · Network · Process Management · I/O · Time · Signal
IPC · Thread · Resource · Filesystem · Security · Miscellaneous
```
Mỗi nhóm có **3 cột**: `<X> Operations` (tổng) · `Unique <X> Operations` (số loại) · `Unique <X> Operations List` (chuỗi text).

### 4.2 ✅ Giải được con số CF = 17 của SystemCallTraces

```
13 cột đếm theo nhóm chức năng
 + Total System Calls + Unique System Calls + Total Errors + Unique Errors
 ───────────────────────────────────────────────────────────────────────
 = 17  ✓ khớp chính xác Table III
```
7 nhóm bị loại khỏi 36: **Memory, Signal, IPC, Thread, Resource, Filesystem, Miscellaneous**.

### 4.3 Các cột khác đã nhìn thấy

| Nguồn | Cột |
|---|---|
| Opensnoop | `Etc`, `Other`, `Total_Entries`, `Unique_C-COMM_Count`, `Python_Related_Count` (+ suy ra `Root`, `Temp`, `Home`, `User`, `Sys`) |
| TCP | `Unique_LADDR_Count`, `Unique_RADDR_Count`, `Unique_LPORT_Count`, `Unique_RPORT_Count` |
| Filetop | `Read_Processes`, `Write_Processes`, `Total_Reads`, `Total_Read_Data_Transfer`, `Total_Write_Data_Transfer`, `Read_Data_Transfer_Processes`, `Write_Data_Transfer_Processes` |
| Install | `Total_Dependencies`, `Direct_Dependencies`, `Indirect_Dependencies` + ba bản `*_Dependency_Count` |
| Khác | Cột đếm **riêng cho từng syscall** (`bind`, `recvmsg`, `rt_sigprocmask`…) và **từng mã lỗi** (`ENETUNREACH`…) — chiếm phần lớn trong 189 cột |

### 4.4 Ba quy ước đặt tên khác nhau

| Quy ước | Dùng ở | Ví dụ |
|---|---|---|
| `Title Case With Spaces` | syscall / pattern | `File Operations` |
| `Bare` | opensnoop | `Etc`, `Other` |
| `Snake_Case_Count` | tcp | `Unique_LADDR_Count` |

→ Dấu hiệu 189 cột được ghép từ **nhiều parser riêng, mỗi loại trace một script**.
**Đây chính là kiến trúc nên bắt chước:** 4 parser độc lập → 4 bảng → join theo `Package_Name`.

---

## 5. ✅ Giải mã cơ chế PatternTraces

### 5.1 n = 3

`Pattern 1` … `Pattern 5` chứa **chuỗi 3 syscall liên tiếp dạng text**:

```
Pattern 1: newfstatat -> newfstatat -> newfstatat
Pattern 2: newfstatat -> openat -> fstat
Pattern 3: lseek -> lseek -> lseek
Pattern 4: fstat -> ioctl -> lseek
Pattern 5: openat -> fstat -> ioctl
```

`Pattern 1` **giống nhau ở cả 5 dòng mẫu** còn Pattern 2–5 thì khác → rất có khả năng đây là **top-5 3-gram xuất hiện nhiều nhất của từng gói, xếp theo tần suất giảm dần**.

### 5.2 Advanced Pattern = 3-gram + trạng thái lỗi + trạng thái fd

```
lseek -> lseek -> lseek -> no-error -> no-fd
newfstatat -> openat -> fstat -> no-error -> no-fd
close -> newfstatat -> newfstatat -> no-error -> ...
```

Đây chính là thứ xuất hiện trong Table VI và Appendix A1 của bài mà không ai giải thích:
- **trạng thái lỗi:** `no-error`, `error=ENOENT`, `error=EACCES`
- **trạng thái fd:** `no-fd`, `fd=1`, `file-fd`, `pipe-fd`, `stdout`

### 5.3 `Pattern_1..Pattern_10` của bài = `Pattern 1-5` + `Advanced Pattern 1-5`

CF = 10, DF = 0, SEF = 10 ✓ khớp Table III. Nhóm duy nhất không mất feature nào.

### 5.4 ✅ 56 chuỗi pattern — **không cần đi xin**

**Không tồn tại danh sách 56 chuỗi cố định được định nghĩa trước.** Con số 56 là **thuộc tính tự sinh của dữ liệu**: lấy hợp tất cả giá trị khác nhau trong 10 cột đó trên 14,271 gói thì ra 56 chuỗi duy nhất.

Lý do chỉ có 56: các 3-gram đứng đầu bảng tần suất bị vài chuỗi phổ biến thống trị, nên dù có 14 nghìn gói thì tập top-5 vẫn lặp quanh một nhóm nhỏ.

> 🎯 **Phép kiểm chứng số 1 cho extractor:** sau khi chạy extractor trên log thô, tính
> `df[pattern_cols].stack().nunique()`.
> Ra khoảng **56** ⇒ logic top-5 3-gram đúng. Lệch nhiều ⇒ cách xếp hạng/phá hoà khác.

### 5.5 Cách mã hoá trong notebook

```python
columns_to_encode = ['Unique System Calls List', 'Unique Errors List',
                     'Unique File Operations List',
                     'Pattern 1'...'Pattern 5',
                     'Advanced Pattern 1'...'Advanced Pattern 5']
for column in columns_to_encode:
    df[column] = label_encoder.fit_transform(df[column])
```

Mỗi ô Pattern là **một chuỗi text**, được `LabelEncoder` biến thành **số nguyên tuỳ ý**. Không phải đếm tần suất, không phải tỉ lệ.

> ⚠️ Về phương pháp đây là lựa chọn tệ — gán ID tuỳ ý cho chuỗi rồi đưa vào model dạng số tạo ra thứ tự giả (pattern ID 7 "lớn hơn" ID 3 một cách vô nghĩa).

---

## 6. 🗺️ Bản đồ 36 feature: bài báo ↔ repo

**35/36 đã xác định.**

### SysCallTraces (6/6) ✅ khớp tên

| Bài báo | Repo |
|---|---|
| `IO_Operations` | `I/O Operations` |
| `File_Operations` | `File Operations` |
| `Network_Operations` | `Network Operations` |
| `Time_Operations` | `Time Operations` |
| `Security_Operations` | `Security Operations` |
| `Process_Operations` | `Process Management Operations` |

### PatternTraces (10/10) ✅ đổi tên

| Bài báo | Repo |
|---|---|
| `Pattern_1` … `Pattern_5` | `Pattern 1` … `Pattern 5` |
| `Pattern_6` … `Pattern_10` | `Advanced Pattern 1` … `Advanced Pattern 5` |

### InstallTraces (3/3) ✅ khớp tên chính xác

| Bài báo | Repo |
|---|---|
| `Total_Dependencies` | `Total_Dependencies` |
| `Direct_Dependencies` | `Direct_Dependencies` |
| `Indirect_Dependencies` | `Indirect_Dependencies` |

**CF = 6 khớp chính xác:** repo có **cặp đôi** cho mỗi loại —
`Total_Dependencies` + `Total_Dependency_Count` · `Direct_*` + `Direct_*_Count` · `Indirect_*` + `Indirect_*_Count`

Phân biệt: `*_Dependencies` = **chuỗi danh sách** (Appendix A1: `4 (beautifulsoup4-0.1; cloudscraper<2.0.0,>=1.2.71; …)`), `*_Dependency_Count` = **số thuần**.

### FiletopTraces (4 khớp / 1 suy ra)

| Bài báo | Repo | Trạng thái |
|---|---|---|
| `Read_Processes` | `Read_Processes` | ✅ trùng tên |
| `Write_Processes` | `Write_Processes` | ✅ trùng tên |
| `Read_Data_Transfer` | `Total_Read_Data_Transfer` | ✅ bài rút gọn bỏ `Total_` |
| `Write_Data_Transfer` | `Total_Write_Data_Transfer` | ✅ bài rút gọn |
| `File_Access_Processes` | `File_Access_Processes` | 🟡 suy ra (không lọt top-7 biểu đồ) |

**CF = 9 tái dựng:**
```
Read_Processes · Write_Processes · Total_Reads · Total_Writes
Total_Read_Data_Transfer · Total_Write_Data_Transfer
Read_Data_Transfer_Processes · Write_Data_Transfer_Processes
File_Access_Processes                                        = 9 ✓
```
`Total_Writes` vắng trong biểu đồ dù `Total_Reads` có → nằm trong nhóm bị loại vì tương quan.

### OpensnoopTraces (2 thấy / 5 suy ra)

| Bài báo | Repo | Trạng thái |
|---|---|---|
| `Root_DIR_Access` | `Root` | 🟡 suy ra |
| `Temp_DIR_Access` | `Temp` | 🟡 suy ra |
| `Home_DIR_Access` | `Home` | 🟡 suy ra |
| `User_DIR_Access` | `User` | 🟡 suy ra |
| `Sys_DIR_Access` | `Sys` | 🟡 suy ra |
| `Etc_DIR_Access` | `Etc` | ✅ thấy trực tiếp |
| `Other_DIR_Access` | `Other` | ✅ thấy trực tiếp |

**CF = 12 → SEF = 7 khớp:** 7 vùng thư mục được giữ; 5 cột bị loại gồm `Total_Entries`, `Unique_C-COMM_Count`, `Python_Related_Count` + 2 cột chưa rõ.

### TCPTraces (4 thấy / 1 chưa rõ)

| Bài báo | Repo | Trạng thái |
|---|---|---|
| `Local_IPs_Access` | `Unique_LADDR_Count` | ✅ (LADDR = local address) |
| `Remote_IPs_Access` | `Unique_RADDR_Count` | ✅ |
| `Local_Port_Access` | `Unique_LPORT_Count` | ✅ |
| `Remote_Port_Access` | `Unique_RPORT_Count` | ✅ |
| `State_Transition` | **?** | ❌ chưa rõ — phải dẫn xuất từ `OLDSTATE`/`NEWSTATE` của `tcpstates-bpfcc` |

### Tổng kết

| Nhóm | Khớp tên | Đổi tên | Suy ra | Chưa rõ |
|---|---|---|---|---|
| SysCallTraces (6) | 6 | — | — | — |
| PatternTraces (10) | — | 10 | — | — |
| InstallTraces (3) | 3 | — | — | — |
| FiletopTraces (5) | 2 | 2 | 1 | — |
| OpensnoopTraces (7) | 2 | — | 5 | — |
| TCPTraces (5) | — | 4 | — | 1 |
| **TỔNG 36** | **13** | **16** | **6** | **1** |

> 💡 **Kết luận quan trọng:** Table III của bài báo **được tính trên chính dataset 189 cột này**. Bằng chứng: các con số CF khớp *chính xác* mà không thể do trùng hợp — SysCall **17 = 13 + 4**, Pattern **10 = 5 + 5**, Install **6 = 3 × 2**, Filetop **9**. Quy trình 62 → 40 → 36 trong bài là **có thật**.

---

## 7. Ba notebook tiền xử lý

### 7.1 Chúng làm gì

| Notebook | Input | Nội dung |
|---|---|---|
| `Preprocessing-0` | `CombinedBenignMaliciousDataset.csv` (189 cột) | `pd.factorize` cột chuỗi → MinMaxScaler → ma trận tương quan → lọc → chia train/test |
| `Preprocessing-1` | `trace_statistics_with_advanced_patterns.csv` | `LabelEncoder` 13 cột text + MinMaxScaler 16 cột số → mạng Keras multi-input |
| `Preprocessing-2` | `CombinedBenignMaliciousDataset.csv` | **Copy y nguyên của -1**, chỉ đổi file input và tên nhãn (`target` → `Level`) |

### 7.2 🔴 Đây là code THĂM DÒ, không phải pipeline chính thức

| Notebook làm | Bài báo / kết quả chính thức |
|---|---|
| lọc tương quan **`mean(\|r\|) > 0.25`** → bỏ đúng **5 cột** (189 → 184) | `\|r\| > 0.50` từng cặp → 62 → 40 → 36 |
| chia **`test_size=0.3, random_state=3033`** (70/30) | 70/15/15 + 5-fold CV |
| `pd.factorize` / `LabelEncoder` | n-gram + tần suất |
| train **mạng Keras multi-input** (Dense 128→64, concatenate, sigmoid) | 4 model cổ điển |

5 cột bị loại bởi tương quan: `Unique Errors`, `bind`, `recvmsg`, `rt_sigprocmask`, `ENETUNREACH`.

→ **Pipeline thật (189 → 62 → 36, n-gram, 6 model) KHÔNG nằm trong repo.**

---

## 8. 🚨 Model thật train trên 168,778 feature

Đọc an toàn các file `.pkl` bằng `pickletools` (không thực thi):

| Bộ feature | `n_features_in_` **thật** | Bài báo công bố |
|---|---|---|
| **CombinedTraces** | **168,778** | 36 |
| **PatternTraces** | **1,473** | 10 |
| **Metadata Analysis** | **764** | 57 |
| **Static Analysis** | **63** | 21 |

Hậu tố `_ngrams` trong tên file giờ đã rõ nghĩa: họ **vector hoá các cột text** thành không gian bag-of-n-grams khổng lồ.

Tập train chỉ ~10,000 mẫu mà có 168,778 chiều → **p ≫ n**, rất dễ overfit.

### 8.1 Siêu tham số thật (sklearn **1.5.1**)

| Model | Tham số | **Repo thật** | Bài báo |
|---|---|---|---|
| **RF** (Combined) | `n_estimators` | **10** | 100 |
| | `max_features` | `'sqrt'` | — |
| | `random_state` | **None** → *không reproducible* | — |
| **RF** (Pattern) | `n_estimators` | **100** | 100 |
| **DT** | `max_depth` | **2** | 8 |
| | `min_samples_split` | **20** | 10 |
| | `random_state` | 42 | — |
| **GB** | `n_estimators` | **10** | 100 |
| | `max_depth` | **2** | 5 |
| | `learning_rate` | **0.01** | 0.1 |
| | `criterion` | `friedman_mse` | — |
| **SVM** | `kernel` | `'linear'` ✓ | linear ✓ |
| | `probability` | `True` ✓ | ✓ |
| | `random_state` | 42 | — |

Chỉ **SVM khớp bài**. RF/DT/GB lệch hoàn toàn, và RF giữa hai lần chạy cũng không nhất quán với nhau (10 vs 100 cây).

> `feature_names_in_` **không tồn tại** trong các `.pkl` → model được `fit` bằng **mảng numpy**, không phải DataFrame. Vì vậy không lấy được tên cột từ model.

### 8.2 🔧 ĐÃ SỬA — chỉ có MỘT pipeline, không phải hai nhánh

> Bản đầu của mục này viết rằng tác giả chạy "hai nhánh thí nghiệm song song" (36 feature vs 168k chiều). **Sai.** Xác minh sau đó cho thấy chỉ có **một** pipeline, được mô tả ở hai mức trừu tượng.

**Bằng chứng (xem §9.1 file 06):** tự tính số 2-gram + 3-gram **từ** phân biệt trên 10 cột `Pattern_*` của 14,271 dòng → **1,473**. `n_features_in_` của `PatternTraces/RF_best_model_ngrams.pkl` → **1,473**. Khớp tuyệt đối.

| | Nghĩa thật |
|---|---|
| **"36 features"** trong bài | **36 CỘT đầu vào** |
| **`n_features_in_ = 168,778`** | **số chiều SAU khi `CountVectorizer(2,3)` nở các cột text ra** |

Và câu trong bài — *"n-grams were employed to represent contiguous sequences of n events… vectorized into frequency-based representations"* — **chính là** mô tả `CountVectorizer`. Không mâu thuẫn gì.

Các notebook `Preprocessing-0/1/2` dùng `LabelEncoder`/`factorize` chỉ là **nhánh thăm dò bỏ đi**, không phải pipeline chính thức.

**Phần vẫn đúng:** siêu tham số của model được commit (RF 10 cây) **khác** mô tả trong bài (100 cây), và PatternTraces repo = `0.8851` trong khi bài ghi `0.9462` — nên bảng kết quả trong bài vẫn được lắp ghép từ nhiều lần chạy khác nhau.

---

## 9. 🔴 Ba nguồn công bố mô tả ba quy trình khác nhau

| | **Bài báo** (Algorithm 1) | **`trace.sh`** | **PDF** |
|---|---|---|---|
| Nguồn cài | file **local** `pip install /namej` | **tên** → PyPI | **tên** → PyPI |
| Định dạng | lọc chỉ `.zip`/`.tar.gz` | không lọc → **wheel ưu tiên** | không lọc |
| Tự động hoá | SSH, 16 Pi, chọn ngẫu nhiên | 1 máy, 1 gói/lệnh | **thủ công, 2 terminal** |
| Cờ pip | không ghi | `--no-build-isolation --no-cache-dir` | **không cờ nào** |
| Cửa sổ quan sát | **120 giây** + `kill` | opensnoop 10s, còn lại vô hạn, không kill | không nhắc |
| Số lần thử | 1 | 3, cờ khác nhau | không nhắc |
| Tên venv | `venv namej` | `${PKG}_env` | `packageName_env_tr` |
| Công cụ syscall | "eBPF" | **`strace`** | **`strace`** |
| Công cụ TCP | `tcpconnect` | **`tcpstates`** | không nhắc |

> 🎯 **Kết luận:** không nguồn nào là harness thật đã chạy 14,271 gói. **Harness production không được công bố.**
> ⇒ Không thể "tái lập đúng y repo" vì repo tự mâu thuẫn. Phải chọn **bám bài báo**, dùng repo để lấp chỗ bài im lặng.

---

## 10. ⚠️ Ba rủi ro phương pháp luận

### 10.1 🚨 Confound wheel / sdist — nghiêm trọng nhất

`pip install <tên>` từ PyPI **ưu tiên wheel** nếu có:
- **Gói lành phổ biến** → gần như luôn có `.whl` → pip chỉ giải nén, **KHÔNG chạy code nào**
- **Gói độc** → hầu như chỉ có sdist (mã độc cần `setup.py` chạy mới kích hoạt) → **chạy `setup.py`** → hàng chục nghìn syscall

→ Model có thể đang học **"wheel hay sdist"** thay vì **"lành hay độc"**.

**Bằng chứng ủng hộ nghi ngờ (Table II):**

| Kết cục | Độc | Lành |
|---|---|---|
| Thiếu file setup | 161 | **0** |
| Treo máy / chờ vô hạn / tắt máy | 24 | **0** |

**Bằng chứng ngược:** phân phối trong `Features.png` cho thấy **benign CAO HƠN malicious** ở hầu hết feature truy cập thư mục (`Home`, `Sys`, `Etc`, `Other`, `Remote_IPs`, `Local_Port`, `Remote_Port`). Nếu benign toàn wheel thì phải ngược lại.

> 🎯 **Phép kiểm chứng số 2 — chạy TRƯỚC khi train:** grep trong `*_install_log.txt` của gói lành, đếm `Downloading .*\.whl` so với `Building wheel for` / `Running setup.py`. Kết quả quyết định toàn bộ độ tin cậy của tập train.

### 10.2 🚨 Rò rỉ nhãn trong `Preprocessing-0`

Cell 04 lấy `dt = data.iloc[:, :188]` — **bao gồm cả `Filename` và `Package_Name`**. Cell 06 `factorize` chúng thành 0, 1, 2, …, 14270. Sau chuẩn hoá:

```
Filename   Package_Name   Unique System Calls List   ...   target
0.00000    0.00000        0.000000                         0
0.00007    0.00007        0.000144                         0
0.00014    0.00014        0.000289                         0
0.00021    0.00021        0.000433                         0
0.00028    0.00028        0.000578                         0
```

Đây là **chỉ số dòng được chuẩn hoá**. Nếu CSV sắp xếp benign trước / malicious sau (tên gói mẫu `1337x, 3-py, 3m, aadhaar…` xếp alphabet và đều `Level=0` → rất có khả năng), thì `Filename` một mình đã dự đoán được nhãn gần như hoàn hảo.

→ **Tuyệt đối không tái sử dụng `Preprocessing-0` làm khuôn mẫu.** Khi dựng lại phải **drop `Filename` + `Package_Name`** trước khi train, và **shuffle dữ liệu**.

### 10.3 Gói độc đã bị gỡ khỏi PyPI thì cài kiểu gì?

Hai nguồn độc lập (`.sh` và PDF) đều xác nhận cài **theo tên từ PyPI**. Nhưng tiêu chí xác thực của bài là *"confirmed their absence from PyPI"* — tức gói đã bị gỡ.

| Giả thuyết | Đánh giá |
|---|---|
| Thu trace **trước khi** PyPI gỡ gói | Trái với chính tiêu chí xác thực |
| Dùng **index nội bộ / mirror** | Script không có `--index-url`; nhưng Appendix A1 có nhắc `/root/.config/pip/pip.conf` 👀 |
| **Các script công bố không phải harness thật** | ✅ khả năng cao nhất |

---

## 11. Những gì repo KHÔNG có

| Thiếu | Hệ quả |
|---|---|
| **Code chuyển log thô → CSV đặc trưng** | Khâu quan trọng nhất **không tồn tại**. Đây chính là thứ phải tự dựng |
| **Code train 6 model** | Chỉ có `.pkl` + CSV kết quả |
| `CombinedBenignMaliciousDataset.csv` | Đường dẫn gốc `D:/Final Version/**Step 14** CombinedTraces/` → có **≥14 bước xử lý** trước đó, không bước nào được công bố |
| `trace_statistics_with_advanced_patterns.csv` | Input của Preprocessing-1 |
| **Thư mục SystemCallTraces** trong Feature Selection | Chỉ có 5/6 nhóm |
| **56 chuỗi pattern** | Không có ở bất kỳ đâu — nhưng **tự dẫn xuất được** (§5.4) |
| **Harness production** | Phân tán SSH 16 Pi, bộ đếm 120s, logic dọn dẹp |

---

## 12. Bảng gap cập nhật G1–G19

🔴 còn trống · 🟡 suy ra được · 🟢 đã giải

| # | Gap | Trước repo | **Sau repo** |
|---|---|---|---|
| **G1** | Danh sách feature | 🔴 | 🟢 **35/36 tên** (§6); biết dataset gốc 189 cột |
| **G2** | n trong n-gram | 🔴 | 🟢 **n = 3** |
| **G3** | Cách tính Pattern | 🔴 | 🟢 chuỗi text → `LabelEncoder` (notebook) / bag-of-n-grams (pipeline thật) |
| **G4** | 56 chuỗi pattern | 🔴 | 🟢 **tự sinh từ dữ liệu**, không cần xin (§5.4) |
| **G5** | `State_Transition` mã hoá thế nào | 🔴 | 🟡 nguồn là `tcpstates-bpfcc` (`OLDSTATE`/`NEWSTATE`); tên cột chưa rõ |
| **G6** | Ngưỡng similarity | 🔴 | 🔴 — có 4 file log 4.7–7.9 MB chưa đọc |
| **G7** | Ngưỡng VirusTotal | 🔴 | 🔴 — có 2 file log chưa đọc |
| **G8** | sdist vs wheel | 🟢 (theo bài) | 🔴 **MỞ LẠI** — repo cài theo tên → wheel ưu tiên (§10.1) |
| **G9** | Công cụ syscall | 🔴 | 🟢 **`strace -f -ff -s 4096 -t -v -p`** |
| **G10** | weighted hay macro | 🟡 | 🟡 không đổi |
| **G11** | Quy ước nhãn | 🟡 | 🟢 **`Level`: 0 = benign** |
| **G12** | Seed | 🔴 | 🟡 notebook `3033`; DT/GB/SVM `42`; **RF `None`** |
| **G13** | Phiên bản pip | 🟢 (suy ra 24.0) | 🟡 **giảm độ tin** — PDF và `.sh` ghi cờ khác nhau |
| **G14** | Build isolation | 🟢 (suy ra BẬT) | 🔴 **MỞ LẠI** — `.sh` ghi `--no-build-isolation` (TẮT), PDF không ghi gì |
| **G15** | Cache pip | 🔴 | 🔴 — `.sh` ghi `--no-cache-dir`, PDF không ghi gì |
| **G16** | Phiên bản Python | 🟡 | 🟡 không đổi (vẫn suy ra 3.12 từ `/usr/lib/python3.12`) |
| **G17** | Lọc trace | 🔴 | 🟢 strace lọc theo `python/python3/pip/pip3`; 3 probe eBPF **toàn hệ thống** |
| **G18** | File gói độc | 🔴 | 🟢 **không còn chặn** — đã có log thô của tác giả |
| **G19** | Quy tắc phân loại thư mục | 🔴 | 🟡 biết là 7 nhóm `Root/Temp/Home/User/Sys/Etc/Other`; quy tắc khớp tiền tố vẫn phải tự định nghĩa |

**Gap mới phát sinh:**

| # | Gap mới |
|---|---|
| **G20** | Cửa sổ quan sát thật là bao lâu? Không nguồn nào ghi 120s trong code. `opensnoop` chỉ có **10 giây** |
| **G21** | Nhánh retry trong `.sh` có thực sự chạy không? (lỗi `PIPESTATUS` — §2.4 #6) |
| **G22** | Gói độc đã bị gỡ khỏi PyPI thì cài bằng cách nào? (§10.3) |

---

## 13. Đặc tả harness tự dựng

### 13.1 Kiến trúc extractor

**4 parser độc lập → 4 bảng → join theo `Package_Name`** (bắt chước đúng cách tác giả làm, suy ra từ 3 quy ước đặt tên cột).

| Nguồn log | Lệnh sinh ra | Feature cần tính |
|---|---|---|
| `<pkg>_strace_output_<pid>.<pid>` | `strace -f -ff -s 4096 -t -v` | `Total/Unique System Calls` + `List` · `Total/Unique Errors` + `List` · 13 nhóm × 3 cột · `Average System Calls per Line` · đếm từng syscall · đếm từng mã lỗi · **Pattern 1-5** (top-5 3-gram) · **Advanced Pattern 1-5** |
| `<pkg>_opensnoop_trace.txt` | `opensnoop-bpfcc` | `Root/Temp/Home/User/Sys/Etc/Other` (khớp tiền tố đường dẫn) · `Total_Entries` · `Unique_C-COMM_Count` · `Python_Related_Count` |
| `<pkg>_tcptraces.txt` | `tcpstates-bpfcc` | `Unique_LADDR/RADDR/LPORT/RPORT_Count` · `State_Transition` |
| `<pkg>_filetop_trace.txt` | `filetop-bpfcc 5` | `Read/Write_Processes` · `Total_Reads/Writes` · `Total_Read/Write_Data_Transfer` · `Read/Write_Data_Transfer_Processes` · `File_Access_Processes` |
| `<pkg>_install_log.txt` | `pip install ... \| tee` | `Total/Direct/Indirect_Dependencies` + `*_Dependency_Count` + trạng thái cài |

**Nguyên tắc:** sinh ra **tập cha (~189 cột)** rồi mới chọn xuống 36 → giữ được khả năng chạy cả hai hướng để so sánh.

### 13.2 Những chỗ phải SỬA so với repo

```bash
# ❌ REPO                              # ✅ BẢN SỬA
pip install "$PACKAGE_NAME"            pip install "$ARCHIVE_PATH" --no-binary :all:
opensnoop-bpfcc -d 10                  opensnoop-bpfcc -d 120
filetop-bpfcc 5 &                      timeout 120 filetop-bpfcc 5 &
tcpstates-bpfcc &                      timeout 120 tcpstates-bpfcc &
(không có kill)                        trap 'kill $(jobs -p)' EXIT INT TERM
if ! pip ... | tee ...                 rc=${PIPESTATUS[0]}
```

| # | Sửa gì | Vì sao |
|---|---|---|
| **1** | **Cài từ file archive local**; tách `ARCHIVE_PATH` khỏi `PACKAGE_NAME` (dùng đặt tên file output) | Giải quyết triệt để chuyện gói độc đã bị gỡ (**G22**) |
| **2** | **Ép sdist cho cả hai lớp** — lọc đầu vào chỉ `.tar.gz`/`.zip`, hoặc `--no-binary :all:` | **Sửa lỗi quan trọng nhất** — triệt tiêu confound wheel/sdist (**G8**) |
| **3** | **Cửa sổ 120 giây cố định** cho cả 4 luồng + `trap` dọn dẹp + `timeout` bọc `pip install` | Đúng như bài mô tả; chặn được ca "chờ vô hạn"/"treo máy" (**G20**) |
| **4** | **Cờ cố định mọi lần thử**; retry tối đa 3 **CHỈ với lỗi hạ tầng**; teardown toàn bộ giữa các lần; ghi `attempt` + `status` vào manifest | Retry mù sẽ **xoá mất tín hiệu nhãn** của Table II |
| **5** | ⚠️ **GIỮ NGUYÊN kiểu attach** của strace (qua `pgrep`) nếu train trên log tác giả | Đổi sang launch sẽ thêm toàn bộ syscall khởi động pip → lệch phân phối so với tập train |

### 13.3 Phân loại lỗi để quyết định retry

| Loại | Dấu hiệu trong log | Xử lý |
|---|---|---|
| 🔄 **Transient** | `ConnectionError`, `ReadTimeoutError`, `Connection broken`, `Temporary failure in name resolution`, HTTP 5xx | **Thử lại**, cùng cờ, môi trường mới |
| 📌 **Deterministic** | `No matching distribution found`, `error: subprocess-exited-with-error`, `FileNotFoundError: setup.py`, `ModuleNotFoundError` | **KHÔNG thử lại** — ghi nhận làm kết cục |
| ⏱ **Timeout** | `timeout 120` kết thúc tiến trình (exit 124) | **KHÔNG thử lại** — đây chính là "treo máy"/"chờ vô hạn" |

```bash
MAX_RETRY=3
PIP_FLAGS="--no-binary :all: --no-build-isolation --no-cache-dir"   # CỐ ĐỊNH mọi lần

for attempt in $(seq 1 $MAX_RETRY); do
    full_teardown        # venv + 4 file trace + Trace_Outputs/ + PIP_CACHE_DIR
    setup_fresh_env
    start_probes_120s
    timeout 120 "${VENV}/bin/pip" install "$ARCHIVE_PATH" $PIP_FLAGS 2>&1 | tee "$log"
    rc=${PIPESTATUS[0]}
    stop_probes

    [ $rc -eq 0 ]   && { status=success; break; }
    [ $rc -eq 124 ] && { status=timeout; break; }
    if grep -qE 'ConnectionError|ReadTimeoutError|Connection broken|Temporary failure' "$log"; then
        status=transient_retry; continue
    fi
    status=failed; break
done
echo "$PKG,$attempt,$status" >> run_manifest.csv
```

### 13.4 ⚠️ Vấn đề kiến trúc CPU — quyết định sớm

Log của tác giả thu trên **ARM64** (Raspberry Pi). Máy tái lập là **x86_64**. Tên syscall khác nhau:

```
ARM64 KHÔNG có:  open · fork · vfork · dup2 · pipe · poll · time · alarm · chmod · stat · access · rename
ARM64 dùng thay: openat · clone · dup3 · pipe2 · ppoll · fchmodat · newfstatat · faccessat · renameat
x86_64 có thêm:  arch_prctl (gọi ở MỌI lần exec)
```

Vì `Pattern 1-5` là **chuỗi syscall dạng text**, nếu train trên ARM64 rồi test trên x86_64 thì vocabulary 3-gram **không giao nhau** → 10 feature Pattern thành vô nghĩa → **model hỏng hẳn**, không phải mất vài phần trăm.

| | Phương án cho tập RQ3 | Ưu | Nhược |
|---|---|---|---|
| **1** | Thu trên **ARM64** (Pi thật, hoặc cloud ARM64) | Trung thành tuyệt đối | Cần phần cứng. 270 gói × 150s ≈ **11 giờ** |
| **2** | Thu trên x86_64 + **bảng chuẩn hoá syscall** | Chạy ngay trên máy hiện có | Xấp xỉ, phải tự bảo vệ trong đồ án |
| **3** | **Kiểm tra QUT-DV25 xem có sẵn trace tập RQ3 không** | Nếu có thì xong, không phải thu gì | Chưa biết |
| **4** | Thu lại **toàn bộ** 14k gói trên x86_64 | Hoàn toàn nhất quán | ~4 ngày + phải có file gói |

**Khuyến nghị: kiểm tra phương án 3 trước.** Nếu không có thì chọn phương án 1.

---

## 14. Việc cần làm tiếp

1. **Mở `QUT-DV25_Datasets/QUT-DV_Raw_Datasets`** — xem format 4 loại log thật. Đây là đầu vào trực tiếp của parser, và sẽ lộ ra tên cột `State_Transition` (**G5**)
2. **Chạy phép kiểm chứng wheel/sdist** (§10.1) — grep `*_install_log.txt` của gói lành. **Quyết định độ tin cậy của toàn bộ tập train**
3. **Kiểm tra `PIPESTATUS`** (**G21**) — xem log thật có gói nào chạy quá 1 lần thử không
4. **Kiểm tra tập RQ3** có trong QUT-DV25 không (**§13.4 phương án 3**)
5. Đọc `QUT-DV25/` README + `Run Instructions.pdf` + `Details Overview of QUT-DV25 Datasets.pdf`
6. (Tuỳ chọn) Đọc 6 file `.log` trong Phase (i) để lấp **G6**, **G7**

> 📌 **Nguyên tắc dùng tài liệu này:** giữ nguyên cấu trúc "bài báo nói gì" (file 01) vs "repo thật làm gì" (file 02). Chênh lệch giữa hai cái — đặc biệt §9 (ba quy trình khác nhau) và §8 (168,778 vs 36 feature) — chính là **đóng góp học thuật của đồ án**: chỉ ra rằng tài liệu công bố của DySec không đủ để tái lập.
