# Dựng VM từ đầu cho Run A và Run B

> Dựng **4 VM** từ ISO, trong đó **một bản được gửi sang máy bạn** để chạy Run A.
> Chạy xong phần này mới sang [src/trace/README.md](../../src/trace/README.md) để chạy thật.
> Ngày lập: 2026-11-21.

---

## 0. Tổng quan

| | Gói độc | Gói lành | OS | Ai chạy |
|---|---|---|---|---|
| **Run A** | VM-M | VM-B | Ubuntu **24.04** desktop | bạn (nhận máy từ mày) |
| **Run B** | VM-M20 | VM-B20 | Ubuntu **20.04.6** desktop | mày |

**Chỉ cài ISO 2 lần.** Mỗi OS dựng 1 VM "nền" rồi **Clone** ra 2 cái. Tức:

```
ISO 24.04  →  VM-BASE-24  →  clone  →  VM-M  +  VM-B     → gửi VM-BASE-24 cho bạn
ISO 20.04  →  VM-BASE-20  →  clone  →  VM-M20 + VM-B20
```

### Gửi gì cho bạn

Gửi **VM-BASE-24** (bản nền, **chưa** clone, **chưa** có archive độc, **chưa** cá nhân hoá) + file
`work_queue_malicious.csv`. Bạn tự clone và tự tải archive trên máy mình.

Lý do không gửi VM-M đã có sẵn archive:
- Gửi ~15 GB thay vì ~30 GB.
- **Không có file mã độc nào đi qua ổ cứng/USB của hai máy thật** — Defender cũng không quét trúng.
- SSH key và luật netguard của mày **không dùng được trên máy bạn** (IP host khác) → kiểu gì bạn cũng
  phải cấu hình lại, nên gửi bản nền là hợp lý nhất.

---

## 1. Chuẩn bị trên host

Tải 2 ISO **desktop**, kiến trúc **amd64**:

| OS | Ghi chú |
|---|---|
| Ubuntu 24.04.x desktop | bản mới nhất đều được, ghi lại số hiệu chính xác |
| Ubuntu 20.04.6 desktop | `releases.ubuntu.com/focal/` |

> Phải **cùng là desktop**. Nếu một bên server một bên desktop thì chênh lệch nhóm Filetop giữa A và B
> là do tiến trình nền của GUI, không phải do OS → hỏng phép so (05 §14.3).

Chỗ trống trên ổ: **~80 GB** cho 4 VM + snapshot.

---

## 2. Tạo VM (làm 2 lần, một cho mỗi ISO)

Cấu hình **phải giống hệt nhau giữa hai OS**:

| Mục | Giá trị |
|---|---|
| Memory | **4 GB** |
| Processors | **2** (2 × 1 core) |
| Disk | **40 GB**, *Split into multiple files* |
| Network Adapter | **NAT** |
| Virtualization engine | để trống cả 2 ô (bcc không cần) |

Lúc cài Ubuntu, chọn **giống nhau ở cả hai máy**:

- **Minimal installation**
- **Không** tick "Download updates while installing"
- **Không** tick driver bên thứ ba
- Tài khoản quản trị: đặt **cùng một tên** ở cả hai máy (vd `hoang`) — đây **không phải** user `dysec`

Ghi lại vào sổ (báo cáo cần): số hiệu ISO, vCPU, RAM, disk, chế độ mạng, các lựa chọn lúc cài.

---

## 3. Sau khi cài xong OS

```bash
sudo apt-get update
sudo apt-get install -y openssh-server open-vm-tools open-vm-tools-desktop
sudo reboot
ip -4 addr show | grep inet        # ghi lai IP cua VM
```

`open-vm-tools-desktop` là thứ cho **copy-paste và kéo-thả** giữa host và VM. Trên VMware còn phải bật:
**VM → Settings → Options → Guest Isolation → tick "Enable copy and paste" + "Enable drag and drop"**.

> ⚠️ Hai điều về gói này:
> 1. **Cài ở cả hai OS, trước khi snapshot `base`** — nó chạy daemon nền, có lọt vào Filetop/Opensnoop.
>    Một bên có một bên không thì chênh lệch A↔B có phần do nó, không phải do OS.
> 2. **Tắt copy-paste/drag-drop trên VM-M và VM-M20 trước khi chạy gói độc thật** (bỏ tick ở Guest
>    Isolation). Clipboard chung với máy đang chạy mã độc là bề mặt tấn công không cần thiết. Lúc chạy
>    thật mọi thứ đi qua `scp` rồi nên không cần tới nó nữa.

Copy thư mục script vào VM (kéo-thả hoặc `scp`), **không dùng shared folder**:

```
src/trace/      (ca thu muc)
src/extractor/  (ca thu muc)
src/selection/malicious_download_list.csv
```

---

## 4. Chạy setup

```bash
sudo bash setup_vm.sh
sudo apt-get install -y iptables-persistent     # chon Yes ca hai cau hoi

sudo mkdir -p /home/dysec/analysis
sudo cp -r trace/* extractor /home/dysec/analysis/
sudo cp malicious_download_list.csv /home/dysec/analysis/
sudo chown -R dysec:dysec /home/dysec/analysis
sudo chmod +x /home/dysec/analysis/*.sh
```

---

## 4b. 🔴 Chỉ VM 20.04: phải hạ kernel về 5.4 GA

**Đã kiểm chứng thật ngày 2026-11-21:** ISO 20.04.6 **desktop** cài kernel **HWE 5.15**, và
**`tcpstates-bpfcc` không biên dịch được** trên đó:

```
include/linux/bpf-netns.h:21:7: error: use of undeclared identifier 'BPF_SK_LOOKUP'
include/linux/bpf.h:220:49: error: invalid application of 'sizeof' to an incomplete type 'struct bpf_timer'
include/linux/filter.h:1525:44: error: use of undeclared identifier 'BPF_F_BROADCAST'
Exception: Failed to compile BPF module <text>
```

Nguyên nhân: bcc 0.12 (kho focal) không biết các kiểu/enum mới của kernel 5.15.
`filetop-bpfcc` và `opensnoop-bpfcc` **vẫn chạy** vì include ít header hơn — nên **đừng chỉ test 1 công
cụ rồi tưởng ổn**. Mất `tcpstates` là mất 8/36 feature ⇒ E0 không so A↔B được.

Hạ về **5.4 GA** — cũng chính là kernel của tác giả (05 ghi `kernel = 5.4.0-…`), nên vừa sửa lỗi vừa
khớp môi trường gốc hơn:

```bash
# 1. Cai kernel GA
sudo apt-get install -y linux-generic linux-headers-generic linux-tools-generic

# 2. Bat menu GRUB de chon kernel
sudo sed -i 's/^GRUB_TIMEOUT_STYLE=.*/GRUB_TIMEOUT_STYLE=menu/' /etc/default/grub
sudo sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=5/' /etc/default/grub
sudo update-grub && sudo reboot
# -> luc boot: Advanced options for Ubuntu -> chon Linux 5.4.0-xxx-generic
uname -r        # PHAI ra 5.4.0-xxx truoc khi lam buoc 3

# 3. Go han 5.15 de 5.4 thanh mac dinh (quay snapshot = reboot, khong ai chon GRUB duoc)
sudo apt-get remove --purge -y 'linux-image-5.15*' 'linux-headers-5.15*' 'linux-modules-5.15*' \
    linux-generic-hwe-20.04 linux-image-generic-hwe-20.04 linux-headers-generic-hwe-20.04
sudo apt-get autoremove --purge -y
sudo update-grub && sudo reboot

# 4. Test lai CA BA cong cu
sudo timeout 5 opensnoop-bpfcc -d 2
sudo timeout 8 filetop-bpfcc 3
sudo timeout 5 tcpstates-bpfcc        # tab khac: curl -sI https://pypi.org
```

> ⚠️ Ở bước 3, nếu apt báo sắp xoá kernel **đang chạy** thì dừng — nghĩa là bước 2 chưa boot vào 5.4.

## 4c. Giảm nhiễu nền (làm **giống hệt nhau** trên mọi VM)

Desktop chạy sẵn `update-notifier`, `unattended-upgrades`, `snapd` — chúng có thể bật lên **giữa lúc
đang trace** và bơm thêm I/O + traffic vào log của gói đang đo, khác nhau mỗi lần chạy (ảnh hưởng trực
tiếp tới phép đo nhiễu R5).

```bash
sudo systemctl disable --now unattended-upgrades apt-daily.timer apt-daily-upgrade.timer
sudo systemctl disable --now motd-news.timer 2>/dev/null
sudo snap refresh --hold 2>/dev/null || sudo snap set system refresh.metered=hold
```

**Phải áp y hệt cho cả 4 VM.** Một bên tắt một bên không thì chênh lệch A↔B có phần do mấy dịch vụ này.

## 5. Hai bước tay — dùng bản **persistent**

🔴 Đây là chỗ hay hỏng nhất. `sysctl -w` **không sống qua reboot**, mà quay snapshot = reboot ⇒ gói thứ
28 trở đi sẽ `syscalls=0` và dừng cả mẻ.

```bash
echo 'kernel.yama.ptrace_scope=0' | sudo tee /etc/sysctl.d/99-dysec.conf
sudo sysctl --system
cat /proc/sys/kernel/yama/ptrace_scope          # PHAI ra 0

echo 'dysec ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/dysec-bcc
sudo chmod 440 /etc/sudoers.d/dysec-bcc
```

---

## 6. Snapshot `base` rồi Clone

Đến đây VM đã cấu hình xong nhưng **chưa cá nhân hoá** (chưa SSH key, chưa netguard, chưa archive).

**Bản `base` chính là một trong hai máy** — chỉ clone **một lần**, không clone hai (tiết kiệm ~15 GB).

```
VM-BASE  →  doi ten thanh VM-B   (giu nguyen, co san snapshot "base")
         └─ Clone 1 lan  →  VM-M
```

Đề nghị để **base → VM-B** (gói lành) và **clone → VM-M** (gói độc): máy chạy mã độc là máy "dùng rồi
bỏ", còn máy gốc giữ lịch sử snapshot làm bản mẫu. Ngược lại cũng được, snapshot `base` revert về được.

```
VMware → Snapshot → Take Snapshot → ten: "base"
VMware → Manage → Clone → Full Clone → tu snapshot "base"
```

Đổi hostname cho khỏi lẫn:

```bash
sudo hostnamectl set-hostname vm-m        # hoac vm-b / vm-m20 / vm-b20
```

VMware tự đổi MAC nên hai máy sẽ có IP khác nhau. Ghi lại IP từng máy.

> **Nếu đây là VM-BASE-24 (máy gửi cho bạn):** dừng ở đây. **Đừng clone, đừng làm tiếp bước 7-9.**
> Nén cả thư mục VM lại và gửi. Bạn sẽ tự làm bước 7-9 trên máy mình.

---

## 7. SSH key (làm trên **máy host sẽ điều khiển VM đó**)

> ⚠️ **Không dùng được `ssh-copy-id`.** `setup_vm.sh` tạo `dysec` bằng `useradd -m -s /bin/bash dysec`,
> **không đặt mật khẩu**, nên `ssh-copy-id` không có gì để xác thực. Phải cài key tay như dưới.

**💻 Trên host, 1 lần:**
```bash
ssh-keygen -t ed25519 -f ~/.ssh/dysec_vm -N ""
```

**💻 → 🐧 với từng VM:**
```bash
# host
scp ~/.ssh/dysec_vm.pub dang@<ip-vm>:/tmp/
```
```bash
# trong VM
sudo mkdir -p /home/dysec/.ssh
sudo cp /tmp/dysec_vm.pub /home/dysec/.ssh/authorized_keys
sudo chown -R dysec:dysec /home/dysec/.ssh
sudo chmod 700 /home/dysec/.ssh
sudo chmod 600 /home/dysec/.ssh/authorized_keys
rm /tmp/dysec_vm.pub
```
```bash
# host - kiem
ssh -i ~/.ssh/dysec_vm dysec@<ip-vm> whoami      # phai ra "dysec", khong hoi gi
```

### 🔴 Bắt buộc: khai key trong `~/.ssh/config`

**Đã dính thật 2026-11-21.** `run_remote.sh` gọi `ssh`/`scp` **không có cờ `-i`** và không có biến để
truyền key:

```bash
SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=30)
vm()  { ssh -n "${SSH_OPTS[@]}" "$VM_SSH" "$@"; }
```

Key tên `dysec_vm` không phải tên mặc định (`id_ed25519`/`id_rsa`) ⇒ `BatchMode=yes` làm ssh **bỏ cuộc
im lặng** ⇒ script đợi 5 phút rồi báo `[DUNG] VM khong len lai sau 5 phut`, dù `ssh -i ...` thủ công
vẫn chạy ngon.

Sửa bằng `~/.ssh/config` trên host, **không sửa script** (sửa script là vi phạm quy tắc "không sửa
một phía" — hash sẽ lệch giữa máy A và máy B):

```bash
cat > ~/.ssh/config <<'EOF'
Host <IP_VM_M> <IP_VM_B>
    User dysec
    IdentityFile ~/.ssh/dysec_vm
    IdentitiesOnly yes
    StrictHostKeyChecking accept-new
EOF
chmod 600 ~/.ssh/config
```

Kiểm đúng cách `run_remote.sh` sẽ gọi — **không có `-i`**:

```bash
ssh -n -o BatchMode=yes -o ConnectTimeout=10 dysec@<IP_VM> hostname    # phai ra hostname
```

Lệnh này chạy được thì `run_remote.sh` mới chạy được.

Thêm vào `~/.ssh/config` cho đỡ gõ:

```
Host vm-m20
    HostName <ip-vm>
    User dysec
    IdentityFile ~/.ssh/dysec_vm
```

---

## 8. netguard

Tìm IP host **trên card VMnet8** (NAT), không phải IP LAN của máy thật:

```powershell
ipconfig        # tim "VMware Network Adapter VMnet8" -> IPv4, thuong 192.168.x.1
```

Trong VM (quyền admin, **không phải** `dysec`):

```bash
sudo cp /home/dysec/analysis/netguard.sh /root/
sudo bash /root/netguard.sh on <IP_HOST_VMNET8>
sudo bash /root/netguard.sh status      # phai ra NETGUARD ON
curl -sI https://pypi.org | head -1     # van phai ra duoc Internet
sudo netfilter-persistent save          # luu luat de song qua reboot
```

Rồi **thử SSH lại từ host**. Mất SSH thì vào console VM gõ `sudo bash /root/netguard.sh off`
và kiểm lại IP.

---

## 9. Tải archive (chỉ VM-M / VM-M20) rồi snapshot `clean`

Chạy **từ host qua SSH**, đừng `sudo su - dysec` — tránh bẫy `exit` không thoát được khi có stopped jobs:

```bash
ssh -i ~/.ssh/dysec_vm dysec@<ip-vm-M> \
  "bash ~/analysis/download_selection.sh ~/analysis/malicious_download_list.csv"
```

Kỳ vọng `Tai xong: 165 ok, 0 loi`. Gói nào lỗi thì lấy gói trong `reserve` thay vào cho đủ 135.

Kéo 3 file CSV về host (**archive `.tar.gz` ở lại trong VM**):

```bash
cd <thu muc src>
scp -i ~/.ssh/dysec_vm dysec@<ip-vm-M>:'~/analysis/work_queue_malicious*.csv' .
scp -i ~/.ssh/dysec_vm dysec@<ip-vm-M>:'~/analysis/static_malicious.csv' ../runs/
```

### Checklist bắt buộc trước khi snapshot `clean`

- [ ] `cat /proc/sys/kernel/yama/ptrace_scope` = `0`
- [ ] `sudo bash /root/netguard.sh status` = `NETGUARD ON`, mà `curl -sI https://pypi.org` vẫn được
- [ ] bằng user `dysec`: `sudo -n /usr/sbin/iptables -S DYSEC_OUT` chạy được
- [ ] `which tcpstates-bpfcc filetop-bpfcc opensnoop-bpfcc` → đủ 3
- [ ] SSH từ host vào được, không hỏi mật khẩu
- [ ] (VM-M) archive đã tải xong, `work_queue_malicious.csv` đã copy về host
- [ ] (chỉ VM-M20 / Run B) `uname -r`, `/usr/bin/python3.8 -V`, `ls -d /usr/lib/python3.8/dist-packages`

Xong hết → tắt VM → **Take Snapshot → tên `clean`**.

VM-B / VM-B20 làm y hệt nhưng **bỏ phần tải archive**.

---

## 10. Bàn giao máy Run A cho bạn

### Mày gửi

| Gửi gì | Cách |
|---|---|
| Thư mục VM-BASE-24 (sau bước 6, chưa clone) | nén `.7z`/`.zip`, ~15 GB, qua ổ cứng ngoài |
| `work_queue_malicious.csv` | file text nhỏ, gửi qua chat/mail — **sinh từ VM-M20 của mày ở bước 9** |
| Repo này (thư mục gốc) | nếu bạn chưa có bản mới nhất |

### Bạn làm khi nhận

1. Mở VM trong VMware, chọn **"I Copied It"** khi được hỏi.
2. **Clone** thành VM-M và VM-B (bước 6), đổi hostname.
3. Làm **bước 7** (SSH key của **máy bạn**) và **bước 8** (IP VMnet8 của **máy bạn**) trên cả 2 máy.
4. Trên VM-M: làm **bước 9** — tự tải archive bằng `download_selection.sh`.
5. **Dùng `work_queue_malicious.csv` của mày**, không dùng file queue mà `download_selection.sh` vừa
   sinh ra trên máy bạn. Nếu registry đã đổi file, `trace_one.sh` sẽ báo `bad_input` — đúng điều ta muốn,
   vì gói đó không còn ghép cặp A↔B được nữa.
6. Snapshot `clean` theo checklist §9.

> SSH key và luật netguard **không mang theo được** vì IP host hai máy khác nhau — nên bước 7-8 bắt buộc
> phải làm lại, đó cũng là lý do bản gửi đi dừng ở bước 6.

---

## 10b. Bản rút gọn — toàn bộ lệnh dựng `base`

> Đây là **chuỗi lệnh đã chạy thành công thật** trên VM 20.04 ngày 2026-11-21, viết lại cho gọn.
> Dùng cho **cả 24.04 lẫn 20.04**; chỗ nào khác nhau đã ghi rõ.
> Ký hiệu: 💻 = chạy trên **host** (Git Bash) · 🐧 = chạy **trong VM**.

### B0. Cài OS — giữ y hệt nhau ở mọi VM

VMware: **4 GB RAM · 2 processors × 1 core · 40 GB disk (split) · NAT · Virtualization engine để trống**.

Lúc cài Ubuntu: **Minimal installation** · **không** tick "Download updates while installing" ·
**không** tick driver bên thứ ba · tài khoản quản trị **cùng tên** ở mọi máy (vd `dang`).

### B1. 🐧 Gói nền + copy-paste giữa host và VM

```bash
sudo apt-get update
sudo apt-get install -y openssh-server open-vm-tools open-vm-tools-desktop
sudo reboot
```

Bật thêm ở VMware: **VM → Settings → Options → Guest Isolation** → tick *copy and paste* + *drag and drop*.

```bash
ip -4 addr show | grep "inet " | grep -v 127.0.0.1    # ghi lai IP
```

Kiểm SSH — **24.04 khác 20.04 chỗ này**:

| | Lệnh kiểm |
|---|---|
| 20.04 | `systemctl is-active ssh` → `active` |
| **24.04** | `systemctl is-active ssh.socket` → `active`. `ssh.service` báo **`inactive` là bình thường** vì 24.04 dùng **socket activation** — service chỉ bật khi có kết nối tới |

```bash
systemctl is-active ssh.socket
ss -tlnp | grep ':22'
sudo systemctl enable --now ssh.socket    # neu chua active
```

Phép kiểm thật là SSH từ host vào được: `ssh dang@<IP_VM> whoami`.

### B2. 💻 Đưa script vào VM bằng `scp` (đừng kéo-thả)

> Kéo-thả thư mục hay lỗi *"Operation not supported"* và copy thiếu file — đã dính thật.

```bash
cd <thu-muc-repo>/src
ls trace extractor selection/malicious_download_list.csv     # xac nhan truoc khi gui
scp -r trace extractor selection/malicious_download_list.csv dang@<IP_VM>:~/DySec/
sha256sum trace/*.sh trace/*.py                              # LUU LAI de doi chieu
```

### B3. 🐧 Đối chiếu hash — không được bỏ

```bash
cd ~/DySec && sha256sum trace/*.sh trace/*.py
```

9 dòng phải trùng khít với B2. Lệch dòng nào thì `scp` lại riêng file đó.

### B4. 🐧 Cài môi trường

```bash
cd ~/DySec
sudo bash trace/setup_vm.sh
sudo apt-get install -y iptables-persistent        # chon Yes ca 2 cau hoi
```

### B5. 🐧 Chép sang thư mục làm việc của `dysec`

```bash
sudo mkdir -p /home/dysec/analysis
sudo cp trace/*.sh trace/*.py /home/dysec/analysis/
sudo cp -r extractor /home/dysec/analysis/
sudo cp malicious_download_list.csv /home/dysec/analysis/
sudo chown -R dysec:dysec /home/dysec/analysis
sudo chmod +x /home/dysec/analysis/*.sh
ls /home/dysec/analysis
```

### B6. 🐧 **CẢ HAI BẢN** — hạ kernel về GA

> 🔴 **Quy tắc:** `bcc` trong kho distro được build cho **kernel GA** của distro đó. ISO desktop lại cài
> **kernel HWE** (mới hơn) ⇒ BPF không biên dịch được. **Đã dính thật trên cả hai bản** (2026-11-21):

| Bản | ISO cài kernel | Đích cần | bcc | Công cụ chết |
|---|---|---|---|---|
| 20.04.6 | HWE **5.15** | **5.4 GA** | 0.12 | `tcpstates` |
| 24.04.x | HWE **6.14+** | **6.8 GA** | 0.29.1 | `filetop` **và** `tcpstates` |

Công cụ chết **khác nhau giữa hai bản** — nên bắt buộc test cả 3, đừng thấy `opensnoop` chạy mà tưởng ổn.
Nguyên văn lỗi: §4b.

```bash
uname -r        # ghi lai dang chay gi

sudo apt-get install -y linux-generic linux-headers-generic linux-tools-generic
sudo sed -i 's/^GRUB_TIMEOUT_STYLE=.*/GRUB_TIMEOUT_STYLE=menu/' /etc/default/grub
sudo sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=5/' /etc/default/grub
sudo update-grub && sudo reboot
# boot: Advanced options for Ubuntu -> chon kernel GA (5.4.0-xxx hoac 6.8.0-xxx)

uname -r        # PHAI ra ban GA TRUOC khi go

# Go metapackage HWE roi autoremove (an toan hon dung wildcard)
sudo apt-get remove --purge -y linux-generic-hwe-20.04 linux-image-generic-hwe-20.04 linux-headers-generic-hwe-20.04    # 20.04
sudo apt-get remove --purge -y linux-generic-hwe-24.04 linux-image-generic-hwe-24.04 linux-headers-generic-hwe-24.04    # 24.04
sudo apt-get autoremove --purge -y
sudo update-grub && sudo reboot
```

> ⚠️ Nếu apt báo sắp xoá kernel **đang chạy** thì dừng — nghĩa là chưa boot vào bản GA.
> Phải gỡ hẳn HWE chứ không chỉ chọn tay trong GRUB: lúc chạy thật, quay snapshot = reboot,
> không ai ngồi chọn được.

```bash
sudo apt-get install -y linux-generic linux-headers-generic linux-tools-generic
sudo sed -i 's/^GRUB_TIMEOUT_STYLE=.*/GRUB_TIMEOUT_STYLE=menu/' /etc/default/grub
sudo sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=5/' /etc/default/grub
sudo update-grub && sudo reboot
# boot: Advanced options for Ubuntu -> Linux 5.4.0-xxx-generic
uname -r        # PHAI ra 5.4.0-xxx TRUOC khi chay tiep

sudo apt-get remove --purge -y 'linux-image-5.15*' 'linux-headers-5.15*' 'linux-modules-5.15*' \
    linux-generic-hwe-20.04 linux-image-generic-hwe-20.04 linux-headers-generic-hwe-20.04
sudo apt-get autoremove --purge -y
sudo update-grub && sudo reboot
```

### B7. 🐧 Tắt nhiễu nền

```bash
sudo systemctl disable --now unattended-upgrades apt-daily.timer apt-daily-upgrade.timer
sudo systemctl disable --now motd-news.timer 2>/dev/null
sudo snap refresh --hold 2>/dev/null || sudo snap set system refresh.metered=hold
```

### B8. 🐧 Hai bước tay — bản **persistent**

```bash
echo 'kernel.yama.ptrace_scope=0' | sudo tee /etc/sysctl.d/99-dysec.conf
sudo sysctl --system

echo 'dysec ALL=(ALL) NOPASSWD: ALL' | sudo tee /etc/sudoers.d/dysec-bcc
sudo chmod 440 /etc/sudoers.d/dysec-bcc
```

### B9. 🐧 Nghiệm thu `base` — 6 dòng phải đúng hết

```bash
. /etc/os-release && echo "$PRETTY_NAME" && uname -r
cat /proc/sys/kernel/yama/ptrace_scope
sudo -u dysec sudo -n /usr/sbin/iptables -L -n >/dev/null && echo "sudoers OK"
which tcpstates-bpfcc filetop-bpfcc opensnoop-bpfcc
ls /boot/vmlinuz*
ls /home/dysec/analysis
```

| Dòng | Phải ra |
|---|---|
| OS + kernel | 24.04: `Ubuntu 24.04.x` + `6.8.x` — 20.04: `Ubuntu 20.04.6 LTS` + **`5.4.0-xxx`** |
| ptrace_scope | `0` |
| sudoers | `sudoers OK` |
| which | **đủ 3 đường dẫn** |
| vmlinuz | 20.04: chỉ còn 5.4, không còn 5.15 |
| analysis | đủ script + `extractor/` + `malicious_download_list.csv` |

Và **bắt buộc chạy thử cả 3 công cụ** — `which` thấy file không có nghĩa là nạp được BPF:

```bash
sudo timeout 5 opensnoop-bpfcc -d 2
sudo timeout 8 filetop-bpfcc 3
sudo timeout 5 tcpstates-bpfcc        # tab khac: curl -sI https://pypi.org
```

Cả 3 phải in header + chạy im, **không có `Failed to compile BPF module`**.

> ⚠️ Đừng chỉ test `filetop` rồi tưởng ổn — trên 20.04/kernel 5.15, `filetop` và `opensnoop` chạy
> bình thường trong khi `tcpstates` chết. Mất `tcpstates` là mất 8/36 feature.

### B10. Snapshot `base`

```bash
sudo shutdown -h now
```

VMware (VM đang tắt): **Snapshot → Take Snapshot → tên `base`**.

➡️ Máy gửi cho người khác: **dừng ở đây**, nén và gửi. Người nhận làm tiếp §7-§9 + §10.
➡️ Máy của mình: đi tiếp **§6** (Clone) rồi §7-§9.

## 11. Xong rồi thì sang đâu

| Việc | Đọc |
|---|---|
| Quy tắc chạy song song, bẫy thường gặp | [trace/README.md §0](../../src/trace/README.md) |
| venv chấm điểm + self-test 0.9809 | README §2 |
| Pilot 5+5 (**B pilot trước**) | README §0.2, §2 |
| Chạy Run A | README §2 |
| Chạy Run B | README §4 |
| R5 (người chạy A làm, sau Run A) | README §5 |

**Thứ tự giữa hai người:** mày tải archive + sinh queue → gửi queue cho bạn → **mày pilot Run B trước**
→ bạn pilot Run A → cả hai chạy full song song.
