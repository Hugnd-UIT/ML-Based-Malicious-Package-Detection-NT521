# Bảng 36 Feature DySec — Đặc tả tái lập

> **Tài liệu này là gì:** bảng ánh xạ đầy đủ 36 feature của bài báo DySec sang **tên cột thật** trong bộ dữ liệu đã xử lý `QUT-DV25_Processed_Datasets`, kèm kiểu dữ liệu và mốc thống kê **đo trực tiếp trên 14,271 dòng**.
> **Đọc kèm:** [01](../2-tai-lap/01-PHAN-TICH-BAI-BAO-DySec.md) · [02](../2-tai-lap/02-PHAN-TICH-REPO-DySec.md) · [03](../2-tai-lap/03-PHAN-TICH-QUT-DV25.md)
> **Ngày lập:** 2026-11-20

---

## MỤC LỤC

- [0. Nguồn dữ liệu](#0-nguồn-dữ-liệu)
- [1. ⚠️ Bảy điều phải biết trước](#1-️-bảy-điều-phải-biết-trước)
- [2. FiletopTraces (5)](#2-filetoptraces--5-feature)
- [3. InstallTraces (3)](#3-installtraces--3-feature)
- [4. OpensnoopTraces (7)](#4-opensnooptraces--7-feature)
- [5. TCPTraces (5)](#5-tcptraces--5-feature)
- [6. SysCallTraces (6)](#6-syscalltraces--6-feature)
- [7. PatternTraces (10)](#7-patterntraces--10-feature)
- [8. Danh sách 36 cột — dùng ngay](#8-danh-sách-36-cột--dùng-ngay)
- [9. 42 cột KHÔNG chọn](#9-42-cột-không-chọn--dùng-cho-ablation)
- [10. Kiểu dữ liệu & pipeline](#10-kiểu-dữ-liệu--pipeline)
- [11. Thiết kế thí nghiệm đề xuất](#11-thiết-kế-thí-nghiệm-đề-xuất)
- [12. Nếu tự thu trace: ánh xạ sang log thô](#12-nếu-tự-thu-trace-ánh-xạ-sang-log-thô)

---

## 0. Nguồn dữ liệu

```
QUT-DV25_Processed_Datasets/
├── QUT-DV25_Filetop_Traces/QUT-DV25_Filetop_Traces.csv      11 cột ·  9 feature
├── QUT-DV25_Install_Traces/QUT-DV25_Install_Traces.csv       8 cột ·  6 feature
├── QUT-DV25_Opensnoop_Traces/QUT-DV25_Opensnoop_Traces.csv  14 cột · 12 feature
├── QUT-DV25_TCP_Traces/QUT-DV25_TCP_Traces.csv              10 cột ·  8 feature
├── QUT-DV25_Pattern_Traces/QUT-DV25_Pattern_Traces.csv      12 cột · 10 feature
└── QUT-DV25_SysCall_Traces/QUT-DV25_SysCall_Traces.csv      35 cột · 33 feature
```

| | |
|---|---|
| **Số dòng mỗi file** | 14,271 |
| **Nhãn** | `Level` — `1` = malicious (7,127) · `0` = benign (7,144) |
| **Khoá ghép** | `Package_Name` (có trong cả 6 file) |
| **Tổng feature thô** | 78 → chọn ra **36** theo bài báo |

> ✅ 5/6 nhóm khớp **chính xác** số Candidate Features trong Table III của bài (9 · 6 · 12 · 8 · 10). Riêng SysCall có 33 cột trong khi bài ghi CF = 17.

---

## 1. ⚠️ Bảy điều phải biết trước

**① `Package_Name` tự nó đã lộ nhãn 99.97%**

| | Có đuôi `.tar.gz`/`.zip` |
|---|---|
| Malicious | 7,125 / 7,127 |
| Benign | **0** / 7,144 |

Gói độc cài từ **file local**, gói lành cài theo **tên từ PyPI**.
→ **BẮT BUỘC `drop(columns=['Package_Name'])` trước khi train.**

**② Tên cột có lỗi đánh máy:** `Total_ File_Descriptor` — **có dấu cách sau dấu gạch dưới**. Dùng `df.columns.str.strip()` hoặc trích dẫn chính xác.

**③ 3 feature Filetop đo chính thiết bị đo.** Giá trị thật của `Read_Processes`:
```
opensnoop-bpfcc, filetop-bpfcc, tcpstates-bpfcc, pgrep, gnome-system-mo
```
Đó là các công cụ trace, vòng lặp `pgrep` của `monitor.sh`, và **GNOME System Monitor**. `pip` hầu như không xuất hiện.

**④ Nhóm TCP + Install nhiễm nặng bởi artifact ①.** Gói lành phải tải từ mạng, gói độc cài từ đĩa → chênh lệch network/dependency là **nhân tạo**.

**⑤ Môi trường hai lớp khác nhau:** malicious chạy `python3.8` + user `TruNETS-QUT`; benign chạy `python3.12` + user `Tanzir`. Phân tách 100%, ảnh hưởng Opensnoop + Pattern + SysCall.

**⑥ Thống kê trong README của tác giả KHÔNG khớp dữ liệu công bố** ở nhiều cột (có cột đảo chiều benign/malicious). Mốc trong tài liệu này là **đo trực tiếp**, không lấy từ README.

**⑦ Kiến trúc là x86_64** (xác minh qua `arch_prctl`/`access`/`dup2`), không phải ARM64 như bài mô tả. Máy x86_64 hoàn toàn tương thích.

---

## 2. FiletopTraces — 5 feature

**File:** `QUT-DV25_Filetop_Traces.csv` · **9 feature có sẵn, chọn 5**

| # | Tên bài báo | **Cột thật** | Kiểu | mean B | mean M | Ghi chú |
|---|---|---|---|---|---|---|
| 1 | `Read_Processes` | `Read_Processes` | TEXT | 793 giá trị | 658 giá trị | 🔴 **nhiễm thiết bị đo** |
| 2 | `Write_Processes` | `Write_Processes` | TEXT | 1,060 | 887 | 🔴 **nhiễm** |
| 3 | `Read_Data_Transfer` | `Total_Read_Data_Transfer` | SỐ | 185,999,220 | 185,651,601 | ⚠️ gần như **không phân biệt** |
| 4 | `Write_Data_Transfer` | `Total_Write_Data_Transfer` | SỐ | 1,727,393 | 503,123 | ✅ phân biệt tốt |
| 5 | `File_Access_Processes` | `File_Access_Processes` | TEXT | 1,660 | 1,522 | 🔴 **nhiễm** |

**4 cột còn lại (không thuộc 36):** `Total_Reads`, `Total_Writes`, `Read_Data_Transfer_Processes`, `Write_Data_Transfer_Processes`

---

## 3. InstallTraces — 3 feature

**File:** `QUT-DV25_Install_Traces.csv` · **6 feature có sẵn (3 cặp), chọn 3**

| # | Tên bài báo | **Cột thật (khuyến nghị)** | Kiểu | mean B | mean M | Biến thể |
|---|---|---|---|---|---|---|
| 6 | `Total_Dependencies` | `Total_Dependency_Count` | SỐ | 5.02 | 0.91 | `Total_Dependencies` (TEXT, danh sách) |
| 7 | `Direct_Dependencies` | `Direct_Dependency_Count` | SỐ | 1.84 | 0.00 | `Direct_Dependencies` (TEXT) |
| 8 | `Indirect_Dependencies` | `Indirect_Dependency_Count` | SỐ | 4.15 | 0.75 | `Indirect_Dependencies` (TEXT) |

> 📌 CSV có **cặp đôi** mỗi loại. `*_Count` là số, `*_Dependencies` là **chuỗi danh sách** (`attrs-24.2.0; beautifulsoup4-4.12.3; ...`).
> Bài báo dùng tên không hậu tố nhưng ví dụ trong Appendix A1 (`2 (attrs-24.2.0; beautifulsoup4-0.1)`) là dạng chuỗi.
> **Khuyến nghị dùng `*_Count`** cho model cổ điển; dùng `*_Dependencies` nếu chạy nhánh n-gram.
>
> 🔴 **Nhiễm nặng:** `Direct_Dependency_Count` của malicious = **0.00** — vì cài từ file local nên pip không giải phụ thuộc. Đây là artifact, không phải hành vi.

---

## 4. OpensnoopTraces — 7 feature

**File:** `QUT-DV25_Opensnoop_Traces.csv` · **12 feature có sẵn, chọn 7** — tất cả đều là SỐ

| # | Tên bài báo | **Cột thật** | mean B | mean M | Chiều |
|---|---|---|---|---|---|
| 9 | `Root_DIR_Access` | `Root_DIR_Installation` | 137.07 | 388.09 | M cao hơn 2.8× |
| 10 | `Temp_DIR_Access` | `Temporary_DIR_Installation` | 138.88 | 110.16 | B hơi cao |
| 11 | `Home_DIR_Access` | `Home_DIR_Installation` | 884.80 | 2,913.52 | M cao hơn 3.3× |
| 12 | `User_DIR_Access` | `User_Access` | 990.96 | 2,463.36 | M cao hơn 2.5× |
| 13 | `Sys_DIR_Access` | `Sys_Access` | 742.00 | 723.81 | ⚠️ gần như bằng nhau |
| 14 | `Etc_DIR_Access` | `Etc_DIR_Installation` | 302.95 | 858.46 | M cao hơn 2.8× |
| 15 | `Other_DIR_Access` | `Other_DIR_Installation` | 17,776.74 | 34,958.69 | M cao hơn 2.0× |

**5 cột còn lại (không thuộc 36):** `Total_Paths`, `Total_Error`, `Total_ File_Descriptor`, `Python_Related_Keywords`, `Install_Package_Keywords`

> ⚠️ `Home_DIR_Installation` và `User_Access` chịu ảnh hưởng trực tiếp từ **artifact ⑤** (python3.8 vs 3.12, hai user khác nhau). Chênh lệch 2.5–3.3× có thể phần lớn là nhân tạo.

---

## 5. TCPTraces — 5 feature

**File:** `QUT-DV25_TCP_Traces.csv` · **8 feature có sẵn, chọn 5**

| # | Tên bài báo | **Cột thật** | Kiểu | mean B | mean M |
|---|---|---|---|---|---|
| 16 | `State_Transition` | `State_Transition` | TEXT | 6,734 giá trị | 6,282 giá trị |
| 17 | `Local_IPs_Access` | `Local_IP_Address_Access` | SỐ | 2.20 | 2.39 |
| 18 | `Remote_IPs_Access` | `Remote_IP_Address_Access` | SỐ | 103.34 | 39.67 |
| 19 | `Local_Port_Access` | `Local_Port_Access` | SỐ | 213.08 | 133.37 |
| 20 | `Remote_Port_Access` | `Remote_Port_Access` | SỐ | 23.48 | 11.72 |

**3 cột còn lại:** `Total_Entries`, `Unique_C-COMM`, `Python_Related_Process`

**Dạng `State_Transition`** — chuỗi biểu diễn dict:
```
"{'FIN_WAIT1 -> ->': 188, 'SYN_SENT -> ->': 187, 'FIN_WAIT2 -> ->': 181,
  'CLOSE -> ->': 164, 'ESTABLISHED -> ->': 162, '443 -> ESTABLISHED': 30, ...}"
```
> ⚠️ Parser gốc có lỗi: `-> ->` thiếu trạng thái đích, và có mục `'443 -> ESTABLISHED'` lẫn số cổng vào. Giữ nguyên nếu dùng nhánh n-gram; nếu muốn dùng dạng số, nên tự dẫn xuất lại từ log thô.
>
> 🔴 **Cả 5 feature nhóm này nhiễm nặng nhất.** Benign cao hơn malicious 2–3× ở mọi chỉ số mạng — vì benign phải **tải gói từ PyPI**, còn malicious cài từ file local.

---

## 6. SysCallTraces — 6 feature

**File:** `QUT-DV25_SysCall_Traces.csv` · **33 feature có sẵn, chọn 6** — tất cả đều là SỐ

Cấu trúc file: `Total_System_Calls`, `Unique_System_Calls`, `Unique_System_Calls_List`, rồi **10 nhóm** × 3 cột (`X_Operations`, `Unique_X_Operations`, `Unique_X_Operations_List`).

**10 nhóm:** File · Memory · Network · Process_Management · IO · Time · IPC · Filesystem · Security · Miscellaneous

| # | Tên bài báo | **Cột thật (khuyến nghị)** | mean B | mean M | Biến thể |
|---|---|---|---|---|---|
| 21 | `IO_Operations` | `IO_Operations` | 5,249.67 | 794.65 | ✅ khớp README tuyệt đối |
| 22 | `File_Operations` | `File_Operations` | 31,874.00 | 8,953.35 | `Unique_File_Operations` = **13.11 / 10.49**, khớp README chính xác |
| 23 | `Network_Operations` | `Network_Operations` | 107.30 | 48.92 | ✅ khớp README tuyệt đối |
| 24 | `Time_Operations` | `Time_Operations` | 4,094.03 | 280.24 | `Unique_Time_Operations` = 0.25 / 0.05 |
| 25 | `Security_Operations` | `Security_Operations` | 76.33 | 5.32 | `Unique_Security_Operations` = 0.36 / 0.37 (**không phân biệt**) |
| 26 | `Process_Operations` | `Process_Management_Operations` | 91.27 | 37.73 | ✅ khớp README tuyệt đối |

> **Vì sao chọn `X_Operations` (bản đếm tổng) cho cả 6:**
> - 3 cột (`IO`, `Network`, `Process_Management`) khớp README **tuyệt đối** ở dạng đếm tổng
> - `Unique_Security_Operations` gần như **không có khả năng phân biệt** (0.36 vs 0.37), trong khi `Security_Operations` phân biệt rõ (76.33 vs 5.32)
> - Nhất quán nội bộ quan trọng hơn khớp một bảng có lỗi
>
> ⚠️ **Lưu ý ngoại lệ:** `Unique_File_Operations` khớp README **chính xác 4 chữ số** (13.11 / 10.49). Nếu mục tiêu là tái tạo đúng bảng của bài, dùng `Unique_File_Operations` cho #22. **Ghi rõ lựa chọn nào trong báo cáo.**

**🎁 Bonus — `Unique_*_Operations_List` cho biết bảng phân nhóm syscall THẬT của tác giả:**
```
Unique_File_Operations_List:     newfstatat, mkdir, fstat, write, unlink, read,
                                 rmdir, chmod, lseek, close, rename, openat
Unique_Security_Operations_List: geteuid
```
→ Gộp các cột `_List` trên 14,271 dòng là dựng lại được **toàn bộ bảng phân nhóm 10 category**. Đây là thứ cần cho extractor ở phần RQ3.
→ **KHÔNG dùng danh sách syscall trong Appendix A1** — 17/39 mục trong đó chưa từng xuất hiện trong log thật.

---

## 7. PatternTraces — 10 feature

**File:** `QUT-DV25_Pattern_Traces.csv` · **10 feature, lấy hết** — tất cả đều là TEXT

| # | Tên bài báo | **Cột thật** | Dạng | distinct B | distinct M |
|---|---|---|---|---|---|
| 27 | `Pattern_1` | `Pattern_1` | 3-gram | 20 | 38 |
| 28 | `Pattern_2` | `Pattern_2` | 3-gram | 30 | 48 |
| 29 | `Pattern_3` | `Pattern_3` | 3-gram | 36 | 59 |
| 30 | `Pattern_4` | `Pattern_4` | 3-gram | 49 | 68 |
| 31 | `Pattern_5` | `Pattern_5` | 3-gram | 58 | 75 |
| 32 | `Pattern_6` | `Pattern_6` | 3-gram + lỗi + fd | 23 | 40 |
| 33 | `Pattern_7` | `Pattern_7` | 3-gram + lỗi + fd | 41 | 59 |
| 34 | `Pattern_8` | `Pattern_8` | 3-gram + lỗi + fd | 57 | 78 |
| 35 | `Pattern_9` | `Pattern_9` | 3-gram + lỗi + fd | 80 | 91 |
| 36 | `Pattern_10` | `Pattern_10` | 3-gram + lỗi + fd | 96 | 100 |

**Dạng giá trị:**
```
Pattern_1 .. Pattern_5 :  newfstatat -> newfstatat -> newfstatat
Pattern_6 .. Pattern_10:  newfstatat -> newfstatat -> newfstatat -> no-error -> no-fd
                          fstat -> ioctl -> lseek -> no-error -> no-fd
```

**Quy tắc sinh (đã kiểm chứng thực nghiệm):**
- `Pattern_1..5` = **top-5 chuỗi 3 syscall liên tiếp**, cửa sổ trượt bước 1, xếp theo tần suất giảm dần
  ✅ Đã xác minh **khớp 5/5 đúng thứ tự** trên gói `1337x` khi tự tính từ log thô
- `Pattern_6..10` = top-5 của `3-gram + <trạng thái lỗi> + <trạng thái fd>`
  ⚠️ Quy tắc chính xác **chưa khôi phục được** (đã thử 7 biến thể). Hai ràng buộc đã biết:
  - `ioctl` trả `-1 ENOTTY` vẫn được ghi `no-error` → bộ bắt lỗi **chọn lọc**, không bắt mọi errno
  - `fd-state` là **nhãn ngữ nghĩa** (`no-fd`, `file-fd`, `pipe-fd`, `stdout`, `fd=1`) → cần parser **có trạng thái**, theo dõi vòng đời fd

> 📌 Số giá trị phân biệt thực tế (20–100 mỗi cột) **cao hơn nhiều** so với bảng trong README của tác giả (1–9 mỗi cột). Dùng số đo trực tiếp ở trên.

---

## 8. Danh sách 36 cột — dùng ngay

```python
FEATURES = {
    'Filetop': [
        'Read_Processes', 'Write_Processes',
        'Total_Read_Data_Transfer', 'Total_Write_Data_Transfer',
        'File_Access_Processes',
    ],
    'Install': [
        'Total_Dependency_Count', 'Direct_Dependency_Count', 'Indirect_Dependency_Count',
    ],
    'Opensnoop': [
        'Root_DIR_Installation', 'Temporary_DIR_Installation', 'Home_DIR_Installation',
        'User_Access', 'Sys_Access', 'Etc_DIR_Installation', 'Other_DIR_Installation',
    ],
    'TCP': [
        'State_Transition', 'Local_IP_Address_Access', 'Remote_IP_Address_Access',
        'Local_Port_Access', 'Remote_Port_Access',
    ],
    'SysCall': [
        'IO_Operations', 'File_Operations', 'Network_Operations',
        'Time_Operations', 'Security_Operations', 'Process_Management_Operations',
    ],
    'Pattern': ['Pattern_%d' % i for i in range(1, 11)],
}
# tổng: 5 + 3 + 7 + 5 + 6 + 10 = 36

KEY   = 'Package_Name'   # khoá ghép — PHẢI DROP trước khi train
LABEL = 'Level'          # 1 = malicious, 0 = benign
```

**Quy trình ghép:**
```
đọc 6 CSV → strip khoảng trắng tên cột → merge theo Package_Name (inner)
→ chọn 36 cột + Level → drop Package_Name → shuffle → chia 70/15/15 stratify
```

---

## 9. 42 cột KHÔNG chọn — dùng cho ablation

| Nhóm | Cột bị loại |
|---|---|
| Filetop (4) | `Total_Reads`, `Total_Writes`, `Read_Data_Transfer_Processes`, `Write_Data_Transfer_Processes` |
| Install (3) | `Total_Dependencies`, `Direct_Dependencies`, `Indirect_Dependencies` *(bản chuỗi)* |
| Opensnoop (5) | `Total_Paths`, `Total_Error`, `Total_ File_Descriptor`, `Python_Related_Keywords`, `Install_Package_Keywords` |
| TCP (3) | `Total_Entries`, `Unique_C-COMM`, `Python_Related_Process` |
| SysCall (27) | `Total_System_Calls`, `Unique_System_Calls`, `Unique_System_Calls_List`, và 4 nhóm chưa dùng (`Memory`, `IPC`, `Filesystem`, `Miscellaneous`) × 3 cột, cùng các `Unique_*` / `_List` của 6 nhóm đã chọn |

> 💡 **`Unique_System_Calls`** (45.65 B / 35.04 M) và **`Total_System_Calls`** (42,386 B / 10,615 M) phân biệt rất mạnh nhưng **không nằm trong 36**. Đáng thử ở thí nghiệm mở rộng.

---

## 10. Kiểu dữ liệu & pipeline

| Kiểu | SL | Gồm |
|---|---|---|
| **SỐ** | **22** | Filetop 2 · Install 3 · Opensnoop 7 · TCP 4 · SysCall 6 |
| **TEXT** | **14** | Filetop 3 (danh sách tiến trình) · TCP 1 (`State_Transition`) · Pattern 10 |

> README của tác giả ghi 11 số / 25 text — không khớp phép đo trực tiếp (22/14). Dùng số đo ở trên.

**Pipeline xử lý — chỉ có MỘT, đã xác minh:**

```
36 cột
  ├─ 22 cột SỐ  ─────────────────────────────┐
  │                                           ├─→ hstack → StandardScaler(with_mean=False) → RF
  └─ 14 cột TEXT → nối bằng dấu cách          │
                 → CountVectorizer(2,3) ──────┘
                   (~168,756 chiều)
```

**Bằng chứng:** số 2-gram + 3-gram **từ** phân biệt trên 10 cột `Pattern_*` = **1,473**, khớp tuyệt đối `n_features_in_` của model PatternTraces.

⇒ "36 features" = **36 CỘT đầu vào**; `168,778` = **số chiều sau vector hoá**. Không phải hai pipeline khác nhau.

| Bước | Giá trị đã xác minh từ code repo |
|---|---|
| Vector hoá text | `CountVectorizer(ngram_range=(2,3))` trên chuỗi gộp |
| Chuẩn hoá | `StandardScaler(with_mean=False)` (bài ghi Min-Max) |
| Chia | 70/15/15, `random_state=42`, stratify, **không CV** (bài ghi 5-fold) |
| RF | `n_estimators=10, max_depth=10` (bài ghi 100 / 8) |

> Khi tái lập, chạy **hai cấu hình siêu tham số**: theo bài (100/8) và theo repo (10/10), rồi so sánh. Đó mới là "hai nhánh" thật — khác nhau ở **siêu tham số**, không ở kiến trúc pipeline.

---

## 11. Thiết kế thí nghiệm đề xuất

| # | Thí nghiệm | Mục đích |
|---|---|---|
| **E0** | 36 feature đầy đủ, siêu tham số **theo bài** (RF 100/8) | **Tái lập cơ sở** — đối chiếu với 95.99% của bài |
| **E1** | E0 nhưng **bỏ nhóm TCP (5) + Install (3)** → 28 feature | Đo mức đóng góp của artifact "cài local vs tải PyPI" |
| **E2** | E1 nhưng **bỏ thêm 3 cột Filetop dạng TEXT** → 25 feature | Loại nhiễu từ thiết bị đo (`*-bpfcc`, `pgrep`, `gnome-system-mo`) |
| **E3** | Chỉ **`Package_Name.endswith('.tar.gz')`** làm feature duy nhất | **Chứng minh confound** — kết quả đã chạy: test 1,0000 (RF/DT; `src/results/results.csv`) |
| **E4** | 36 feature, siêu tham số **theo repo** (RF 10/10, `random_state=42`) | Tái lập con số đã công bố trong `.pkl` |

> 🎯 **E3 là thí nghiệm có giá trị học thuật cao nhất.** Nếu một feature tầm thường đạt 99.97% trong khi mô hình 36 feature đạt ~96%, thì toàn bộ kết quả của bài báo cần được đặt lại câu hỏi. Đó là đóng góp thật của đồ án.
>
> Chênh lệch **E0 − E2** định lượng được phần accuracy đến từ nhiễu phương pháp thay vì hành vi độc hại.

---

## 12. Nếu tự thu trace: ánh xạ sang log thô

Cần cho **RQ3** (chấm gói chưa từng thấy). Bộ log mẫu 200 gói dùng làm chuẩn kiểm chứng.

| Nhóm | File log | Lệnh sinh ra | Ghi chú parser |
|---|---|---|---|
| Filetop | `<pkg>_filetop_trace.txt` | `filetop-bpfcc 5` | strip ANSI `[H[2J[3J`; cột `TID COMM READS WRITES R_Kb W_Kb T FILE`; **lọc `*-bpfcc`, `pgrep`, tiến trình GUI** |
| Install | `<pkg>_install_log.txt` | `pip install ... \| tee` | `Collecting X` không có `(from ...)` = direct |
| Opensnoop | `<pkg>_opensnoop_trace.txt` | `opensnoop-bpfcc -d 10` | cột `PID COMM FD ERR PATH`; **dòng đầu dính header**; đếm theo tiền tố đường dẫn |
| TCP | `<pkg>_tcptraces.txt` | `tcpstates-bpfcc` | cột `SKADDR C-PID C-COMM LADDR LPORT RADDR RPORT OLDSTATE -> NEWSTATE MS` |
| SysCall + Pattern | `<pkg>/strace_output_<pid>.<tid>` | `strace -f -ff -s 4096 -t -v` | `HH:MM:SS syscall(args) = ret [ERRNO]`; dòng `--- SIGxxx ---` riêng |

**Mốc kiểm chứng extractor** (đã xác minh trên gói `1337x`):

| # | Phép kiểm | Kỳ vọng | Trạng thái |
|---|---|---|---|
| 1 | `Total_System_Calls` của `1337x` | **28,644** | ✅ đã khớp |
| 2 | Top-5 3-gram của `1337x` | `newfstatat×3` · `newfstatat→openat→fstat` · `lseek×3` · `fstat→ioctl→lseek` · `openat→fstat→ioctl` | ✅ đã khớp 5/5 đúng thứ tự |
| 3 | Mean `Security_Operations` | 76.33 (B) / 5.32 (M) | chưa kiểm |
| 4 | Mean `IO_Operations` | 5,249.67 / 794.65 | chưa kiểm |
| 5 | Mean `Direct_Dependency_Count` | 1.84 / 0.00 | chưa kiểm |

**Bốn thứ phải chốt khi tự thu trace** (để không tái tạo lại artifact của tác giả):

| # | Hạng mục | Quy định |
|---|---|---|
| 1 | Nguồn cài | **cả hai lớp** đều `pip install ./<pkg>.tar.gz` từ file local |
| 2 | Định dạng | **cả hai lớp** đều sdist (`--no-binary :all:`), lọc `packagetype == 'sdist'` khi tải gói lành |
| 3 | Python | **một** phiên bản duy nhất (đề xuất 3.12), **một** tài khoản duy nhất |
| 4 | Môi trường | Ubuntu **Server** (không GUI), lọc trace theo cgroup/cây tiến trình, cửa sổ **120 giây** cố định cho cả 4 luồng |

**Nguồn gói:**
- Độc: archive `pypi_malregistry` (`.tar.gz`, cấu trúc `<tên>/<phiên bản>.tar.gz`)
- Lành: PyPI JSON API, lọc `packagetype == 'sdist'`, ưu tiên `.zip` rồi `.tar.gz`
- Danh sách đầy đủ 14,271 gói + phiên bản: `DySec/.../Combined Dataset.xlsx` (4 cột × 7,144 dòng)

---

> 📌 **Trạng thái:** 36/36 feature đã ánh xạ xong sang cột thật, có mốc thống kê đo trực tiếp. Đủ để bắt đầu train ngay mà không cần viết extractor.
> Extractor chỉ cần cho RQ3, và có sẵn bộ log mẫu 200 gói + 2 mốc đã xác minh để kiểm chứng.
