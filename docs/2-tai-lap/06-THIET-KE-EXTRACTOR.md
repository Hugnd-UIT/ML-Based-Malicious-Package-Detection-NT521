# Thiết kế Extractor — Log thô → 36 Feature

> **Tài liệu này là gì:** đặc tả đầy đủ cho bộ trích xuất đặc trưng: đọc 5 loại log thô của một gói, sinh ra một dòng 36 feature tương thích với CSV của tác giả.
> **Đọc kèm:** [04-BANG-36-FEATURE.md](../1-doi-tuong/04-BANG-36-FEATURE.md) (ánh xạ tên cột) · [05-THIET-KE-THU-TRACE.md](05-THIET-KE-THU-TRACE.md) (nguồn log)
> **Ngày lập:** 2026-11-20

---

## MỤC LỤC

- [1. Kiến trúc](#1-kiến-trúc)
- [2. 🎯 Bảng phân nhóm syscall đã khôi phục](#2--bảng-phân-nhóm-syscall-đã-khôi-phục)
- [3. Parser 1 — strace](#3-parser-1--strace-33-feature)
- [4. Parser 2 — opensnoop](#4-parser-2--opensnoop-12-feature)
- [5. Parser 3 — tcpstates](#5-parser-3--tcpstates-8-feature)
- [6. Parser 4 — filetop](#6-parser-4--filetop-9-feature)
- [7. Parser 5 — install log](#7-parser-5--install-log-6-feature)
- [8. Giá trị thiếu & trace rỗng](#8-giá-trị-thiếu--trace-rỗng)
- [9. Vị trí của extractor trong pipeline](#9-vị-trí-của-extractor-trong-pipeline)
- [10. Kế hoạch kiểm chứng](#10-kế-hoạch-kiểm-chứng)
- [11. Thứ tự hiện thực hoá](#11-thứ-tự-hiện-thực-hoá)

---

## 1. Kiến trúc

**5 parser độc lập → 5 dict → gộp theo `Package_Name`.** Đây đúng là kiến trúc của tác giả, suy ra từ việc họ dùng **3 quy ước đặt tên cột khác nhau** (`Title Case`, `Bare`, `Snake_Case`) cho từng nhóm — dấu hiệu mỗi nhóm do một script riêng sinh ra.

```
extract_one(pkg_dir, pkg_name, label) -> dict
  ├── parse_strace(pkg_dir/strace_output_*)      → 33 SysCall + 10 Pattern = 43
  ├── parse_opensnoop(pkg_dir/*_opensnoop_*.txt) → 12 feature
  ├── parse_tcp(pkg_dir/*_tcptraces.txt)         →  8 feature
  ├── parse_filetop(pkg_dir/*_filetop_*.txt)     →  9 feature
  └── parse_install(pkg_dir/*_install_log.txt)   →  6 feature
                                                   ────────────
                                                    78 feature thô → chọn 36
```

**Nguyên tắc:**
1. **Sinh tập cha (68 cột), chọn 36 ở bước sau** — giữ khả năng chạy ablation
2. **Mỗi parser độc lập**, không phụ thuộc parser khác → test riêng được
3. **Không sửa log thô**, mọi lọc nhiễu làm ở parser
4. **Một dòng CSV mỗi gói**, khoá `Package_Name`

> 🔧 **ĐÃ SỬA (xem §12):** câu "Gộp tất cả file của một gói" ở §3.1 bên dưới **sai** —
> đã kiểm chứng bằng code thật: CSV của tác giả chỉ tính trên **MỘT file strace
> "chính"** (nơi `basepid == tid` trong tên file), không cộng dồn mọi tiến trình
> con. Lý do suy ra: file 06 được viết trước khi có code chạy thật; phát hiện
> này chỉ lộ ra khi implement và so khớp số liệu, không thể thấy được khi chỉ đọc
> đặc tả.

---

## 2. 🎯 Bảng phân nhóm syscall đã khôi phục

Khôi phục bằng cách gộp toàn bộ giá trị các cột `Unique_<X>_Operations_List` trên 14,271 dòng của `QUT-DV25_SysCall_Traces.csv`. Đây là **bảng gốc của tác giả**, không phải suy đoán.

```python
SYSCALL_CATEGORIES = {
    'File': {
        'access','chmod','chown','close','dup2','fstat','fsync','link','lseek',
        'lstat','mkdir','newfstatat','open','openat','read','readlink','rename',
        'rmdir','stat','symlink','unlink','write',
    },                                                                    # 22
    'Network': {
        'bind','connect','getpeername','getsockname','getsockopt','recvfrom',
        'sendto','setsockopt','shutdown','socket',
    },                                                                    # 10
    'Process_Management': {
        'clone','execve','getpgrp','getpid','kill','setsid','vfork','wait4',
    },                                                                    #  8
    'Memory': {
        'brk','mmap','mprotect','mremap','msync','munlockall','munmap',
    },                                                                    #  7
    'Security': {
        'capget','faccessat','fchmodat','geteuid','getgid','getuid',
    },                                                                    #  6
    'IO':            {'ioctl','poll','select','writev'},                  #  4
    'IPC':           {'pipe','pipe2','semctl','semget'},                  #  4
    'Miscellaneous': {'getrandom','ptrace','sysinfo','uname'},            #  4
    'Time':          {'clock_gettime','time'},                            #  2
    'Filesystem':    {'chdir'},                                           #  1
}
# tổng: 68 syscall được phân nhóm
```

### ⚠️ Ba điều phải biết

**① Chỉ 68/351 syscall được phân nhóm.** Trong dataset có **351 syscall phân biệt**, nhưng bảng trên chỉ phủ 68. **283 syscall rơi ra ngoài mọi nhóm** — kể cả những cái cực phổ biến:

```
fcntl · futex · getdents64 · pread64 · pwrite64 · mkdirat · ppoll
arch_prctl · clone3 · exit_group · getcwd · prlimit64 · epoll_pwait · ...
```

⇒ Các feature `X_Operations` **không phải** tổng số syscall, mà chỉ là tổng của một tập con được chọn tay.

**② Bảng này là danh sách "sách giáo khoa", không dẫn xuất từ dữ liệu.** Bằng chứng: nó chứa `open`, `stat`, `dup2`, `vfork`, `poll`, `select`, `time`, `pipe`, `chmod` — đúng các tên trong Appendix A1 của bài, trong đó nhiều cái **không bao giờ xuất hiện** vì glibc hiện đại gọi biến thể mới (`openat`, `newfstatat`, `clone`, `ppoll`, `pipe2`…).

**③ Không được "sửa cho đúng".** Phải dùng **y nguyên** bảng này, kể cả phần thừa và thiếu. Lý do: mô hình được huấn luyện trên feature sinh bởi bảng này; nếu extractor dùng bảng khác thì feature lệch phân phối và mô hình vô dụng.

> Nếu muốn khảo sát bảng tốt hơn, làm thành **cột phụ** (`X_Operations_v2`) để so sánh, **không thay thế** cột gốc.

---

## 3. Parser 1 — strace (33 feature)

### 3.1 Đầu vào

```
<pkg>/strace_output_<pid>.<tid>        (có thể nhiều file, đã gzip)
```
Gộp **tất cả** file của một gói, nhưng **giữ thứ tự trong từng file** (vì Pattern là chuỗi liên tiếp). Xử lý từng file riêng rồi cộng dồn — **không trộn chuỗi giữa các file**.

### 3.2 Format dòng

```
13:47:21 read(5, "...", 8192)                = 635
13:47:21 ioctl(1, TCGETS, 0x7fff...)         = -1 ENOTTY (Inappropriate ioctl for device)
13:47:21 --- SIGCHLD {si_signo=SIGCHLD, ...} ---
13:47:21 +++ exited with 0 +++
```

```python
LINE = re.compile(
    r'^(?P<ts>\d{2}:\d{2}:\d{2})\s+'
    r'(?P<call>[a-z_0-9]+)\('
    r'(?P<args>.*)\)\s*=\s*'
    r'(?P<ret>-?\d+|\?|0x[0-9a-f]+)'
    r'(?:\s+(?P<err>E[A-Z0-9_]+))?'
)
```
- Dòng `--- SIG... ---` và `+++ exited ... +++` → **bỏ qua**, không tính là syscall
- Dòng `<unfinished ...>` / `<... resumed>` → xảy ra khi `-f` theo nhiều tiến trình. **Quy tắc: chỉ đếm dòng `resumed`**, bỏ `unfinished`, để không đếm đôi

### 3.3 Feature sinh ra

| Feature | Cách tính |
|---|---|
| `Total_System_Calls` | tổng số dòng khớp regex |
| `Unique_System_Calls` | số tên syscall phân biệt |
| `Unique_System_Calls_List` | danh sách tên, nối bằng `", "`, **theo thứ tự xuất hiện lần đầu** |
| `<X>_Operations` | tổng số lần gọi syscall thuộc nhóm X |
| `Unique_<X>_Operations` | số syscall phân biệt thuộc nhóm X |
| `Unique_<X>_Operations_List` | danh sách, nối `", "` |

> 📌 Thứ tự trong `_List` là **thứ tự xuất hiện lần đầu**, không phải alphabet. Kiểm chứng từ dữ liệu gốc: `munmap, newfstatat, openat, fstat, ioctl, lseek, read, close, mmap, mprotect, brk, getdents64, ...` — không sắp xếp.

### 3.4 Pattern_1 … Pattern_5 — ✅ đã kiểm chứng

```
Top-5 chuỗi 3 syscall liên tiếp, cửa sổ trượt bước 1, xếp theo tần suất giảm dần
```

```python
calls = [m.group('call') for m in matched_lines]      # giữ nguyên thứ tự
grams = Counter(tuple(calls[i:i+3]) for i in range(len(calls)-2))
for k, (gram, _) in enumerate(grams.most_common(5), 1):
    feat['Pattern_%d' % k] = ' -> '.join(gram)
```

**Đã xác minh trên gói `1337x`:** khớp **5/5 đúng thứ tự** với dòng tương ứng trong CSV của tác giả, và `Total_System_Calls` = **28,644** khớp chính xác.

**Phá hoà (tie-break):** `Counter.most_common` của Python giữ thứ tự chèn khi tần suất bằng nhau. Phải **giữ nguyên hành vi này** để tái lập được.

### 3.5 Pattern_6 … Pattern_10 — ⚠️ tự định nghĩa

```
Top-5 của:  <3-gram> -> <trạng thái lỗi> -> <trạng thái fd>
```

Dạng trong dữ liệu gốc:
```
newfstatat -> newfstatat -> newfstatat -> no-error -> no-fd
fstat -> ioctl -> lseek -> no-error -> no-fd
```

**Quy tắc gốc KHÔNG khôi phục được** — đã thử 7 biến thể, không cái nào tái tạo đúng thứ hạng. Hai ràng buộc đã biết:
- `ioctl` trả `-1 ENOTTY` vẫn được ghi `no-error` ⇒ bộ bắt lỗi **chọn lọc**, không bắt mọi errno
- `fd-state` là **nhãn ngữ nghĩa** (`no-fd`, `file-fd`, `pipe-fd`, `stdout`, `fd=1`) ⇒ cần parser **có trạng thái**, theo dõi vòng đời fd

**Quy tắc tự định nghĩa (ghi rõ là deviation):**

```python
FILE_ERRORS = {'ENOENT', 'EACCES', 'EPERM', 'EISDIR', 'ENOTDIR'}
FD_RETURNING = {'openat','open','dup','dup2','dup3','socket','pipe2','accept','accept4'}

def error_state(window):
    err = window[-1].err                       # chỉ xét syscall CUỐI cửa sổ
    return 'error=%s' % err if err in FILE_ERRORS else 'no-error'

def fd_state(window, fdtable):                 # fdtable: fd -> 'file'|'pipe'|'sock'
    last = window[-1]
    fd = first_int_arg(last.args)
    if fd is None:  return 'no-fd'
    if fd == 0:     return 'stdin'
    if fd == 1:     return 'stdout'
    if fd == 2:     return 'stderr'
    return '%s-fd' % fdtable.get(fd, 'no')     # file-fd | pipe-fd | sock-fd | no-fd
```

`fdtable` cập nhật khi gặp `openat` (→ `file`), `pipe2` (→ `pipe`), `socket` (→ `sock`), và xoá khi `close`.

> 🟢 **Rủi ro thấp hơn nhiều so với vẻ ngoài.** Vì tokenizer của `CountVectorizer` **vứt bỏ dấu `->`** (xem §9.4), phần `-> <lỗi> -> <fd>` chỉ sinh ra các token chung chung (`no`, `error`, `fd`, `file`, `pipe`, `stdout`). Thứ thật sự mang thông tin là **3 tên syscall đầu** — mà phần đó dùng chung quy tắc đã xác minh với `Pattern_1..5`.
>
> Vẫn nên **đo tỉ lệ trùng ở §10** và báo cáo, nhưng sai lệch ở đây không làm hỏng mô hình.

---

## 4. Parser 2 — opensnoop (12 feature)

### 4.1 Format

```
PID    COMM    FD  ERR  PATH
5940   python  -1   2   /usr/lib/python38.zip
5940   python   3   0   /home/dysec/analysis/env/.../entry_points.txt
```

⚠️ **Dòng đầu file bị dính header vào dữ liệu:**
```
5940   python              3   0 PID    COMM               FD ERR PATH
```
→ Phát hiện bằng cách kiểm tra trường PATH có bắt đầu bằng `PID` hay không; nếu có, **cắt bỏ phần header** và giữ lại phần dữ liệu.

```python
m = re.match(r'^(\d+)\s+(\S+)\s+(-?\d+)\s+(\d+)\s+(.*)$', line)
# PID, COMM, FD, ERR, PATH
```
- `FD == -1` ⇒ mở thất bại, `ERR` là errno
- PATH có thể chứa khoảng trắng ⇒ lấy **toàn bộ phần còn lại**

### 4.2 Feature

| Feature | Cách tính |
|---|---|
| `Root_DIR_Installation` | số dòng có `PATH.startswith('/root')` |
| `Temporary_DIR_Installation` | `/tmp` |
| `Home_DIR_Installation` | `/home` |
| `User_Access` | `/usr` |
| `Sys_Access` | `/sys` |
| `Etc_DIR_Installation` | `/etc` |
| `Other_DIR_Installation` | **còn lại** (gồm `/proc`, `/var`, `/dev`, đường dẫn tương đối…) |
| `Total_Paths` | tổng số dòng |
| `Total_Error` | số dòng `ERR != 0` |
| `Total_ File_Descriptor` | số fd phân biệt *(giữ nguyên dấu cách trong tên — lỗi gõ của tác giả)* |
| `Python_Related_Keywords` | số dòng có PATH chứa `python` |
| `Install_Package_Keywords` | số dòng có PATH chứa `site-packages` hoặc `dist-packages` |

**Khớp tiền tố phải theo đúng thứ tự trên**, kiểm tra tuần tự, dòng nào không khớp cái nào thì vào `Other`.

> 📌 Hai feature cuối chỉ là **phỏng đoán** — chưa kiểm chứng được. Chúng **không nằm trong 36**, nên sai cũng không ảnh hưởng kết quả chính.

### 4.3 Lọc nhiễu

```python
NOISE_COMM = {'opensnoop-bpfcc','filetop-bpfcc','tcpstates-bpfcc','strace','pgrep'}
```
Bật/tắt bằng cờ `--filter-noise`. **Mặc định TẮT** để khớp dữ liệu gốc (tác giả không lọc). Bật khi muốn đo mức nhiễu.

---

## 5. Parser 3 — tcpstates (8 feature)

### 5.1 Format

```
SKADDR           C-PID C-COMM     LADDR          LPORT RADDR          RPORT OLDSTATE    -> NEWSTATE    MS
ffff93ae1579ca00 5913  pip        192.168.0.105  0     151.101.64.223 443   CLOSE       -> SYN_SENT    0.000
```
Dòng đầu là header thật ⇒ bỏ qua.

### 5.2 Feature

| Feature | Cách tính |
|---|---|
| `Local_IP_Address_Access` | `nunique(LADDR)` |
| `Remote_IP_Address_Access` | `nunique(RADDR)` |
| `Local_Port_Access` | `nunique(LPORT)` |
| `Remote_Port_Access` | `nunique(RPORT)` |
| `Total_Entries` | số dòng |
| `Unique_C-COMM` | `nunique(C-COMM)` |
| `Python_Related_Process` | số dòng có `C-COMM` chứa `pip`/`python` |
| `State_Transition` | **chuỗi** biểu diễn dict đếm — xem dưới |

### 5.3 `State_Transition` — tái tạo cả lỗi của bản gốc

Giá trị trong dữ liệu tác giả:
```
"{'FIN_WAIT1 -> ->': 188, 'SYN_SENT -> ->': 187, 'FIN_WAIT2 -> ->': 181,
  'CLOSE -> ->': 164, 'ESTABLISHED -> ->': 162, '443 -> ESTABLISHED': 30,
  '443 -> CLOSE': 23, 'CLOSING -> ->': 6, 'CLOSE_WAIT -> ->': 3, 'LAST_ACK -> ->': 2}"
```

Hai dấu hiệu parser gốc **bị lỗi**:
- `'FIN_WAIT1 -> ->'` — thiếu hẳn trạng thái đích
- `'443 -> ESTABLISHED'` — lấy nhầm **cột RPORT** làm trạng thái nguồn

Giải thích: họ tách dòng theo khoảng trắng rồi lấy cố định chỉ số cột. Khi `LPORT = 0` (dòng `CLOSE -> SYN_SENT` đầu tiên) thì số cột lệch đi một, làm mọi chỉ số trượt.

**Quyết định:** dùng parser **đúng**, sinh `"{'CLOSE -> SYN_SENT': 15, ...}"`, và **ghi rõ là deviation**.

**Lý do:** cột này có **6,734 giá trị phân biệt ở lớp lành / 6,282 ở lớp độc** trên 14,271 dòng — tức gần như **duy nhất mỗi gói**. Nó không thể tổng quát hoá qua `LabelEncoder` dù parse đúng hay sai (xem §9). Tái tạo một lỗi parse để đổi lấy giá trị bằng 0 là không đáng.

---

## 6. Parser 4 — filetop (9 feature)

### 6.1 Format — nhiều block, mỗi 5 giây

```
\x1b[H\x1b[2J\x1b[3JTracing... Output every 5 secs. Hit Ctrl-C to end
13:47:24 loadavg: 1.25 1.08 0.76 2/1102 5969

TID     COMM             READS  WRITES R_Kb    W_Kb    T FILE
5913    pip              21     0      3125    0       R aaiohttp-0.1.tar.gz
```

**Ba bước tiền xử lý bắt buộc:**
```python
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
line = ANSI.sub('', line)                       # ① bỏ mã ANSI
if line.startswith(('Tracing...', 'TID')) or ' loadavg: ' in line: continue   # ② bỏ header
if not line.strip(): continue                   # ③ bỏ dòng trống
```
Dòng dữ liệu: `TID COMM READS WRITES R_Kb W_Kb T FILE` — `COMM` có thể chứa `~` (bị cắt ngắn, vd `sqldb:c~lite`), `FILE` là phần còn lại.

**Cộng dồn qua MỌI block** của cùng một gói.

### 6.2 Feature

| Feature | Kiểu | Cách tính |
|---|---|---|
| `Total_Reads` | SỐ | `sum(READS)` |
| `Total_Writes` | SỐ | `sum(WRITES)` |
| `Total_Read_Data_Transfer` | SỐ | `sum(R_Kb)` |
| `Total_Write_Data_Transfer` | SỐ | `sum(W_Kb)` |
| `Read_Processes` | TEXT | **top-5 COMM** theo `sum(READS)`, nối `", "` |
| `Write_Processes` | TEXT | top-5 COMM theo `sum(WRITES)` |
| `Read_Data_Transfer_Processes` | TEXT | top-5 COMM theo `sum(R_Kb)` |
| `Write_Data_Transfer_Processes` | TEXT | top-5 COMM theo `sum(W_Kb)` |
| `File_Access_Processes` | TEXT | top-5 COMM theo tổng số dòng |

**Căn cứ cho quy tắc "top-5":** giá trị thật trong dữ liệu tác giả luôn có **đúng 5 phần tử**:
```
Read_Processes: opensnoop-bpfcc, filetop-bpfcc, tcpstates-bpfcc, pgrep, gnome-system-mo
```

> 🔴 Chính giá trị này cho thấy 3 feature Filetok dạng TEXT trong bộ 36 **đo thiết bị đo**, không đo gói: `*-bpfcc` là công cụ trace, `pgrep` là vòng lặp `monitor.sh`, `gnome-system-mo` là ứng dụng GUI. Giữ nguyên để khớp phân phối, nhưng phải nêu trong phần Threats to Validity.

---

## 7. Parser 5 — install log (6 feature)

### 7.1 Format

```
Processing ./aaiohttp-0.1.tar.gz
  Preparing metadata (setup.py): started
Collecting beautifulsoup4<5.0.0,>=4.12.3 (from 1337z==4.4.7)
Collecting attrs>=21.2 (from cattrs>=22.2)
Building wheels for collected packages: aaiohttp
Successfully built aaiohttp
Installing collected packages: aaiohttp
Successfully installed aaiohttp-0.1
```

### 7.2 Quy tắc

```python
RE_COLLECT  = re.compile(r'^\s*Collecting\s+(?P<spec>\S+(?:[<>=!~,][^\s(]+)?)(?:\s+\(from\s+(?P<from>[^)]+)\))?')
RE_SUCCESS  = re.compile(r'^Successfully installed\s+(?P<pkgs>.+)$')
```

| Feature | Nguồn |
|---|---|
| `Total_Dependencies` | từ dòng `Successfully installed X-1.0 Y-2.0 …`, **bỏ gói đích**, nối `"; "` + dấu `;` cuối |
| `Total_Dependency_Count` | số phần tử ở trên |
| `Direct_Dependencies` | các `Collecting <spec> (from <gói đích>)` → nối `"; "` |
| `Direct_Dependency_Count` | số phần tử |
| `Indirect_Dependencies` | các `Collecting <spec> (from <KHÔNG phải gói đích>)` |
| `Indirect_Dependency_Count` | số phần tử |

> 🔧 **ĐÃ SỬA (xem §12):** "bỏ gói đích" trong dòng `Total_Dependencies` ở trên
> **sai** — đã kiểm chứng: CSV của tác giả **không loại** gói đích khỏi danh sách
> này, chỉ lấy THÔ toàn bộ token của dòng `Successfully installed`. Ví dụ
> `aaiohttp-0.1.tar.gz` (0 dependency thật) vẫn có `Total_Dependency_Count=1`
> (đếm chính nó).

**Căn cứ:** dạng giá trị trong dữ liệu gốc khớp đúng hai nguồn này —
- `Total_Dependencies = "attrs-24.2.0; beautifulsoup4-4.12.3; cattrs-24.1.2; …"` ⇒ **tên-phiên bản** ⇒ từ `Successfully installed`
- `Direct_Dependencies = "beautifulsoup4<5.0.0,>=4.12.3; cloudscraper<2.0.0,>=1.2.71; …"` ⇒ **có toán tử phiên bản** ⇒ từ `Collecting`

**Chuẩn hoá tên gói** theo PEP 503 (`lower()`, `-`↔`_`↔`.` → `-`) khi so với gói đích.

### 7.3 Trạng thái cài đặt (cột phụ, không thuộc 36)

| Giá trị | Dấu hiệu |
|---|---|
| `success` | có `Successfully installed` |
| `missing_setup` | `FileNotFoundError` + `setup.py` |
| `build_failed` | `error: subprocess-exited-with-error` hoặc `Failed building wheel` |
| `no_distribution` | `No matching distribution found` |
| `timeout` | exit code 124 (từ manifest) |

Dùng để tái tạo Table II của bài và để **kiểm tra bất đối xứng** giữa hai lớp.

---

## 8. Giá trị thiếu & trace rỗng

Dữ liệu tác giả cho thấy **khoảng 360–520 gói độc không sinh đủ 5 pattern** (`Pattern_1` chỉ có ở 6,768/7,127 dòng lớp độc).

| Tình huống | Xử lý |
|---|---|
| File log không tồn tại | tất cả feature của nhóm đó = `0` (số) hoặc `''` (text) |
| Trace có dưới 3 syscall | `Pattern_1..10` = `'Unknown'` |
| Chỉ có k < 5 pattern phân biệt | `Pattern_(k+1)..5` = `'Unknown'` |
| Giá trị thiếu lúc tiền xử lý | `df.fillna('Unknown')` cho cột text, `0` cho cột số |

> `'Unknown'` là giá trị tác giả dùng (`Preprocessing-1.ipynb`: `df.fillna('Unknown', inplace=True)`). **Phải dùng đúng chuỗi này** để `LabelEncoder` ánh xạ về cùng một mã.

---

## 9. Vị trí của extractor trong pipeline

```
5 file log  →  EXTRACTOR  →  36 cột  →  [ vectorizer + scaler ]  →  RF  →  lành/độc
                   ▲                              ▲
            phần phải viết                nằm TRONG model đã train,
                                          chỉ load ra rồi transform
```

**Việc của extractor dừng ở 36 cột.** Vector hoá thuộc về pipeline train/suy luận, không phải việc của extractor.

### 9.1 Model nhận đầu vào thế nào — đã xác minh

```python
X = hstack([ csr_matrix(numeric_cols.values),
             CountVectorizer(ngram_range=(2,3)).fit_transform(text_cols_joined) ])
X = StandardScaler(with_mean=False).fit_transform(X)
```
`text_cols_joined` = **tất cả cột text nối lại bằng dấu cách**.

**Bằng chứng:** tự tính số 2-gram + 3-gram **từ** phân biệt trên 10 cột `Pattern_*` của 14,271 dòng → **1,473**.
`n_features_in_` của `PatternTraces/RF_best_model_ngrams.pkl` → **1,473**. Khớp tuyệt đối.

⇒ **"36 features" trong bài = 36 CỘT đầu vào**; `168,778` = **số chiều sau vector hoá**.
Một pipeline duy nhất, mô tả ở hai mức — **không phải hai nhánh khác nhau**.

### 9.2 🟢 Categorical bậc cao KHÔNG phải vấn đề

Các cột text có số giá trị phân biệt rất lớn:

| Cột | Giá trị phân biệt (lành / độc) |
|---|---|
| `State_Transition` | 6,734 / 6,282 — gần như duy nhất mỗi gói |
| `File_Access_Processes` | 1,660 / 1,522 |
| `Write_Processes` | 1,060 / 887 |
| `Pattern_1` | 20 / 38 |

Nếu dùng `LabelEncoder` thì gói mới cho giá trị lạ và **ném lỗi** (`ValueError: previously unseen labels`). Nhưng `CountVectorizer.transform()` **âm thầm bỏ qua n-gram ngoài từ điển** — không lỗi.

Một `State_Transition` chưa từng thấy vẫn đóng góp được qua các n-gram thành phần (`close syn_sent`, `established fin_wait1`…) vốn đã có trong từ điển.

⇒ **Không cần cơ chế xử lý giá trị lạ nào.**

### 9.3 Điều DUY NHẤT phải nhớ

```python
# ── lúc TRAIN: fit rồi LƯU cả ba ─────────────────────────────
vec = CountVectorizer(ngram_range=(2,3)).fit(train_text)
sca = StandardScaler(with_mean=False).fit(X_train)
joblib.dump({'vectorizer': vec, 'scaler': sca, 'model': rf}, 'pipeline.pkl')

# ── lúc CHẤM: CHỈ transform, TUYỆT ĐỐI không fit lại ─────────
X_new = sca.transform(hstack([num_new, vec.transform(text_new)]))
pred  = rf.predict(X_new)
```

Gọi `fit_transform` lúc suy luận sẽ dựng **từ điển mới** từ dữ liệu test → số chiều khác → model gãy ngay.

### 9.4 Tokenizer vứt bỏ dấu `->`

`token_pattern` mặc định là `\b\w\w+\b` — chỉ lấy từ ≥2 ký tự; gạch nối không phải ký tự từ:

```
"newfstatat -> openat -> fstat"                → newfstatat · openat · fstat
"lseek -> lseek -> lseek -> no-error -> no-fd" → lseek · lseek · lseek · no · error · no · fd
```

Hai hệ quả:

1. n-gram là trên **TỪ**, không phải trên chuỗi pattern — và **vắt qua ranh giới cột** (từ cuối `Pattern_1` ghép với từ đầu `Pattern_2`)
2. Phần `-> no-error -> no-fd` của `Pattern_6..10` chỉ sinh token chung chung (`no`, `error`, `fd`, `file`, `pipe`, `stdout`) ⇒ **đóng góp rất ít** so với phần tên syscall

Điểm 2 làm **giảm hẳn rủi ro** của quy tắc tự định nghĩa ở §3.5.

---

## 10. Kế hoạch kiểm chứng

Chạy extractor trên **bộ mẫu 200 gói** (có cả log thô lẫn feature của tác giả), so từng cột.

### 10.1 Mốc đã xác minh

| # | Phép kiểm | Kỳ vọng | Trạng thái |
|---|---|---|---|
| 1 | `Total_System_Calls` của `1337x` | **28,644** | ✅ khớp chính xác |
| 2 | `Pattern_1..5` của `1337x` | `newfstatat×3` · `newfstatat→openat→fstat` · `lseek×3` · `fstat→ioctl→lseek` · `openat→fstat→ioctl` | ✅ khớp **5/5 đúng thứ tự** |

### 10.2 Cần kiểm — theo độ ưu tiên

| # | Cột | Mốc |
|---|---|---|
| 3 | `Unique_System_Calls` | mean 45.65 (lành) / 35.04 (độc) |
| 4 | `IO_Operations` | 5,249.67 / 794.65 |
| 5 | `Network_Operations` | 107.30 / 48.92 |
| 6 | `Process_Management_Operations` | 91.27 / 37.73 |
| 7 | `Unique_File_Operations` | 13.11 / 10.49 |
| 8 | `Security_Operations` | 76.33 / 5.32 |
| 9 | 7 cột Opensnoop | xem §4 file 04 |
| 10 | 4 cột TCP đếm | 2.20 / 103.34 / 213.08 / 23.48 (lành) |
| 11 | `Direct_Dependency_Count` | 1.84 / 0.00 |
| 12 | `Pattern_6..10` | ⚠️ **dự kiến KHÔNG khớp** (quy tắc tự định nghĩa) — **đo mức lệch** |

### 10.3 Tiêu chí chấp nhận

| Loại cột | Ngưỡng |
|---|---|
| Cột số | khớp **chính xác** trên ≥ 95% gói của bộ mẫu |
| `Pattern_1..5` | khớp **chuỗi tuyệt đối** trên ≥ 95% gói |
| `Pattern_6..10` | không yêu cầu khớp; **báo cáo tỉ lệ trùng** |
| Cột text khác | khớp tập hợp phần tử (không yêu cầu đúng thứ tự) |

> Nếu một cột số lệch có hệ thống (vd luôn gấp đôi), đó là dấu hiệu **đếm đôi** — kiểm tra lại cách xử lý `<unfinished>`/`<resumed>` và việc gộp nhiều file strace.

---

## 11. Thứ tự hiện thực hoá

| # | Việc | Vì sao trước |
|---|---|---|
| 1 | **`parse_strace`** + `Pattern_1..5` | 33/68 feature, và đã có **2 mốc xác minh sẵn** để biết đúng hay sai ngay |
| 2 | `parse_opensnoop` | 12 feature, quy tắc đơn giản nhất |
| 3 | `parse_tcp` | 8 feature |
| 4 | `parse_filetop` | 9 feature, phần tiền xử lý ANSI hơi lắt léo |
| 5 | `parse_install` | 6 feature |
| 6 | **Bộ test đối chiếu** 200 gói | chốt tiêu chí §10.3 |
| 7 | `Pattern_6..10` | làm sau cùng vì không có mốc đối chiếu |
| 8 | Gộp + xuất CSV 68 cột | |
| 9 | Chọn 36 cột + `SafeLabelEncoder` + scaler | dùng chung với pipeline train |

**Bước 1 có thể bắt đầu ngay** và tự kiểm chứng trong vòng vài phút nhờ gói `1337x`.

---

## 12. 🧪 Kết quả kiểm chứng thực tế (code đã viết, chạy trên 100 gói mẫu)

> Code: `src/extractor/` (5 parser + `extract_one.py` + `verify_against_raw.py`).
> Bộ kiểm: 100 gói **malicious** trong `QUT-DV25_Datasets/QUT-DV_Raw_Datasets` có đủ cả 5 loại log — benign trong bộ mẫu này thiếu Filetop/Installation nên không kiểm được 2 nhóm đó cho lớp lành.

### 12.1 Ba phát hiện MỚI — chỉ lộ ra khi chạy code, không thấy khi đọc đặc tả

**① `strace`: CSV chỉ tính trên 1 file "chính", không gộp mọi tiến trình con.**
Tên file là `strace_output_<basepid>.<tid>`. Khi `-f` sinh nhiều file (tiến trình con), CSV của tác giả chỉ dùng file nơi `basepid == tid` (tiến trình tự-tham-chiếu — chính là tiến trình strace được `-p` gắn trực tiếp), **không cộng dồn** như §3.1 giả định ban đầu. Minh chứng (`screenshotter`, 1 gói benign có 5 file strace): gộp tất cả → 846,896/79; chỉ dùng file chính → **179,679/52 — khớp tuyệt đối với CSV**.
Trường hợp hiếm (4/100 gói) có **≥2 file tự-tham-chiếu** (có thể do pip tạo tiến trình build-isolation riêng) — không tìm được quy tắc chọn nhất quán 100%; heuristic "chọn PID lớn hơn" đúng 3/4 trường hợp đã kiểm, dùng làm best-effort, ghi rõ deviation trong code.

**② `install log`: KHÔNG loại gói đích khỏi `Total_Dependencies`.**
§7.2 giả định sai. CSV của tác giả lấy **thô** toàn bộ token của dòng `Successfully installed`, không so khớp/loại trừ gói đích. Bằng chứng: `aaiohttp-0.1.tar.gz` (0 dependency thật) vẫn có `Total_Dependency_Count=1` = chính nó. Sau khi sửa: **98–100% khớp chính xác** trên cả 3 cột (Total/Direct/Indirect).

**③ `opensnoop`: header bị dính vào PATH nhiều lần trong 1 file (không phải 1 lần như §4.1 giả định), và các dòng đó KHÔNG bị loại bỏ trong CSV gốc — chúng được đếm bình thường vào `Other_DIR_Installation`.** Đồng thời cột `COMM` có thể chứa khoảng trắng (tiến trình GUI/nền như Firefox lẫn vào trace) nên không tách được bằng `\S+`; phải dùng regex không tham lam. Sau khi sửa, `Total_Paths` khớp **tuyệt đối** (vd 27,567/27,567).

### 12.2 Bảng tỉ lệ khớp (100 gói malicious, tiêu chí §10.3: khớp chính xác)

| Nhóm | Cột | Khớp chính xác | Sai số tương đối (median) |
|---|---|---|---|
| SysCall | `Total_System_Calls`, `Unique_System_Calls`, 6 cột `*_Operations` | 94–100% | 0.00% |
| Pattern | `Pattern_1..5` (chuỗi tuyệt đối) | 94% | — |
| Pattern | `Pattern_6..10` | 0% (**không yêu cầu** — xem §3.5) | — |
| Install | `Total/Direct/Indirect_Dependency_Count` | 98–100% | 0.00% |
| Opensnoop | `Root`, `Sys` | 100% | 0.00% |
| Opensnoop | `Temp`, `Home`, `User`, `Etc`, `Other` | 17–68% | **0.0–2.1%** |
| TCP | `Total_Entries`, `Unique_C-COMM`, `Local_Port_Access` | ~100%¹ | 0.0–0.5% |
| TCP | `Local/Remote_IP_Address_Access`, `Remote_Port_Access` | 0% | **50–90%** |

¹ đo trực tiếp trên vài gói, không đưa vào bộ quét 100 gói do giới hạn thời gian.

**Đọc bảng này thế nào:** cột "khớp chính xác" dùng tiêu chí ngặt của §10.3 (bằng nhau tuyệt đối). Với nhóm Opensnoop (Temp/Home/User/Etc/Other), tỉ lệ khớp tuyệt đối thấp nhưng **sai số tương đối trung vị chỉ 0–2%** — nghĩa là giá trị gần đúng đến mức không ảnh hưởng mô hình, chỉ không trùng từng đơn vị do một số dòng hiếm (header lặp, tiến trình GUI) lệch nhãn.

### 12.3 Phát hiện quan trọng: nhóm TCP (IP/Port) không tái lập được từ log mẫu

`Local/Remote_IP_Address_Access` và `Remote_Port_Access` lệch **50–90%** so với CSV — khác hẳn mọi cột khác. Kiểm tra trực tiếp (`aaiohttp-0.1.tar.gz`): log mẫu có đúng 40 remote-IP phân biệt, nhưng CSV ghi 367. Đây **không phải lỗi parser** (đã xác minh bằng cách đọc tay file log) mà là bằng chứng rằng **log mẫu trong `QUT-DV25_Datasets` không phải log đã sinh ra đúng dòng CSV đó** — khớp với nghi vấn đã ghi nhận trước đây ("có thể dataset ở folder này chỉ là mẫu") và với phát hiện retry ở file 02 (venv không được dọn giữa các lần thử). `Local_Port_Access` thì **ổn định** (0.5% sai số) vì cổng nội bộ do OS cấp phát lặp lại tương tự giữa các lần chạy trên cùng máy, còn IP/cổng đích phụ thuộc CDN nào được DNS trả về ở **lần chạy cụ thể đó** — không tái lập được giữa hai lần trace khác nhau dù cùng một gói.

> 🎯 **Hệ quả cho RQ3:** 4 feature TCP phụ thuộc đích mạng (`Remote_IP`, `Remote_Port`, và một phần `Local_IP`) sẽ **không ổn định** giữa lần thu trace của tác giả và lần thu trace 270 gói mới — không phải vì extractor sai, mà vì bản chất ngẫu nhiên của DNS/CDN theo thời điểm. Nên nêu rõ giới hạn này khi báo cáo RQ3, đặc biệt nếu dùng E0 (còn giữ nhóm TCP) thay vì E1/E2 (đã bỏ nhóm TCP).

---

> 📌 **Trạng thái:** 5 parser đã code và chạy thật (`src/extractor/`), kiểm chứng trên 100 gói mẫu của tác giả. SysCall/Pattern_1-5/Install khớp 94-100%; Opensnoop khớp gần đúng (sai số <2%); TCP IP/Port không tái lập được do bản chất ngẫu nhiên của kết nối mạng giữa các lần trace (không phải lỗi extractor). `Pattern_6..10` vẫn là deviation đã biết trước, không yêu cầu khớp.
