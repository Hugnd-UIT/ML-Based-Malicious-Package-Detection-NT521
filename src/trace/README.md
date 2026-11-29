# Thu trace — Hướng dẫn chạy (Run A + Run B, 270 gói mỗi lượt)

Kế hoạch: [`../../11-KE-HOACH-CHAY.md`](../../docs/3-thuc-nghiem/11-KE-HOACH-CHAY.md) · Quyết định QĐ-1/QĐ-2: [`../../10-QUYET-DINH-CHAY-THU-THAP.md`](../../docs/3-thuc-nghiem/10-QUYET-DINH-CHAY-THU-THAP.md) · Đặc tả gốc: [`../../05-THIET-KE-THU-TRACE.md`](../../docs/2-tai-lap/05-THIET-KE-THU-TRACE.md).

Hai VM **Ubuntu 24.04 + Python 3.12** (QĐ-1): **VM-M** chỉ chạy gói độc, **VM-B** chỉ chạy gói lành.
Host Windows điều khiển bằng `run_remote.sh` (Git Bash), chấm từng gói ngay khi xong.

## 0. ⚠️ Hai người chạy song song (A và B) — ĐỌC TRƯỚC

Mã trong thư mục này đã được dùng để thu **hai run thật** (Run A: Ubuntu 24.04, Run B: Ubuntu 20.04, 270 gói mỗi run).
Các bước dưới đây là hướng dẫn viết cho người chạy run, gồm cả bước pilot; giữ nguyên để chạy lại được.

### 0.1 Bốn thứ sai là hỏng cả phép so A↔B

| # | Phải làm | Sai thì sao |
|---|---|---|
| 1 | **Một người tải gói độc trước, chia sẻ `work_queue_malicious.csv`.** Người kia dùng **file đó**, không chạy lại `download_selection.sh` để sinh queue mới | sha256 tính lúc tải. Hai người tải hai thời điểm, registry đổi file → hai lượt chạy hai archive khác nhau → không ghép cặp được |
| 2 | **Đóng băng code.** Cả hai dùng đúng một bản `trace/`. Trước khi chạy: `sha256sum trace/*.sh trace/vm_extract.py` → lưu lại, so với nhau | Sửa script giữa chừng ở một bên → A và B đo bằng hai thước khác nhau |
| 3 | **Nếu phải sửa script để chạy được trên 20.04 → sửa cho CẢ HAI và chạy lại Run A** | Sửa một bên là mất toàn bộ phép so |
| 4 | **Số cuối cùng tính lại trên MỘT máy**, từ log thô, bằng một bản extractor + một artifact | `live_scores.csv` của hai máy có thể lệch nếu phiên bản thư viện khác nhau. Nó chỉ để giám sát |

### 0.2 Thứ tự giữa hai người

Ubuntu 20.04 (bcc 0.12, kernel 5.4) rủi ro hơn ⇒ **B pilot trước**, hỏng thì A chưa đốt 5 tiếng.

Về queue: **không quan trọng ai sinh ra**, chỉ cần đúng **một** file được coi là chuẩn và cả hai lượt
dùng chung nó (§0.1 #1). Ai dựng xong VM-M trước thì tải trước và sinh queue.

```
1. Nguoi dung xong VM-M truoc : chay download_selection.sh (§1c)
       ->  work_queue_malicious.csv  ->  GUI CHO NGUOI KIA
2. Nguoi kia : van chay download_selection.sh tren VM-M cua MINH (archive khong bao gio
       truyen qua may that), nhung khi chay thi DUNG QUEUE DA NHAN.
       sha256 lech -> trace_one.sh bao bad_input -> goi do rung khoi phep ghep cap, ghi vao bao cao.
3. B : pilot 5+5  ->  OK?  ->  4. A : pilot 5+5  ->  OK?  ->  5. hai ben chay full song song
                       | khong
                       +-> sua script, ap cho CA HAI, pilot lai tu dau
```

> Hai lần tải càng cách xa nhau thì khả năng registry đổi file càng cao ⇒ người nhận queue nên tải sớm.

> Archive `.tar.gz` **không bao giờ** chuyển giữa hai máy — mỗi bên tự tải trong VM của mình.
> Thứ duy nhất chuyển qua lại là **file queue** (text, chỉ có tên + đường dẫn + sha256).

### 0.3 🔴 Bẫy chết người: `ptrace_scope` không sống qua snapshot

`sudo sysctl -w kernel.yama.ptrace_scope=0` **chỉ có hiệu lực tới khi reboot**. Quay snapshot = reboot.
Với `SNAPSHOT_EVERY=27` ở lượt gói độc, **gói thứ 28 trở đi sẽ `syscalls=0` → `HEALTH LOI` → dừng cả mẻ.**

Phải làm **persistent TRƯỚC khi tạo snapshot `clean`**:

```bash
echo 'kernel.yama.ptrace_scope=0' | sudo tee /etc/sysctl.d/99-dysec.conf
sudo sysctl --system
cat /proc/sys/kernel/yama/ptrace_scope      # phải ra 0
```

Luật netguard cũng vậy — đã có `iptables-persistent` ở §1, nhưng phải **lưu** trước khi snapshot:

```bash
sudo netfilter-persistent save
sudo bash /root/netguard.sh status          # phải ra NETGUARD ON
```

**Checklist ngay trước khi bấm tạo snapshot `clean`:**

- [ ] `cat /proc/sys/kernel/yama/ptrace_scope` = `0`
- [ ] `sudo -n /usr/sbin/iptables -S DYSEC_OUT` chạy được **bằng user `dysec`** (sudoers đọc-chỉ)
- [ ] `netguard.sh status` = `NETGUARD ON`, mà vẫn `curl -sI https://pypi.org` được
- [ ] sudoers NOPASSWD cho 3 lệnh bcc đã có
- [ ] (VM-M) archive đã tải xong, `work_queue_malicious.csv` đã copy về host
- [ ] SSH key từ host vào được, không hỏi mật khẩu

Sau **mỗi lần quay snapshot**, `run_remote.sh` tự kiểm lại netguard nhưng **không kiểm `ptrace_scope`** —
nên nếu thấy `HEALTH LOI syscalls=0` ngay sau một lần quay snapshot, nguyên nhân gần như chắc chắn là chỗ này.

### 0.4 VMware Workstation: phải đặt `SNAPSHOT_CMD`

`run_remote.sh` hỗ trợ sẵn **Hyper-V** (`HV_VM`). Dùng VMware thì để trống `HV_VM` và đặt:

```bash
export SNAPSHOT_CMD='vmrun -T ws revertToSnapshot "D:/VMs/VM-M20/VM-M20.vmx" clean && vmrun -T ws start "D:/VMs/VM-M20/VM-M20.vmx" nogui'
```

Không đặt gì cả thì script **in cảnh báo rồi chạy tiếp mà KHÔNG quay snapshot** — gói độc trước nhiễm gói sau.
Thử tay một lần trước khi chạy thật.

### 0.5 Quy ước để gộp kết quả

Hai máy, nên thống nhất trước:

| Lượt | `HOST_OUT` | Gửi về |
|---|---|---|
| A độc / lành | `../runs/runA_malicious` · `../runs/runA_benign` | máy gộp |
| B độc / lành | `../runs/runB_malicious` · `../runs/runB_benign` | máy gộp |
| R5 lặp lại (nếu làm) | `../runs/runA2_malicious` · `../runs/runA2_benign` | máy gộp |

Nén cả thư mục (`tar -czf runB_malicious.tgz ../runs/runB_malicious`) rồi chuyển, đừng copy lẻ từng file.
Log thô của gói độc là **text**, nhưng máy nhận nên **thêm exclusion Windows Defender** cho thư mục `runs/`
trước khi giải nén. **Archive `.tar.gz` độc không bao giờ rời VM.**

Ước lượng dung lượng: mẻ test 14 gói ≈ vài chục MB sau khi gzip strace ⇒ 270 gói ≈ **0,5-1 GB mỗi lượt**.
Kiểm `df -h` trên VM trước khi chạy.

### 0.6 Cả hai máy đều phải qua self-test

```bash
$PY_SCORE -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --self-test 2141   # phải ra 0.9809
```

Ra số khác ⇒ **dừng**, sai phiên bản thư viện (xem §2).

## File trong thư mục này

| File | Chạy ở đâu | Làm gì |
|---|---|---|
| `setup_vm.sh` | VM, 1 lần | cài bcc, strace, iptables, tạo user `dysec` |
| `netguard.sh` | VM-M (nên cả VM-B), admin | chặn LAN/host, giữ Internet, chỉ cho SSH từ host |
| `download_selection.sh` | VM-M, 1 lần | tải 165 gói độc theo `selection/malicious_download_list.csv`, tính sha256, sinh queue |
| `trace_one.sh` | VM | thu 1 gói (120 s, 4 luồng ghi). Gói độc: kiểm sha256 trước. `FORCE_SDIST` |
| `monitor.sh` | VM | gắn strace (trace_one gọi) |
| `run_batch.sh` | VM | chạy queue, thử lại khi lỗi hạ tầng (run_remote gọi với queue 1 dòng) |
| `vm_extract.py` | VM | tách feature ngay sau trace, in số thô, báo lỗi hạ tầng |
| `run_remote.sh` | **host** | vòng lặp: trace → extract → kéo log → chấm → in kết quả → lũy kế |
| `download_10_malicious.sh` | VM | bản cũ cho mẻ test 10 gói, không dùng cho Run A |
| `../extractor/static_scan.py` | VM-M (gói độc), host (gói lành) | quét tĩnh archive, không chạy; `download_selection.sh` gọi sẵn cho gói độc |

## 1. Dựng mỗi VM (làm 1 lần)

> 📘 **Dựng từ ISO hoàn toàn mới?** Dùng [../../14-HUONG-DAN-DUNG-VM.md](../../docs/4-van-hanh/14-HUONG-DAN-DUNG-VM.md)
> — có đủ từ cấu hình VMware, lựa chọn lúc cài Ubuntu, clone, tới cách bàn giao máy Run A cho người khác.
> Mục này chỉ là bản rút gọn cho ai đã có sẵn VM.

```bash
sudo bash setup_vm.sh
sudo apt-get install -y iptables-persistent            # để luật netguard còn sau reboot/snapshot
mkdir -p /home/dysec/analysis
# copy vào /home/dysec/analysis/: trace_one.sh monitor.sh run_batch.sh vm_extract.py
#   download_selection.sh và cả thư mục src/extractor/  (KHÔNG dùng shared folder)
sudo chown -R dysec:dysec /home/dysec/analysis && sudo chmod +x /home/dysec/analysis/*.sh
```

Hai bước tay (08 §4). **Dùng bản persistent, không dùng `sysctl -w`** — xem §0.3 để biết vì sao:

```bash
echo 'kernel.yama.ptrace_scope=0' | sudo tee /etc/sysctl.d/99-dysec.conf
sudo sysctl --system
echo 'dysec ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/dysec-bcc
sudo chmod 440 /etc/sudoers.d/dysec-bcc
```
Thêm **1 dòng sudoers chỉ-đọc** để host kiểm netguard (dysec không được quyền chạy `netguard.sh`):

```
dysec ALL=(root) NOPASSWD: /usr/sbin/iptables -S DYSEC_OUT
```

SSH key: host phải SSH được vào `dysec@<ip>` không hỏi mật khẩu (`ssh-copy-id`).

### 1b. Chặn mạng (admin, không phải dysec)

```bash
sudo cp netguard.sh /root/ && sudo bash /root/netguard.sh on <IP_HOST>
sudo bash /root/netguard.sh status      # phải ra "NETGUARD ON", vẫn ra được pypi.org
```

Sau đó thử SSH lại từ host. Nếu mất SSH: vào console VM, `sudo bash /root/netguard.sh off`, kiểm lại `<IP_HOST>`.

### 1c. Tải gói độc (chỉ VM-M) rồi tạo snapshot

```bash
# copy selection/malicious_download_list.csv vào VM-M
bash ~/analysis/download_selection.sh ~/analysis/malicious_download_list.csv
```

Kéo `work_queue_malicious.csv` (+ `_reserve`) về host. Tắt VM, tạo checkpoint tên `clean`
(có archive + netguard bật). Làm tương tự với VM-B (không cần tải gì).

## 2. Chạy (trên host, Git Bash, thư mục `src`)

Python chấm điểm **phải có scikit-learn 1.3.2** (ràng buộc duy nhất — để unpickle được artifact).

**Thử Python sẵn có trước**, nhiều máy đã có đúng stack:

```bash
python -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --self-test 2141
```

Ra **`0.9809`** ⇒ xong, dùng luôn: `export PY_SCORE=python`.
(Máy dựng artifact có Python 3.8.10 · sklearn 1.3.2 · numpy 1.24.4 · pandas 2.0.3 — đã kiểm ra đúng 0.9809.)

Không có sklearn 1.3.2 thì mới dựng venv (đã kiểm: Python 3.12 + sklearn 1.3.2 + numpy 1.26.4 +
pandas 2.1.4 cũng ra 0.9809):

```bash
py -3.12 -m venv ../venv-score
../venv-score/Scripts/python -m pip install scikit-learn==1.3.2 numpy==1.26.4 pandas==2.1.4 scipy==1.11.4 joblib==1.4.2 openpyxl
../venv-score/Scripts/python -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --self-test 2141   # phải ra 0.9809
```

🔴 **Trước khi chạy: khai SSH key trong `~/.ssh/config`.** `run_remote.sh` gọi `ssh`/`scp` **không có
cờ `-i`**, nên key tên khác mặc định sẽ bị `BatchMode=yes` bỏ qua im lặng → script đợi 5 phút rồi báo
`[DUNG] VM khong len lai sau 5 phut`, dù `ssh -i ...` thủ công vẫn vào được. Xem
[14-HUONG-DAN-DUNG-VM.md §7](../../docs/4-van-hanh/14-HUONG-DAN-DUNG-VM.md). Kiểm đúng cách script gọi:

```bash
ssh -n -o BatchMode=yes -o ConnectTimeout=10 dysec@<IP_VM> hostname    # phai ra hostname
```

Pilot (5 gói mỗi lớp, lấy 5 dòng đầu queue), rồi chạy hết:

```bash
export PY_SCORE=../venv-score/Scripts/python

# Cửa sổ 1 - VM-M (Git Bash chạy quyền Admin nếu dùng quay snapshot Hyper-V)
export VM_SSH=dysec@<ip-VM-M> CLASS=malicious HV_VM=<ten-VM-M-trong-Hyper-V> HV_SNAPSHOT=clean
bash trace/run_remote.sh work_queue_malicious.csv

# Cửa sổ 2 - VM-B
export VM_SSH=dysec@<ip-VM-B> CLASS=benign
bash trace/run_remote.sh selection/work_queue_benign.csv
```

Mỗi gói in ra:

```
RAW aaiohttp-0.1.tar.gz status=success syscalls=1016 paths=53259 tcp=0 reads=69300 direct_deps=0
HEALTH ok
SCORE aaiohttp-0.1.tar.gz [malicious] E0-clean_GB: DOC  0.984 dung | E1_GB: DOC  0.796 dung | E2_GB: DOC  0.953 dung
LUY KE: 1 goi doc, E0-clean_GB bat 1  -> recall tam = 100.0%
```

- `HEALTH LOI ...` thì script **dừng** (mã 3). Sửa hạ tầng xong, chạy lại đúng lệnh cũ: gói đã xong tự bỏ qua.
- Recall thấp thì **không** dừng (D5). Chạy hết rồi mới diễn giải (10 §2.5).
- Gói độc: netguard chưa bật thì script dừng ngay từ đầu.
- Log thô về `../runs/runA_<class>/out/`, điểm từng gói về `live_scores.csv`, manifest về `manifest.csv`.
  Log thô của gói độc là text (strace, opensnoop...). Archive độc không bao giờ rời VM.

## 3. Sau khi chạy

```bash
$PY_SCORE -m extractor.build_dataset ../runs/runA_malicious ../runs/runA_benign --output results/runA_dataset.csv
$PY_SCORE -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --input results/runA_dataset.csv --output results/runA_E0.csv
```

## 4. Run B — lặp lại trên Ubuntu 20.04 / Python 3.8 (**bắt buộc**)

`YC_R49` yêu cầu *"phân tích tác động của **OS**, thời gian chạy, dependency và sandbox tới quan sát"*.
Chỉ có Run A thì không có dữ liệu nào trả lời phần OS ⇒ Run B **không còn là tuỳ chọn** (khác với
10 §2.6 và 11 §7 viết trước khi có YC_R49). Thiết kế so sánh: 05 §15.

### 4.1 Khác biệt môi trường phải lường trước

| | Run A (đã chạy) | Run B |
|---|---|---|
| OS / Python | Ubuntu 24.04 · `/usr/bin/python3.12` | Ubuntu 20.04 · `/usr/bin/python3.8` (Python **hệ thống**, không cài thêm) |
| Kernel | 6.8 | 5.4 |
| bcc | 0.29.1 | **0.12** — cũ hơn 5 năm |
| PEP 668 | có (`--break-system-packages`) | không có — `setup_vm.sh` tự nhận qua `/etc/os-release` |

⚠️ **Ba thứ phải kiểm bằng tay trên VM 20.04 trước khi tin số** (bcc 0.12 chưa ai kiểm trong đồ án này):

```bash
which tcpstates-bpfcc filetop-bpfcc opensnoop-bpfcc   # phải đủ 3; bcc 0.12 có thể thiếu tcpstates
opensnoop-bpfcc -d 10 -h 2>&1 | head                 # cờ -d phải tồn tại
/usr/bin/python3.8 -V                                 # kỳ vọng Python 3.8.10
ls -d /usr/lib/python3.8/dist-packages                # đường dẫn stdlib phải đúng (05 §3)
```

Thiếu `tcpstates-bpfcc` thì **dừng lại hỏi nhóm** — nhóm TCP là 8/36 feature, thiếu thì Run B không so
được với Run A ở E0. (Đường vòng nếu cần: chạy E1/E2 vốn đã bỏ nhóm TCP.)

`setuptools==75.1.0` vẫn hỗ trợ Python 3.8; nếu cài hỏng, `trace_one.sh` tự lùi về `setuptools<69` và
ghi vào manifest — **phải đọc cột `setuptools` của hai manifest xem có khác nhau không** trước khi quy
mọi khác biệt cho OS.

### 4.2 Dựng VM

Giống §1, §1b, §1c nhưng trên ảnh Ubuntu 20.04, và đặt tên VM khác để manifest phân biệt được
(`VM-M20`, `VM-B20`). `setup_vm.sh`, `netguard.sh`, `trace_one.sh`, `monitor.sh`, `run_batch.sh`,
`vm_extract.py` dùng lại **nguyên vẹn**, không sửa gì.

### 4.3 ⚠️ Ghép cặp: dùng LẠI đúng queue của Run A

Để so A↔B có nghĩa, hai lượt phải chạy **cùng danh sách gói, cùng file archive**. Vì vậy:

- **Không** sinh queue mới. Copy `work_queue_malicious.csv` (đã dùng ở Run A, có sẵn sha256) vào VM-M20.
- Vẫn chạy `download_selection.sh` để tải archive về VM-M20, **nhưng dùng queue của Run A** khi chạy.
  Nếu registry đã đổi file, `trace_one.sh` sẽ bắt sha256 lệch → `status=bad_input` và báo ngay — đúng
  điều ta muốn, vì lúc đó gói đó không còn ghép cặp được nữa.
- Gói lành: dùng lại `selection/work_queue_benign.csv`.

### 4.4 Chạy

```bash
export PY_SCORE=../venv-score/Scripts/python

# Cửa sổ 1 - VM-M20 (gói độc)
export VM_SSH=dysec@<ip-VM-M20> CLASS=malicious \
       PY_VM=/usr/bin/python3.8 \
       VM_NAME=VM-M20 \
       HOST_OUT=../runs/runB_malicious \
       HV_VM=<ten-VM-M20-trong-Hyper-V> HV_SNAPSHOT=clean
bash trace/run_remote.sh work_queue_malicious.csv

# Cửa sổ 2 - VM-B20 (gói lành)
export VM_SSH=dysec@<ip-VM-B20> CLASS=benign \
       PY_VM=/usr/bin/python3.8 \
       VM_NAME=VM-B20 \
       HOST_OUT=../runs/runB_benign
bash trace/run_remote.sh selection/work_queue_benign.csv
```

`HOST_OUT` riêng ⇒ `progress.txt`, `manifest.csv`, `live_scores.csv` của Run B tách hẳn Run A, chạy
song song hai lượt cũng không đè nhau.

> Dừng vì `HEALTH LOI` ở Run B là chuyện **dễ xảy ra hơn Run A** (bcc 0.12, kernel 5.4). Xử lý theo
> đúng bảng 5 lỗi ở [08 §9](../../docs/4-van-hanh/08-QUY-TRINH-TEST-MAU-NHO.md) — nhưng **không được sửa `trace_one.sh`
> theo kiểu chỉ áp cho 20.04**, vì như vậy A và B không còn so được. Mọi thay đổi phải áp cho cả hai và
> **chạy lại Run A**.

### 4.5 Sau khi chạy

```bash
$PY_SCORE -m extractor.build_dataset ../runs/runB_malicious ../runs/runB_benign --output results/runB_dataset.csv
$PY_SCORE -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --input results/runB_dataset.csv --output results/runB_E0.csv
```

Rồi so hai lượt — xem mục **so sánh A↔B** ở [11-KE-HOACH-CHAY.md §11](../../docs/3-thuc-nghiem/11-KE-HOACH-CHAY.md).

## 5. R5 — lượt lặp lại (mẫu chứng nhiễu) · **~40 phút, nên làm**

**Ai làm:** người chạy Run A, **ngay sau khi Run A xong**, trên **đúng VM đó**, trước khi xoá/đổi VM.

### 5.1 Để làm gì

Đo xem **bản thân phép đo nhiễu bao nhiêu** khi chạy lại cùng một gói trên cùng một máy. Không có số
này thì khi so Run A ↔ Run B, không phân biệt được "khác do OS" với "khác do chạy lại lần nữa".

Đã biết chắc có nhiễu thật: `Remote_IP_Address_Access` / `Remote_Port_Access` khớp **0%** với dữ liệu
tác giả do CDN xoay vòng (06 §12) — tức hai cột đó đổi **kể cả khi không đổi gì cả**. Còn 34 cột kia
nhiễu bao nhiêu thì chưa ai biết. R5 trả lời câu đó.

Dùng ở [13-THIET-KE-SCRIPT-SO-SANH.md](../../docs/3-thuc-nghiem/13-THIET-KE-SCRIPT-SO-SANH.md) §2, §8 — và cũng là số liệu
**tái lập** cho rubric 5 của YC (*"chạy lại cùng gói cho kết quả giống nhau X%"*), **đã có**: R5 chạy trên Run B (`src/results/runB2_*`), 20 gói chạy lại nguyên trạng, 0/20 đổi nhãn, |Δp| trung vị 0,0024, tối đa 0,0268.

> Ghi chú: các lệnh dưới dùng tên `runA2` cho Run A. Thực tế nhóm chạy R5 trên **Run B** (tên thư mục `runB2_*`); Run A chưa có bản R5 riêng.

### 5.2 Chọn 20 gói

Lấy **10 độc + 10 lành**, và chỉ lấy gói đã `status=success` ở Run A (gói cài lỗi cho trace suy biến,
đo nhiễu không có nghĩa). Lấy **nguyên văn dòng trong queue gốc** để giữ đúng `archive_path` + `sha256`.

```bash
# --- goi doc ---
head -1 work_queue_malicious.csv > q_r5_malicious.csv
awk -F, 'NR>1 && $6=="success"{print $1}' ../runs/runA_malicious/manifest.csv \
    | sort -u | head -10 > r5_pick_mal.txt
awk -F, 'NR==FNR{p[$1]=1; next} FNR>1 && p[$1]' r5_pick_mal.txt work_queue_malicious.csv \
    >> q_r5_malicious.csv

# --- goi lanh ---
head -1 selection/work_queue_benign.csv > q_r5_benign.csv
awk -F, 'NR>1 && $6=="success"{print $1}' ../runs/runA_benign/manifest.csv \
    | sort -u | head -10 > r5_pick_ben.txt
awk -F, 'NR==FNR{p[$1]=1; next} FNR>1 && p[$1]' r5_pick_ben.txt selection/work_queue_benign.csv \
    >> q_r5_benign.csv

wc -l q_r5_malicious.csv q_r5_benign.csv     # ky vong 11 va 11 (ke ca header)
```

> Đừng lấy 20 gói cùng một lớp — nhiễu có thể khác nhau giữa hai lớp (gói lành luôn tải mạng, gói độc
> thì không nhất thiết).

### 5.3 Chạy

**Giữ nguyên mọi biến như lúc chạy Run A**, chỉ đổi `HOST_OUT`. Sai chỗ này là R5 mất ý nghĩa, vì nó
phải khác Run A **đúng một thứ duy nhất: thời điểm chạy**.

```bash
export PY_SCORE=../venv-score/Scripts/python

# VM-M (dung VM cua Run A, khong phai VM-M20)
export VM_SSH=dysec@<ip-VM-M> CLASS=malicious PY_VM=/usr/bin/python3.12 \
       VM_NAME=VM-M HOST_OUT=../runs/runA2_malicious \
       HV_VM=<nhu luc chay Run A>   # hoac SNAPSHOT_CMD, giong Run A
bash trace/run_remote.sh q_r5_malicious.csv

# VM-B
export VM_SSH=dysec@<ip-VM-B> CLASS=benign PY_VM=/usr/bin/python3.12 \
       VM_NAME=VM-B HOST_OUT=../runs/runA2_benign
bash trace/run_remote.sh q_r5_benign.csv
```

### 5.4 Sau khi chạy

```bash
$PY_SCORE -m extractor.build_dataset ../runs/runA2_malicious ../runs/runA2_benign --output results/runA2_dataset.csv
$PY_SCORE -m train.score --artifact artifacts/pipeline_E0-clean_GB.pkl --input results/runA2_dataset.csv --output results/runA2_E0.csv
```

Gửi `../runs/runA2_*` về máy gộp cùng với `runA_*` (quy ước ở §0.5).

> **Tuỳ chọn:** làm thêm R5 trên VM 20.04 (`HOST_OUT=../runs/runB2_*`) để biết nhiễu ở môi trường đó có
> khác không. Thêm ~40 phút. Không bắt buộc — một phía đã đủ để trả lời "khác biệt A↔B có vượt nhiễu không".

## 6. Lượt đối chứng D2 (tùy chọn)

20-30 gói lành cài theo tên, để pip tự chọn wheel: `export FORCE_SDIST=0 HOST_OUT=../runs/runD2_benign`, rồi chạy
`run_remote.sh` với queue nhỏ. Cột `install_mode` trong manifest ghi `by_name`/`sdist_forced`.

## 7. Phân tích theo YC_R49

CI, phân tầng, phân loại lỗi, latency, static baseline, thí nghiệm cửa sổ, seed, data card: xem
[`../../11-KE-HOACH-CHAY.md`](../../docs/3-thuc-nghiem/11-KE-HOACH-CHAY.md) §10 (có đủ lệnh). Gói lành cần quét tĩnh trên host:

```bash
$PY_SCORE -m extractor.static_scan --fetch-benign selection/work_queue_benign.csv --out ../runs/static_benign.csv
```

`static_malicious.csv` do `download_selection.sh` sinh trong VM-M (chỉ chứa số/thẻ), kéo về `../runs/` cùng `work_queue_malicious.csv`.

