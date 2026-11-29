# Phân tích bài báo DySec — Hồ sơ tái lập

> **Tài liệu này là gì:** toàn bộ thông tin đã trích xuất và phân tích từ **duy nhất bài báo gốc** (chưa đọc repo `DySec/`, chưa đọc dataset `QUT-DV25/`).
> **Mục đích:** làm cơ sở kỹ thuật để tái lập lại DySec.
> **Trạng thái:** đã hoàn tất bước thu thập thông tin từ bài báo.
> **Ngày lập:** 2026-11-20

---

## MỤC LỤC

- [0. Thông tin bài báo](#0-thông-tin-bài-báo)
- [0.5. Từ điển thuật ngữ](#05-từ-điển-thuật-ngữ--tra-nhanh)
- [1. Tổng quan pipeline 4 pha](#1-tổng-quan-pipeline-4-pha)
- [2. Pha (i) — Thu thập và xác thực dataset](#2-pha-i--thu-thập-và-xác-thực-dataset)
- [3. Pha (ii) — Trích xuất trace động bằng eBPF](#3-pha-ii--trích-xuất-trace-động-bằng-ebpf)
- [4. Không gian đặc trưng: 62 → 36](#4-không-gian-đặc-trưng-62--36)
- [5. Pha (iii) — Tiền xử lý, chọn feature, huấn luyện](#5-pha-iii--tiền-xử-lý-chọn-feature-huấn-luyện)
- [6. Kết quả gốc (để đối chiếu)](#6-kết-quả-gốc-để-đối-chiếu-khi-tái-lập)
- [7. Pha (iv) — Phát hiện real-time](#7-pha-iv--phát-hiện-real-time)
- [8. Những phát hiện quan trọng khi đọc kỹ](#8-những-phát-hiện-quan-trọng-khi-đọc-kỹ)
- [9. Các mâu thuẫn số liệu trong bài](#9-các-mâu-thuẫn-số-liệu-trong-bài--đừng-cố-đuổi-theo)
- [10. Các lỗ hổng bài báo không làm rõ (G1–G19)](#10-các-lỗ-hổng-bài-báo-không-làm-rõ)
- [11. Rủi ro phương pháp luận](#11-rủi-ro-phương-pháp-luận-cần-kiểm-soát-khi-tái-lập)
- [12. Tái lập trên máy x86_64 (không có Raspberry Pi)](#12-tái-lập-trên-phần-cứng-x86_64-không-có-raspberry-pi)
- [13. Bốn biến môi trường phải tự chốt](#13-bốn-biến-môi-trường-phải-tự-chốt-không-có-trong-bài)
- [14. Tài nguyên & đầu mối](#14-tài-nguyên--đầu-mối)
- [15. Việc cần làm tiếp](#15-việc-cần-làm-tiếp)

---

## 0. Thông tin bài báo

| Mục | Nội dung |
|---|---|
| Tiêu đề | DySec: A Machine Learning-based Dynamic Analysis for Detecting Malicious Packages in PyPI Ecosystem |
| Tác giả | Sk Tanzir Mehedi, Chadni Islam, Gowri Ramachandran, Raja Jurdak |
| Đơn vị | Queensland University of Technology (QUT) — Trusted Networks Lab; Edith Cowan University |
| Mã số | arXiv 2503.00324v1 [cs.CR], 01/03/2025 |
| Tác giả liên hệ | Sk Tanzir Mehedi — tanzir.mehedi@hdr.qut.edu.au |
| Website | https://dysec.io (công bố **danh sách** package đã dùng) |

**Ý tưởng cốt lõi của bài, nói một câu:** thay vì đọc mã nguồn hay metadata của package để đoán nó có độc hay không, DySec **cài thử package trong môi trường cách ly rồi quan sát nó làm gì** (mở file nào, gọi ra mạng nào, chạy lệnh gì), biến các hành vi đó thành 36 con số, rồi đưa cho máy học phân loại.

---

## 0.5. Từ điển thuật ngữ — tra nhanh

| Thuật ngữ | Giải thích ngắn |
|---|---|
| **PyPI** | Kho package Python chính thức. Khi gõ `pip install X`, pip tải X từ đây. |
| **Package / gói** | Một thư viện Python đóng gói lại để phát hành. |
| **sdist** (source distribution) | Bản phát hành **dạng mã nguồn**, đuôi `.tar.gz` hoặc `.zip`. Khi cài, pip **CHẠY file `setup.py`** trong đó → code của tác giả được thực thi trên máy mình. |
| **wheel** | Bản phát hành **đã build sẵn**, đuôi `.whl`. Khi cài, pip chỉ giải nén và copy, **KHÔNG chạy code nào**. |
| **venv** | Môi trường Python ảo — một thư mục chứa riêng bộ thư viện, để cài gói mà không đụng tới Python hệ thống. |
| **Dependency** | Gói phụ thuộc. Gói A cần gói B thì B là dependency của A. **Direct** = A khai báo trực tiếp; **Indirect** = B lại cần C, thì C là indirect của A. |
| **Typosquatting** | Đặt tên gói độc gần giống gói thật để ăn theo lỗi gõ sai. Ví dụ `python3-dateutil` nhái `python-dateutil`. |
| **Dependency confusion** | Lừa pip tải nhầm gói độc trên kho công khai thay vì gói nội bộ cùng tên. |
| **Payload** | Phần mã độc thật sự — thứ sẽ gây hại khi được kích hoạt. |
| **Exfiltration** | Tuồn dữ liệu ra ngoài (mật khẩu, khoá AWS…) tới máy chủ của kẻ tấn công. |
| **C2** (Command-and-Control) | Máy chủ điều khiển của kẻ tấn công. Máy nạn nhân gọi về đây để nhận lệnh. |
| **Install-time** | Khoảng thời gian **trong lúc `pip install` đang chạy**. DySec chỉ quan sát giai đoạn này. |
| **Runtime** | Khoảng thời gian sau khi cài xong, lúc chương trình thật sự chạy. DySec **không** quan sát giai đoạn này. |
| **Syscall** (system call / lời gọi hệ thống) | Cách **duy nhất** một chương trình nhờ nhân Linux làm việc: mở file, đọc/ghi, gửi gói tin, tạo tiến trình. Theo dõi syscall ≈ xem nhật ký mọi việc chương trình đã nhờ hệ điều hành làm. |
| **eBPF** | Công nghệ cho phép nhúng chương trình nhỏ vào **nhân Linux** để quan sát mọi hoạt động theo thời gian thực, **không cần sửa hay biên dịch lại nhân**. Đây là "camera giám sát" của DySec. |
| **Probe** | Một điểm "gắn cảm biến" vào sự kiện cụ thể trong nhân. Ví dụ probe `opensnoop` kêu lên mỗi khi có ai mở file. |
| **bcc / bpftrace** | Bộ công cụ sẵn có để viết và chạy chương trình eBPF mà không cần code C tay. |
| **Trace** | Bản ghi lại chuỗi hành vi quan sát được. |
| **ARM64 / x86_64** | Hai kiến trúc CPU khác nhau. Raspberry Pi dùng ARM64, PC/laptop thường dùng x86_64. **Danh sách syscall của hai kiến trúc này KHÁC nhau** — đây là điểm then chốt ở §8.1. |
| **ABI** | "Hợp đồng" giữa chương trình và nhân: syscall nào tồn tại, đánh số bao nhiêu. ARM64 và x86_64 có ABI khác nhau. |
| **ENOENT** | Mã lỗi "file không tồn tại". Thấy nhiều lỗi này liên tiếp = chương trình đang **dò tìm** file (hành vi trinh sát). |
| **Port 6667** | Cổng mạng mặc định của IRC — kênh chat cũ, hay bị malware dùng làm C2. |
| **CDN** | Mạng phân phối nội dung. PyPI dùng Fastly/CloudFront nên IP tải gói về là IP của CDN. |
| **n-gram** | Cắt một chuỗi dài thành các đoạn **n phần tử liên tiếp**. Ví dụ chuỗi `A→B→C→D` với n=3 cho ra `A→B→C` và `B→C→D`. Dùng để biến chuỗi syscall thành con số đếm được. |
| **Feature / đặc trưng** | Một con số mô tả một khía cạnh của mẫu. 36 feature = mỗi package được mô tả bằng 36 con số. |
| **Pearson correlation (r)** | Đo hai đại lượng có biến thiên cùng nhau không, giá trị từ -1 đến 1. \|r\| gần 1 = hai feature **nói cùng một điều** → giữ cả hai là thừa. |
| **Feature importance** | Điểm đo mức đóng góp của một feature vào quyết định của model. Càng cao càng quan trọng. |
| **Min-Max normalization** | Ép mọi giá trị về khoảng [0, 1]. Cần làm vì có feature chạy từ 1 đến 10.000, feature khác chỉ từ 0 đến 5 — không chuẩn hoá thì model thiên vị feature số to. |
| **RF / DT / SVM / GB** | Bốn thuật toán phân loại: Random Forest (rừng cây quyết định), Decision Tree (một cây), Support Vector Machine (tìm mặt phẳng chia hai lớp), Gradient Boosting (xếp chồng nhiều cây yếu). |
| **Train / Validation / Test** | Chia dữ liệu 3 phần: **train** để model học, **validation** để tinh chỉnh tham số, **test** để chấm điểm cuối (model chưa từng thấy). |
| **Stratified k-fold CV** | Chia dữ liệu thành k phần, luân phiên lấy 1 phần làm test. "Stratified" = mỗi phần giữ đúng tỉ lệ lành/độc như ban đầu. |
| **TP / TN / FP / FN** | **TP**: độc, đoán đúng là độc. **TN**: lành, đoán đúng là lành. **FP** (báo động giả): lành nhưng bị kết tội độc. **FN** (bỏ lọt): độc nhưng bị cho qua — **nguy hiểm nhất**. |
| **Precision** | Trong số bị kết tội độc, bao nhiêu % thật sự độc. Cao = ít báo động giả. |
| **Recall** | Trong số thật sự độc, bắt được bao nhiêu %. Cao = ít bỏ lọt. |
| **F1 Score** | Trung bình điều hoà của Precision và Recall — một con số cân bằng cả hai. **Luôn nằm giữa hai giá trị đó.** |
| **ROC AUC** | Điểm từ 0.5 đến 1 đo khả năng phân biệt hai lớp. 1 = hoàn hảo, 0.5 = đoán mò. |
| **Weighted average** | Khi tính metric cho bài toán 2 lớp, lấy trung bình có trọng số theo số lượng mẫu mỗi lớp. |
| **PEP 517 / build isolation** | Khi cài sdist, pip mặc định tạo một môi trường tạm riêng để build, và **tải thêm `setuptools`/`wheel` từ mạng** vào đó. Việc này sinh thêm traffic mạng không liên quan tới gói đang xét. |
| **PEP 668 / externally-managed** | Ubuntu 24.04 cấm `pip install` vào Python hệ thống → bắt buộc phải dùng venv. |
| **Backtracking resolver** | Thuật toán giải phụ thuộc mới của pip (từ bản 20.3). Khi gặp xung đột phiên bản nó **thử lui thử tới nhiều phiên bản** → tạo ra NHIỀU request mạng hơn thuật toán cũ. |
| **cgroup** | Cơ chế Linux gom nhóm tiến trình lại để quản lý/giới hạn/lọc. Dùng để bảo eBPF "chỉ theo dõi nhóm này thôi". |
| **BTF** | Thông tin mô tả kiểu dữ liệu bên trong nhân. Công cụ bcc **cần có BTF** mới chạy được; nhân WSL2 thường thiếu. |
| **Hypervisor** | Phần mềm chạy máy ảo (Hyper-V, VMware, VirtualBox). |
| **Kernel riêng** | Mỗi máy ảo có nhân Linux của riêng nó. Container thì **dùng chung** nhân với máy chủ — đây là lý do container không dùng được ở đây (§12.4). |
| **HPC** | Cụm máy tính hiệu năng cao. |
| **SSH / scp** | Giao thức đăng nhập từ xa / lệnh copy file qua SSH. |
| **VirusTotal** | Dịch vụ quét một file bằng ~62 phần mềm diệt virus cùng lúc. |

---

## 1. Tổng quan pipeline 4 pha

```
Pha (i)   Thu thập & xác thực dataset
          gói độc (từ threat feed) + gói lành (từ PyPI, tìm bằng so khớp tên)
                     │  14,271 gói (7,127 độc / 7,144 lành)
                     ▼
Pha (ii)  Trích xuất trace động — eBPF trên cụm Raspberry Pi, 120 giây/gói
                     │  4 file log/gói → 6 nhóm trace
                     ▼
Pha (iii) Tiền xử lý → mã hoá → chọn đặc trưng (62→36) → huấn luyện 4 model
                     │  chọn Random Forest
                     ▼
Pha (iv)  Phát hiện real-time trên gói chưa từng thấy → báo cho PyPI
```

**Bốn lớp tấn công DySec nhắm tới** (lặp lại xuyên suốt bài):

| Tên trong bài | Nghĩa dễ hiểu |
|---|---|
| Typosquatting | đặt tên nhái gói thật để ăn theo lỗi gõ sai |
| Covert remote access activation | lén mở cửa hậu cho kẻ tấn công điều khiển máy từ xa |
| Dynamic payload generation | mã độc **không nằm sẵn trong file**, mà được **sinh ra lúc cài** từ chuỗi đã mã hoá → đọc mã nguồn không thấy gì |
| Multiphase attack sequences | tấn công nhiều giai đoạn, mỗi giai đoạn trông vô hại, ghép lại mới độc |

**Ví dụ malware được bài nêu đích danh** (dùng làm mẫu kiểm thử khi tái lập):

| Package | Hành vi | Ref |
|---|---|---|
| `Zebo-0.1.0` | chụp màn hình định kỳ rồi upload lên máy chủ kẻ tấn công | [18] |
| `python3-dateutil` | nhái tên `dateutil`, đánh cắp mật khẩu + token đăng nhập | [27] |
| `phpass` | sinh payload ngay lúc cài từ chuỗi đã mã hoá, tuồn khoá AWS ra ngoài | [26] |
| `Pymafka` | bật keylogger ngay sau khi cài, thả Cobalt Strike (macOS/Windows/Linux) | [30] |

---

## 2. Pha (i) — Thu thập và xác thực dataset

### 2.1 Tập gói độc (7,127)

**Nguồn:** Section III chỉ ghi chung chung là *"security blogs, threat intelligence feeds, and third-party repositories"* (blog bảo mật, nguồn tin tình báo mối đe doạ, kho bên thứ ba).

**Nhưng Section I nói rõ hơn:**
> *"Recent reports up to July 2024 have identified **7,127 PyPI packages (1.2%)** as malicious [11]–[14]"*

Con số 7,127 **trùng khít** với kích thước tập độc của họ ⇒ tập gói độc của DySec chính là **toàn bộ quần thể malware PyPI đã biết tính đến 07/2024**, tổng hợp từ 4 nguồn:

| Ref | Nguồn |
|---|---|
| [11] | Snyk Security — cơ sở dữ liệu lỗ hổng |
| [12] | NIST NVD — cơ sở dữ liệu lỗ hổng quốc gia Mỹ |
| [13] | VirusTotal (tài khoản `tanzirmehedi.qut`) |
| [14] | Black Duck / Synopsys SCA |

**Khoảng thời gian dataset gốc:** 11/2021 – 06/2024.

**Xác thực "thật sự độc hại"** — phải thoả **đồng thời 2 điều kiện**:
1. Quét qua **VirusTotal Academic API** với **62 phần mềm diệt virus** (Kaspersky, McAfee…) và bị gắn cờ
2. Xác nhận gói **không còn tồn tại trên PyPI** qua PyPI official API — *đã bị gỡ ⇒ bằng chứng là nó độc*

### 2.2 Tập gói lành (7,144)

Malware thường bắt chước tên và metadata của gói thật. Nên để tìm "gói lành tương ứng" cho mỗi gói độc, họ dùng **4 thuật toán đo độ giống nhau** trên tên + metadata:

| Thuật toán | Đo cái gì |
|---|---|
| String Matching (SM) | khớp chuỗi trực tiếp |
| Levenshtein Similarity (LS) | cần sửa bao nhiêu ký tự để biến chuỗi này thành chuỗi kia |
| Jaccard Similarity (JS) | tỉ lệ phần tử chung trên tổng phần tử của hai tập |
| Cosine Similarity (CS) | góc giữa hai vector văn bản — càng nhỏ càng giống |

Gói lành tìm được sau đó **lại được VirusTotal xác nhận là sạch**.

→ **Dataset gộp: 14,271 gói** (tỉ lệ gần 1:1).

### 2.3 Phân rã theo kết cục cài đặt (Table II)

88% cài thành công, 12% lỗi hoặc bất thường. Họ **cố ý giữ lại cả các ca cài thất bại**, vì một gói làm treo máy hay đòi xác thực bất ngờ thì bản thân nó đã là mối đe doạ.

| Nhóm | Kết cục khi cài | Độc | Lành |
|---|---|---|---|
| **Bình thường** | Cài thành công | 6,184 | 6,352 |
| | Không sinh được metadata | 288 | 232 |
| | Thiếu file setup | 161 | **0** |
| | Build wheel thất bại | 231 | 321 |
| **Tương thích** | Không tìm thấy bản phân phối phù hợp | 73 | 149 |
| | Đòi phiên bản khác | 121 | 53 |
| | Thiếu phiên bản gói | 10 | **0** |
| | Đòi xác thực bất ngờ | 7 | **0** |
| | Thiếu module cài đặt | 23 | **0** |
| | Tên file Unicode lạ | 2 | **0** |
| **Hệ thống** | Treo máy | 19 | **0** |
| | Chờ vô hạn | 4 | **0** |
| | Tắt máy | 1 | **0** |
| | Lặp phiên bản vô hạn | 3 | **0** |
| | Đòi cài sẵn phần mềm nền | **0** | 37 |
| | **TỔNG** | **7,127** | **7,144** |

> 📌 Để ý cột có số **0**: có 9 loại kết cục **chỉ xảy ra với gói độc**. Đây là nguồn rủi ro rò rỉ nhãn — xem §11.1.

---

## 3. Pha (ii) — Trích xuất trace động bằng eBPF

### 3.1 Môi trường (Section IV.A)

| Thành phần | Cấu hình |
|---|---|
| Thiết bị thực thi | **16 × Raspberry Pi 4** |
| Hệ điều hành | Ubuntu 24.04 LTS (bài viết nhầm thành "24.4") |
| Nhân Linux | `6.8.0-1012-raspi` — **kiến trúc ARM64** |
| Python | 3.8 – 3.12, mỗi gói một **venv riêng** |
| Mạng | riêng tư, cách ly, có router + switch riêng |
| Bộ công cụ eBPF | `bcc-tools`, `bpftool`, `bpftrace` |
| Cụm huấn luyện ML | HPC: CPU 16 nhân, GPU NVIDIA A100, RAM 128 GB |

### 3.2 Algorithm 1 — quy trình thực thi

**Bước 1 — Chuẩn bị:** tạo venv ở máy điều khiển; cấu hình danh sách 16 thiết bị `D = [(host, user, key)]`; nạp bộ biên dịch eBPF.

**Bước 2 — Phân phối gói:** với mỗi gói `πj`:
- **chỉ nhận file `.zip` / `.tar.gz`**, định dạng khác thì bỏ qua
- tách `(tên, phiên bản)` từ **tên file**
- chọn ngẫu nhiên 1 máy Pi: `dk ← D[rand(|D|)]`
- kết nối SSH rồi `scp πj → dk:/tmp/namej`

**Bước 3 — Thu trace (phần lõi):**
```bash
# tạo và kích hoạt môi trường ảo
python -m venv namej && activate namej

# bật 4 bộ theo dõi chạy nền — cửa sổ quan sát 120 giây
filetop     > /traces/namej_filetop.log 2>&1 &   # ai đọc/ghi file nào, bao nhiêu byte
opensnoop   > /traces/namej_opens.log   2>&1 &   # ai mở file/thư mục nào
tcpconnect  > /traces/namej_tcps.log    2>&1 &   # ai kết nối ra IP/port nào
syscall     > /traces/namej_syscall.log 2>&1 &   # mọi lời gọi hệ thống

# cài đặt gói
pip install /namej | tee namej_inst.log

# kiểm tra kết quả
pip list | grep namej   → status = Success / Failed (ghi _err.log)

# tắt bộ theo dõi
kill filetop opensnoop tcpconnect syscall
```

**Bước 4 — Gom dữ liệu:** `scp` các file trace về máy điều khiển; ghi `tên,phiên bản,trạng thái,thiết bị → Traces/data.csv`; dọn `rm -rf /tmp/namej /opt/namej`.

Môi trường bị hỏng do cài lỗi → **bỏ đi và cài lại trong môi trường mới**.

### 3.3 Hai kết luận quan trọng rút ra từ Algorithm 1

#### (a) Mọi gói — lành lẫn độc — đều là sdist (`.tar.gz` / `.zip`)

Bộ lọc ở dòng 8 **không phân biệt nhãn**, và nó chạy trên thư mục `Package/` đã gộp cả hai lớp. Bằng chứng củng cố:

| Bằng chứng | Nguồn | Ý nghĩa |
|---|---|---|
| `/tmp/pip-wheel-pzrcqrtt/1337z-4.4.7-py3-none-any.whl` | Appendix A1 | thư mục `pip-wheel-XXXX` **chỉ sinh ra khi pip build wheel TỪ sdist** |
| "pip reads **setup.py** for metadata, **MANIFEST.in**" | Appendix A1 | hai file này **chỉ có trong sdist**, wheel không có |
| "Build wheel thất bại" 231/321 | Table II | phải có bước *build* ⇒ đầu vào là sdist |
| "Thiếu file setup" 161/0 | Table II | lại là đặc điểm của sdist |

**Vì sao bắt buộc phải là sdist:** wheel **không thực thi code lúc cài** — pip chỉ giải nén rồi copy. Không có sdist ⇒ `setup.py` không chạy ⇒ không có hành vi install-time nào để quan sát ⇒ toàn bộ ý tưởng DySec sụp đổ.

#### (b) Gói mục tiêu cài từ ĐĨA CỨNG, nhưng dependency tải QUA MẠNG

`pip install /namej` nhận **đường dẫn file trên máy**, không phải tên gói ⇒ **không có lượt tải chính gói đó từ PyPI**. Nhưng các gói phụ thuộc thì vẫn tải qua mạng:

| Bằng chứng | Nội dung |
|---|---|
| `Remote_IPs_Access` | `151.101.0.223` (Fastly), `3.164.36.120` (CloudFront), `152.199.39.144` (Edgecast) — **đều là CDN của PyPI** |
| `Remote_Port_Access` | `443` (HTTPS→PyPI), `23` (telnet), `6667` (IRC→C2) |
| `Read_Data_Transfer` | "pip reads .whl file **from PyPI via HTTPS**" |
| `State_Transition` | `CLOSE→ SYN_SENT→ ESTABLISHED→ FIN_WAIT1→ FIN_WAIT2`, mỗi trạng thái 13–15 lần ⇒ khoảng **15 kết nối TCP mỗi lần cài** |
| Table II | "Không tìm thấy bản phân phối phù hợp" — lỗi này **chỉ xảy ra khi pip hỏi kho PyPI** |

⇒ **"Mạng cách ly" KHÔNG có nghĩa là ngắt mạng hoàn toàn.** Nó tách khỏi mạng nội bộ của trường nhưng **vẫn có lối ra Internet được kiểm soát**. Nếu ngắt mạng hoàn toàn thì:
- `Total/Direct/Indirect_Dependencies` luôn bằng 0
- toàn bộ **5 feature TCPTraces thành vô dụng** — không bắt được C2 callback nào

### 3.4 Sáu nhóm trace

| Nhóm | Công cụ | Bắt cái gì | Liên kết mối đe doạ (theo bài) |
|---|---|---|---|
| **FiletopTraces** | `filetop` | tiến trình nào đọc/ghi file, bao nhiêu dữ liệu | thiếu `setup.py` / `pyproject.toml` |
| **InstallTraces** | log của `pip` | chuỗi phụ thuộc trực tiếp/gián tiếp | dependency confusion |
| **OpensnoopTraces** | `opensnoop` | truy cập các thư mục `/root`, `/usr`, `/tmp`, `/sys`, `/etc` | đọc trộm `/root/.ssh` (khoá SSH) |
| **TCPTraces** | `tcpconnect` | IP/port kết nối ra, trạng thái kết nối | port bất thường (vd 6667 = IRC C2) |
| **SystemCallTraces** | `syscall`/`syscount` | syscall gom theo 6 nhóm chức năng | phá hoại hệ thống (tắt máy, treo máy) |
| **PatternTraces** | dẫn xuất từ syscall | chuỗi syscall liên tiếp, gom thành 10 nhóm hành vi | vòng lặp vô hạn, lặp phiên bản |

> 📌 Bài có nhắc các công cụ `tcptop`, `syscount`, `memleak`, `biolatency` như lựa chọn sẵn có, **nhưng không có feature nào về bộ nhớ** trong 36 feature cuối. `memleak`/`biolatency` chỉ được nêu tên cho đủ, không dùng.

---

## 4. Không gian đặc trưng: 62 → 36

### 4.1 Bảng chọn lọc (Table III)

| Nhóm trace | CF | DF (\|r\|>0.5) | IDF | IMF-RF | IMF-DT | IMF-SVM | IMF-GB | **SEF** |
|---|---|---|---|---|---|---|---|---|
| FiletopTraces | 9 | 4 | 5 | 5 | 4 | 3 | 5 | **5** |
| InstallTraces | 6 | 3 | 3 | 3 | 2 | 2 | 2 | **3** |
| OpensnoopTraces | 12 | 5 | 7 | 7 | 6 | 5 | 7 | **7** |
| TCPTraces | 8 | 2 | 6 | 6 | 6 | 4 | 4 | **5** |
| SystemCallTraces | 17 | 6 | 11 | 7 | 6 | 5 | 6 | **6** |
| PatternTraces | 10 | **0** | 10 | 10 | 9 | 7 | 9 | **10** |
| **CombinedTraces** | **62** | **22** | **40** | 37 | 35 | 28 | 33 | **36** |

**Giải nghĩa viết tắt:**
- **CF** (Candidate Features) = đặc trưng ban đầu, trước khi lọc
- **DF** (Dependent Features) = bị loại vì **trùng lặp thông tin** với feature khác (|r| > 0.5)
- **IDF** (Independent Features) = còn lại sau bước lọc trùng lặp
- **IMF** (Important Features) = số feature có điểm quan trọng > 0.05, **đếm riêng theo từng model**
- **SEF** (Selected Features) = chốt cuối, điểm quan trọng > 0.08

📌 **PatternTraces là nhóm duy nhất không mất feature nào** (|r| ≤ 0.49) — tức 10 feature này nói 10 điều hoàn toàn khác nhau, không cái nào thừa.

### 4.2 Danh sách 36 feature cuối cùng (Appendix A1)

> ⚠️ **Appendix A1 chính là 36 feature đã chọn (SEF), KHÔNG phải 62 feature ban đầu.** Kiểm chứng: 5+3+7+5+6+10 = 36 ✓

**FiletopTraces (5)**

| Feature | Nghĩa |
|---|---|
| `Read_Processes` | số tiến trình thực hiện đọc |
| `Write_Processes` | số tiến trình thực hiện ghi |
| `Read_Data_Transfer` | lượng dữ liệu đọc |
| `Write_Data_Transfer` | lượng dữ liệu ghi |
| `File_Access_Processes` | số tiến trình truy cập file |

**InstallTraces (3)**

| Feature | Nghĩa |
|---|---|
| `Total_Dependencies` | tổng số gói phụ thuộc |
| `Direct_Dependencies` | số gói phụ thuộc trực tiếp |
| `Indirect_Dependencies` | số gói phụ thuộc gián tiếp (phụ thuộc của phụ thuộc) |

**OpensnoopTraces (7)** — đếm số lần truy cập từng vùng thư mục

`Root_DIR_Access` (`/root`) · `Temp_DIR_Access` (`/tmp`) · `Home_DIR_Access` (`/home`) · `User_DIR_Access` (`/usr`) · `Sys_DIR_Access` (`/sys`) · `Etc_DIR_Access` (`/etc`) · `Other_DIR_Access` (còn lại)

**TCPTraces (5)**

| Feature | Nghĩa |
|---|---|
| `State_Transition` | vòng đời kết nối TCP (bắt tay → truyền → đóng) |
| `Local_IPs_Access` | số IP nội bộ đã dùng |
| `Remote_IPs_Access` | số IP bên ngoài đã kết nối tới |
| `Local_Port_Access` | số cổng nội bộ đã mở |
| `Remote_Port_Access` | số cổng bên ngoài đã gọi tới |

**SysCallTraces (6)** — đếm syscall theo nhóm chức năng

| Feature | Gồm các syscall | Nghĩa |
|---|---|---|
| `IO_Operations` | `ioctl, poll, readv, writev` | vào/ra dữ liệu |
| `File_Operations` | `open, openat, creat, read, write, close, lseek` | thao tác file |
| `Network_Operations` | `socket, connect, accept, listen, send` | thao tác mạng |
| `Time_Operations` | `clock_gettime, time, timer_create, alarm` | thao tác thời gian (malware hay dùng để trì hoãn, né sandbox) |
| `Security_Operations` | `getuid, setuid, geteuid, setgid, capset, chmod` | đổi quyền, leo thang đặc quyền |
| `Process_Operations` | `fork, vfork, clone, wait4, exit, kill, getpid` | tạo/giết tiến trình |

**PatternTraces (10)** — 10 nhóm hành vi dựa trên chuỗi syscall liên tiếp

| | Nhóm hành vi | Ví dụ chuỗi (Appendix A1) |
|---|---|---|
| P1 | Lấy metadata của file | `newfstatat → openat → fstat` |
| P2 | Đọc dữ liệu từ file | `read → pread64 → lseek` |
| P3 | Ghi dữ liệu vào file | `write → pwrite64 → fsync` |
| P4 | Tạo socket mạng | `socket → bind → listen` |
| P5 | Tạo tiến trình mới | `fork → execve → wait4` |
| P6 | Ánh xạ bộ nhớ | `mmap → mprotect → munmap` |
| P7 | Quản lý file descriptor | `dup → dup2 → close` |
| P8 | Giao tiếp liên tiến trình | `pipe → write → read` |
| P9 | Khoá file | `fcntl → lockf → close → error=EACCES` |
| P10 | Xử lý lỗi | `open → read → error=ENOENT` |

Hai cột không phải feature: `Package_Name` và `Labels ∈ {1,0}`.

> ⚠️ **CẢNH BÁO QUAN TRỌNG:** 10 Pattern là **10 NHÓM**, không phải 10 chuỗi cụ thể. Trong quá trình đánh giá họ tìm ra **56 chuỗi hành vi riêng biệt**, mỗi chuỗi được xếp vào 1 trong 10 nhóm. Đó là lý do Table VI có **3 dòng cùng mang nhãn "Pattern_1"** nhưng với 3 chuỗi khác nhau.

---

## 5. Pha (iii) — Tiền xử lý, chọn feature, huấn luyện

### 5.1 Làm sạch và gộp dữ liệu
1. **Khử trùng lặp** — đặc biệt các biến thể typosquat (`reverse-shell` và `reverse_shell` là cùng một thứ)
2. **Loại trace không đầy đủ** do cụm Pi mất điện hoặc đứt mạng giữa chừng
3. **Chuẩn hoá đường dẫn** — cả 16 Pi dùng cấu trúc thư mục giống hệt nhau, để model không vô tình học phải "đây là máy số 7"

### 5.2 Mã hoá và biến đổi
- **Dữ liệu dạng chuỗi (syscall):** dùng **n-gram** (cắt chuỗi dài thành các đoạn n phần tử liên tiếp) → rồi **đếm tần suất** mỗi đoạn xuất hiện bao nhiêu lần
- **Dữ liệu dạng số:** giá trị trải từ `1` đến `10.000` (Fig. 4) → **Min–Max Normalization** ép hết về khoảng [0, 1], để model không thiên vị feature có số to

### 5.3 Chọn đặc trưng — 2 tầng lọc

**Tầng 1 — lọc trùng lặp:** bỏ feature có `|r| > 0.50` (tức nói cùng một điều với feature khác) → từ 62 còn **40**

**Tầng 2 — lọc theo độ quan trọng:** giữ feature nào được **ít nhất 1 trong 4 model** chấm điểm quan trọng > 0.05, rồi siết chặt lên > 0.08 → còn **36**

Công thức rút gọn thực tế (bài viết Equation 1 dài dòng và thừa một vế):
```
SEF = { f : |r_f| < 0.50  VÀ  max(điểm quan trọng của f trên 4 model) > 0.08 }
```

### 5.4 Model và tham số (Section IV.D)

| Model | Tham số | Giải thích tham số |
|---|---|---|
| **Random Forest** | `n_estimators=100`, `max_depth=8` | 100 cây, mỗi cây sâu tối đa 8 tầng |
| **Decision Tree** | `max_depth=8`, `min_samples_split=10` | sâu tối đa 8 tầng, một nút phải có ≥10 mẫu mới được chia tiếp |
| **SVM** | kernel **linear**, bật xác suất đầu ra | dùng mặt phẳng thẳng để chia hai lớp |
| **Gradient Boosting** | `n_estimators=100`, `max_depth=5`, `learning_rate=0.1` | 100 cây nông, mỗi cây sửa lỗi của cây trước, tốc độ học 0.1 |

**Chia dữ liệu:** 70% train / 15% validation / 15% test + **5-fold stratified cross-validation**.
Validation để chỉnh tham số, test để chấm điểm cuối.

> ✅ **Checksum hữu ích khi tái lập:** 15% × 14,271 ≈ **2,141**.
> Confusion matrix của RF trong Table V: 1038+1017+34+52 = **2,141** ✓ — khớp. Nếu tập test của mày ra con số khác hẳn thì split đã sai.

### 5.5 Cách tính độ quan trọng cho PatternTraces
- Dùng thuộc tính `feature_importances_` của `RandomForestClassifier` trong scikit-learn
- **Lý do chọn** thay vì `permutation_importance`: cột PatternTraces chỉ có **56 giá trị khác nhau** → ít biến thể → `feature_importances_` rẻ hơn và hợp với cấu trúc cây

---

## 6. Kết quả gốc (để đối chiếu khi tái lập)

### 6.1 Theo từng nhóm feature — Accuracy (Table IV)

| Model | Filetop | Install | Opensnoop | TCP | SysCall | Pattern | **Combined** |
|---|---|---|---|---|---|---|---|
| **RF** | .9201 | .6945 | .9355 | .8374 | .8851 | .9462 | **.9599** |
| DT | .8687 | .6950 | .9135 | .8113 | .8841 | .9462 | .9402 |
| SVM | .8977 | .6865 | .8005 | .8047 | .8556 | .9453 | .9528 |
| GB | .8738 | .6716 | .9154 | .8047 | .8561 | .9458 | .9411 |

**Đọc ra được gì:**
- **PatternTraces mạnh nhất khi đứng một mình** (94.62%) — chuỗi hành vi là tín hiệu tốt nhất
- **InstallTraces yếu nhất** (69.45%) — vì danh sách dependency của gói lành và gói độc chồng lấn nhiều, không phân biệt được
- **Gộp hết lại luôn tốt nhất** với mọi model
- **RF thắng ở hầu hết mọi cấu hình**

### 6.2 So với hai phương pháp đối chứng (Table V — tập test 2,141 mẫu)

| Phương pháp | Dữ liệu đầu vào | #Feat | Model | Acc | F1 | Thời gian test | TP | TN | FP | FN |
|---|---|---|---|---|---|---|---|---|---|---|
| Metadata [19] | thuộc tính file | 57 | RF | .8444 | .8481 | 0.4210s | 930 | 878 | 142 | 191 |
| Static [4] | file + mã nguồn/nhị phân | 21 | RF | .9514 | .9524 | 0.3676s | 1042 | 995 | 30 | 74 |
| **DySec** | **hành vi lúc cài** | **36** | **RF** | **.9599** | **.9602** | 0.4183s | 1038 | 1017 | 34 | **52** |
| DySec | | | DT | .9402 | .9428 | 0.0588s | 1055 | 958 | 17 | 111 |
| DySec | | | SVM | .9528 | .9523 | 4.4151s | 1009 | 1031 | 63 | **38** |
| DySec | | | GB | .9411 | .9435 | 0.0355s | 1054 | 961 | 18 | 108 |

**Hai đối chứng là gì:**
- **Metadata analysis** = chỉ nhìn thông tin mô tả gói (tên, tác giả, phiên bản, mô tả) mà không đụng tới code. Dễ bị qua mặt vì metadata làm giả rất dễ.
- **Static analysis** = đọc mã nguồn mà **không chạy** nó. Bất lực trước payload được sinh ra lúc chạy hoặc mã bị làm rối.

Bài tuyên bố dùng **cùng model, cùng cách chọn feature, cùng tham số** của nghiên cứu gốc, áp lên dataset metadata/static mà họ tự thu.

**Confusion matrix của RF (Fig. 5):** TP 48.5% | FP 1.6% | FN 2.4% | TN 47.5%
**ROC AUC (Fig. 6):** metadata 0.9079 | static 0.9229 | **dynamic 0.9943**

### 6.3 Top 10 chuỗi syscall quan trọng nhất (Table VI)

| Nhóm | Chuỗi | Acc | Prec | Recall | F1 |
|---|---|---|---|---|---|
| P10: Xử lý lỗi | `newfstatat → openat → fstat → error=ENOENT` | .9954 | .9954 | .9954 | .9977 |
| P1: Metadata file | `newfstatat → openat → fstat → lseek → ioctl` | .9844 | .9914 | .9922 | .9866 |
| P2: Đọc dữ liệu | `read → read → read → newfstatat` | .9730 | .9875 | .9863 | .9863 |
| P4: Socket mạng | `socket → bind → listen → accept → execve` | .9690 | .9835 | .9843 | .9843 |
| P6: Ánh xạ bộ nhớ | `openat → mmap → ioctl → prctl → no-fd` | .9679 | .9796 | .9837 | .9837 |
| P7: File descriptor | `fcntl → fcntl → close → no-error → fd=1` | .9634 | .9757 | .9814 | .9814 |
| P1: Metadata file | `openat → fstat → ioctl` | .9577 | .9717 | .9784 | .9784 |
| P1: Metadata file | `close → newfstatat → no-fd` | .9286 | .9441 | .9630 | .9630 |
| P5: Tiến trình mới | `ioctl → setresuid → setresgid → execve` | .9294 | .9480 | .9634 | .9634 |
| P9: Khoá file | `openat → fstat → fcntl → no-fd` | .9259 | .9401 | .9615 | .9615 |

**Bài diễn giải thế nào (Section V.C):**

| Chuỗi | Kết luận | Lý do |
|---|---|---|
| P10 `error=ENOENT` | 🔴 **ĐỘC** | dò tìm hàng loạt file không tồn tại = hành vi trinh sát |
| P4 `socket→bind→listen→accept→execve` | 🔴 **ĐỘC** | mở cổng chờ kết nối rồi chạy lệnh = hạ tầng C2 |
| P7 `fcntl→fcntl→close→fd=1` | 🔴 **ĐỘC** | thao túng file descriptor để leo thang đặc quyền |
| P9 `openat→fstat→fcntl→no-fd` | 🔴 **ĐỘC** | khoá file hàng loạt = hành vi kiểu ransomware |
| P2 `read→read→read→newfstatat` | 🟢 **LÀNH** | đọc file tuần tự, không có lỗi = thao tác thường quy |
| P1 `newfstatat→openat→fstat→lseek→ioctl` | 🟢 **LÀNH** | luồng cài đặt bình thường |
| P6 `openat→mmap→ioctl→prctl` | 🟢 **LÀNH** | nạp thư viện vào bộ nhớ |

**Bài tự thừa nhận có chồng lấn:** `read→read→read→newfstatat` và `read→read→no-error` xuất hiện ở **cả hai** phía — gói lành thì đó là đọc file khi giải phụ thuộc, gói độc thì đó là trinh sát/chuẩn bị tuồn dữ liệu. Phân biệt phải dựa vào ngữ cảnh xung quanh chứ không nhìn riêng chuỗi.

---

## 7. Pha (iv) — Phát hiện real-time

### 7.1 Thiết kế đánh giá
- **1,000 gói:** 500 lành + 500 độc
- **Gói lành:** lấy từ danh sách PyPI **phổ biến nhất / tải nhiều nhất** [57], model chưa từng thấy
- **Gói độc:** mối đe doạ **mới công bố** trên **Fortinet, BleepingComputer, The Hacker News, ReversingLabs, Kaspersky** [58]–[60]
- **Khoảng thời gian:** gói cập nhật/công bố **07/2024 – 11/2024** — nằm **ngoài** dataset gốc, nên đây là test thật sự
- Tiền xử lý bằng **đúng pipeline** đã dùng cho dữ liệu huấn luyện

### 7.2 Kết quả (Table VII)

| Phương pháp | Model | Precision | F1 | TP | TN | FP | FN | FP chung |
|---|---|---|---|---|---|---|---|---|
| Metadata [19] | RF | .9041 | .8536 | 452 | 393 | 48 | 107 | 44 |
| Static [4] | RF | .9540 | .9111 | 477 | 430 | 23 | 70 | 17 |
| **DySec** | **RF** | **.9740** | **.9681** | 487 | 481 | 13 | **19** | **11** |
| DySec | DT | .9700 | .9528 | 485 | 467 | 15 | 33 | |
| DySec | SVM | .9680 | .9434 | 484 | 458 | 16 | 42 | |
| DySec | GB | .9761 | .9606 | 488 | 472 | 12 | 28 | |

### 7.3 Phát hiện thực tế — phần giá trị nhất của bài

**11 gói lành bị gắn cờ độc** → điều tra thủ công → **6 gói thật sự độc hại** (tuồn dữ liệu, quét cổng, socket proxy, truy cập từ xa trái phép) → báo cho người bảo trì PyPI.

**4 gói đã bị gỡ khỏi PyPI:**
- `vermillion-0.5`
- `eth-abcde-0.2.3`
- `Pytonlib-0.0.0`
- `infoind-3897`

**2 gói bị người bảo trì bác bỏ:**

| Gói | Lý do bác | Bài lập luận lại thế nào |
|---|---|---|
| `PySocks-1.7.1` | nó **vốn là** socket proxy, chức năng có chủ đích | cho thấy DySec phát hiện được chức năng hợp pháp **nhưng có thể bị lợi dụng** (ẩn danh traffic tấn công) |
| `escposprinter-6.2` | có đóng gói kèm NetCat (`nc.exe`) nhưng file đó sạch | cho thấy DySec nhạy với mẫu code hay bị lạm dụng |

**5 gói còn lại** được xác nhận là lành ⇒ báo động giả thật ⇒ tỉ lệ FP = **1.3%**.

### 7.4 Luồng chấm điểm cho 1 gói mới

```
gói (.tar.gz/.zip)
  → tạo venv sạch trong môi trường cách ly
  → bật filetop + opensnoop + tcpconnect + syscall (120 giây)
  → chạy pip install
  → thu 4 file log + output của pip
  → phân tích thành 6 nhóm trace
  → n-gram hoá syscall + chuẩn hoá Min-Max
       ⚠️ dùng LẠI bộ vectorizer/scaler đã fit trên tập train, KHÔNG fit lại
  → vector 36 chiều
  → Random Forest (100 cây, sâu 8) → xác suất "độc hại"
  → vượt ngưỡng → gắn cờ → điều tra thủ công → báo PyPI
```

---

## 8. Những phát hiện quan trọng khi đọc kỹ

### 8.1 🔴 Appendix A1 & Fig. 8 là minh hoạ viết tay, Table VI mới là dữ liệu thật

**Bằng chứng nằm ở kiến trúc CPU.** Raspberry Pi dùng **ARM64**. Kiến trúc này dùng bảng syscall "generic", **thiếu hẳn** nhiều syscall cũ mà x86_64 có:

> `open`, `fork`, `vfork`, `dup2`, `pipe`, `poll`, `time`, `alarm`, `chmod`, `creat`, `rename`, `access`, `stat` — **đều KHÔNG tồn tại trên ARM64**.
> Thay vào đó ARM64 chỉ có bản mới hơn: `openat`, `clone`, `dup3`, `pipe2`, `ppoll`, `fchmodat`, `renameat`, `faccessat`, `newfstatat`.

**Table VI — 100% hợp lệ trên ARM64:**
```
newfstatat → openat → fstat → error=ENOENT      ✓
socket → bind → listen → accept → execve         ✓
openat → mmap → ioctl → prctl                    ✓
ioctl → setresuid → setresgid → execve           ✓
fcntl → fcntl → close                            ✓
```
Dùng `newfstatat` thay `stat`, `openat` thay `open` — **đúng chuẩn ARM64, không một syscall x86-only nào.**

**Appendix A1 & Fig. 8 — chứa syscall KHÔNG THỂ tồn tại trên ARM64:**
```
File_Operations:     open, creat           ← không có trên arm64
Process_Operations:  fork, vfork, waitpid  ← không có trên arm64
Time_Operations:     time, alarm           ← không có trên arm64
IO_Operations:       poll                  ← không có trên arm64
Security_Operations: chmod                 ← không có trên arm64
Network_Operations:  send                  ← không phải syscall ở CẢ HAI kiến trúc
Pattern_5:  fork → execve → wait4           ← fork không tồn tại
Pattern_7:  dup → dup2 → close              ← dup2 không tồn tại
Pattern_8:  pipe → write → read             ← pipe không tồn tại
Pattern_10: open → read → error=ENOENT      ← open không tồn tại
Fig.8:      openat → read → encrypt → write → rename
                            ↑ "encrypt" KHÔNG phải syscall ở bất kỳ kiến trúc nào
```

> 🎯 **KẾT LUẬN:** Table VI là dữ liệu quan sát thật. Appendix A1 và Fig. 8 là **ví dụ minh hoạ viết tay theo sách giáo khoa kiểu x86**, không trích từ log.
> **⇒ KHÔNG được copy 10 định nghĩa Pattern trong Appendix A1 làm đặc tả. Phải tự dẫn xuất 56 chuỗi từ trace của chính mình.**

**Các lỗi khác trong Appendix A1:**
- `Sys_DIR_Access` lấy ví dụ `/sys/kernel/net/ipv4/ip_forward` — **đường dẫn này không tồn tại trên Linux**, đúng ra là `/proc/sys/net/ipv4/ip_forward`
- `/etc/hosts` được xếp làm ví dụ của `User_DIR_Access`, trong khi `/etc/host.conf` lại nằm ở `Etc_DIR_Access` — **ranh giới phân loại tự mâu thuẫn**

**Phần đáng tin trong Appendix A1:** các đường dẫn cụ thể như `/tmp/pip-wheel-pzrcqrtt/...` (có hậu tố ngẫu nhiên) và `/home/TruNETS-QUT/Analysis/Env/1337z-4.4.7` — rõ ràng trích từ log thật.

### 8.2 Môi trường thật lộ ra qua đường dẫn trong Appendix A1

| Dòng trong Appendix | Suy ra được gì |
|---|---|
| `226 (/usr/lib/python3.12/lib-dynload, ...)` | venv được tạo từ **`/usr/bin/python3.12`** = Python hệ thống mặc định của Ubuntu 24.04.<br>⇒ **pip ≈ 24.0** (do `ensurepip` của Python 3.12 cài ra)<br>⇒ dùng **backtracking resolver**<br>⇒ **build isolation BẬT mặc định**<br>⇒ PEP 668 giải thích vì sao bắt buộc phải dùng venv |
| `55 (/home/TruNETS-QUT/Analysis/Env/1337z-4.4.7..)` | venv thật nằm ở `~/Analysis/Env/<tên>-<phiên bản>/`, **KHÔNG phải `/tmp/namej`** như pseudo-code trong Algorithm 1.<br>`TruNETS` = Trusted Networks Lab của QUT |
| hệ quả | `~/.cache/pip` = `/home/TruNETS-QUT/.cache/pip` — **dùng chung cho toàn máy**, và lệnh dọn `rm -rf /tmp/namej /opt/namej` **không đụng tới nó** |

> 💡 **Tại sao dòng `/usr/lib/python3.12` lại chứng minh được phiên bản Python:** venv không copy thư viện chuẩn của Python, nó chỉ tạo liên kết trỏ ngược về Python gốc. Nên khi trace thấy đường dẫn này nghĩa là Python gốc dựng ra venv đó là bản 3.12.

### 8.3 "Latency < 0.5s" thực chất nghĩa là gì

Con số này trong phần Tóm tắt thực ra là cột **"Test Time" = 0.4183 giây cho cả 2,141 mẫu cùng lúc** (thời gian model chấm điểm theo lô), **không bao gồm 120 giây thu trace**.

> ⚠️ **End-to-end thực tế cho mỗi gói là ≥ 120 giây.** Đây là giới hạn vật lý của phương pháp, không phải chuyện tối ưu hoá code được.

### 8.4 Nguồn gốc con số "78.65%" và "82.24%" trong phần Tóm tắt

Hai con số này **không lấy từ Table V** mà từ **Table VII**, và **không so cùng model**:

| Tuyên bố trong bài | Phép tính thật |
|---|---|
| giảm FN **82.24%** so với metadata | `(107 − 19) / 107 = 82.24%` → metadata **RF** vs DySec RF ✓ |
| giảm FN **78.65%** so với static | `(89 − 19) / 89 = 78.65%` → static **DT** vs DySec RF ✓ |
| *nếu so với static **RF*** | `(70 − 19) / 70 = **72.86%**` — con số trung thực hơn |

Nói cách khác: họ so DySec (model tốt nhất) với static analysis (model **kém hơn**) để lấy con số đẹp hơn.

### 8.5 🚨 Vấn đề lớn nhất chưa được bài nói ra: lấy file mẫu malware ở đâu?

Bài tự nói tập gói độc được xác thực bằng việc **"confirmed their absence from PyPI"** — tức là **cả 7,127 gói đó đã bị gỡ khỏi PyPI**.

⇒ **Không thể tải chúng từ PyPI nữa.** Bài công bố **danh sách tên** trên dysec.io và hứa *"The dataset will be publicly available upon publication"* — nhưng **danh sách tên ≠ file `.tar.gz`**.

> 🚨 Đây là **blocker lớn nhất của toàn bộ việc tái lập**, lớn hơn mọi vấn đề kỹ thuật khác.
> Không có file gói ⇒ không chạy được `pip install` ⇒ không có trace ⇒ không có gì cả.

**Hướng giải quyết cần kiểm chứng:**
1. Dataset **QUT-DV25** do chính nhóm tác giả công bố (đã có sẵn trong thư mục dự án) — khả năng cao chứa chính các trace này
2. Repo **DySec** chính thức (đã có sẵn trong thư mục dự án)
3. Các bộ sưu tập công khai: Backstabber's Knife Collection (Ohm et al.), MalOSS, DataDog malicious-software-packages-dataset
4. Liên hệ trực tiếp tác giả: `tanzir.mehedi@hdr.qut.edu.au`

---

## 9. Các mâu thuẫn số liệu trong bài — ĐỪNG cố đuổi theo

Đây là những chỗ bài tự mâu thuẫn về mặt số học. Biết trước để khỏi mất thời gian debug code của mình.

| # | Mâu thuẫn | Chi tiết |
|---|---|---|
| 1 | Nguồn 78.65% / 82.24% | lấy từ Table VII, không cùng model — xem §8.4 |
| 2 | "Latency <0.5s" | là thời gian chấm theo lô, không phải mỗi gói — xem §8.3 |
| 3 | Table IV, GB/Combined | Recall .9461 ≠ Accuracy .9411. Với bài toán 2 lớp tính weighted average thì hai giá trị này **phải bằng nhau**. RF/DT/SVM đều khớp, riêng GB sai |
| 4 | Table IV, RF/Combined | F1 = .9602 > cả Precision .9600 và Recall .9599. **F1 là trung bình điều hoà nên luôn nằm GIỮA hai giá trị đó** — không thể vượt cả hai |
| 5 | Table VI | P10 có Precision = Recall = .9954 nhưng F1 = .9977 (đúng ra phải bằng .9954). Nhiều dòng khác cũng sai tương tự ⇒ **chỉ dùng Table VI để biết thứ hạng, đừng tin giá trị tuyệt đối** |
| 6 | Table VII | DySec RF: TP+FN = 487+19 = **506 ≠ 500** gói độc; TN+FP = 494 ≠ 500. Cả 4 model đều lệch kiểu này |
| 7 | "62 → 36 là giảm 58%" | thực ra là **giữ lại** 58%, tức **giảm 42%** |
| 8 | ROC AUC | phần chữ ghi 99.37%, Fig. 6 ghi 0.9943 |
| 9 | Equation 1 | điều kiện `max IMS > 0.05` bị bao trùm hoàn toàn bởi `> 0.08` ⇒ thừa một vế |
| 10 | SVM feature importance | SVM **không có** thuộc tính `feature_importances_`; với kernel linear chắc chắn họ dùng `|coef_|` nhưng bài không nói |
| 11 | Đường dẫn trong Algorithm 1 | deploy vào `/tmp/namej` nhưng cài bằng `pip install /namej`, còn thực tế venv lại ở `~/Analysis/Env/<pkg>` |
| 12 | Kết luận vs Table V | Section VII nói *"SVM struggled to detect known malicious packages"* (SVM kém trong việc phát hiện gói độc) **nhưng SVM có FN thấp nhất = 38**, tức **giỏi nhất** ở việc bắt malware. Thực tế SVM yếu ở FP (63, cao nhất) và tốc độ (4.4151s, chậm nhất) |
| 13 | Appendix A1 | `/sys/kernel/net/ipv4/ip_forward` không tồn tại trên Linux |
| 14 | Appendix A1 | `/etc/hosts` xếp vào `User_DIR` còn `/etc/host.conf` xếp vào `Etc_DIR` |
| 15 | Fig. 8 | chứa `encrypt` — không phải syscall |
| 16 | Phần Tóm tắt | liệt kê 5 nhóm feature nhưng thực tế có 6 nhóm trace |

---

## 10. Các lỗ hổng bài báo KHÔNG làm rõ

Ký hiệu: 🔴 = còn trống, phải tự quyết · 🟡 = suy ra được nhưng không chắc · 🟢 = đã giải quyết

| # | Lỗ hổng | Trạng thái | Ảnh hưởng |
|---|---|---|---|
| **G1** | **26 feature bị loại không hề được liệt kê** — Appendix A1 chỉ có 36 SEF cuối, không ai biết 62 feature ban đầu gồm những gì | 🔴 | Không tái lập được bước chọn feature ⇒ phải tự thiết kế lại 62 CF |
| **G2** | **n trong n-gram là bao nhiêu?** Ví dụ trong bài có chuỗi dài 3, 4, 5 phần tử | 🔴 | Thay đổi hoàn toàn số chiều của PatternTraces |
| **G3** | **Pattern_X được tính giá trị thế nào?** Đếm số lần? Tần suất chuẩn hoá? Có/không (0/1)? | 🔴 | Ảnh hưởng trực tiếp nhóm feature mạnh nhất |
| **G4** | **56 chuỗi được chốt bằng cách nào?** Top-56 theo tần suất? Theo độ quan trọng? Theo ngưỡng nào? | 🔴 | Không tái tạo được PatternTraces |
| **G5** | **`State_Transition` trong Appendix là một dict** (`{'CLOSE→':15, 'SYN_SENT→':15,...}`) nhưng lại được tính như **1 feature số đơn** | 🔴 | Phải tự quyết: lấy tổng? đếm số trạng thái? one-hot? |
| **G6** | **Ngưỡng của 4 thuật toán similarity** và cách gộp kết quả (bỏ phiếu? lấy max? phải thoả cả 4?) | 🔴 | Quyết định tập gói lành |
| **G7** | **Ngưỡng VirusTotal** — bao nhiêu trong 62 vendor gắn cờ thì mới tính là độc? | 🔴 | Quyết định tập gói độc |
| **G8** | sdist vs wheel giữa hai lớp | 🟢 **ĐÃ GIẢI** — bộ lọc `.zip/.tar.gz` áp dụng cho cả hai lớp như nhau. Còn lại là **selection bias**: nhiều gói phổ biến hiện chỉ phát hành wheel nên bị loại, kéo tập lành lệch về phía gói cũ/ít bảo trì. Bài cũng không nói đã loại bao nhiêu gói | |
| **G9** | **Công cụ nào sinh `syscall.log`?** `syscall` không phải tên công cụ bcc chuẩn — là `syscount` hay script `bpftrace` tự viết? Định dạng output khác nhau hoàn toàn | 🔴 | Không viết được parser cho SystemCallTraces |
| **G10** | **Metric dùng weighted hay macro average?** | 🟡 Số liệu gợi ý là weighted | Lệch ở chữ số thập phân thứ 3 |
| **G11** | **Quy ước nhãn `[1,0]`** — 1 = độc hay lành? | 🟡 Gần như chắc 1 = độc (vì vị trí TP trong confusion matrix ứng với "Malicious") | Nếu sai thì đảo ngược toàn bộ kết quả |
| **G12** | **Random seed / thứ tự chia dữ liệu** không công bố | 🔴 | Không khớp tuyệt đối được, chấp nhận lệch ±0.5% |
| **G13** | **Phiên bản pip** | 🟢 **ĐÃ SUY RA ≈ 24.0** từ `/usr/lib/python3.12` + Ubuntu 24.04 — xem §8.2 | |
| **G14** | **Build isolation (PEP 517)** | 🟢 **SUY RA = BẬT** (mặc định của pip 24.0) | |
| **G15** | **Trạng thái `~/.cache/pip`** | 🔴 **VẪN TRỐNG** — cache dùng chung toàn máy, không bị xoá giữa các lần cài; cộng với việc **chọn máy Pi ngẫu nhiên** ⇒ gói nào gặp cache nóng, gói nào gặp cache lạnh là **hoàn toàn ngẫu nhiên và không được ghi lại** ⇒ nhiễu không kiểm soát nằm thẳng trong 5 feature TCPTraces | |
| **G16** | **Quy tắc gán phiên bản Python** (bài chỉ ghi khoảng 3.8–3.12, không nói gói nào dùng bản nào) | 🟡 Phần lớn đã giải: bằng chứng chỉ ra 3.12. Thêm lý lẽ: bản 3.8–3.11 **không có trong kho Ubuntu 24.04 cho ARM64**; nếu cài bằng pyenv thì đường dẫn sẽ là `~/.pyenv/...` chứ không phải `/usr/lib/` | |
| **G17** | **Trace theo dõi toàn hệ thống hay chỉ lọc theo cây tiến trình của pip?** | 🔴 | Trên Pi riêng và im lặng thì hai cái gần như nhau; trên máy ảo nhiều tải thì khác hẳn |
| **G18** | **Lấy file `.tar.gz` của 7,127 gói độc đã bị gỡ ở đâu?** | 🔴 **BLOCKER SỐ 1** — xem §8.5 | Không có file gói ⇒ không có gì cả |
| **G19** | **Quy tắc phân loại thư mục** cho 7 feature OpensnoopTraces | 🔴 — ví dụ của bài tự mâu thuẫn (§9 #14) | Phải tự định nghĩa quy tắc khớp tiền tố và ghi rõ vào báo cáo |

---

## 11. Rủi ro phương pháp luận cần kiểm soát khi tái lập

### 11.1 Rò rỉ nhãn qua kết cục cài đặt

Nhìn lại Table II (§2.3): có **9 loại kết cục chỉ xảy ra với gói độc, gói lành = 0**:
`Thiếu file setup` (161/0), `Thiếu phiên bản gói` (10/0), `Đòi xác thực bất ngờ` (7/0), `Thiếu module cài đặt` (23/0), `Tên file Unicode lạ` (2/0), `Treo máy` (19/0), `Chờ vô hạn` (4/0), `Tắt máy` (1/0), `Lặp phiên bản` (3/0).

> ⚠️ **Rò rỉ nhãn (label leakage)** nghĩa là: model học được một manh mối **quá dễ** mà manh mối đó lại gắn chặt với đáp án, nên nó đạt điểm cao mà **không thật sự hiểu vấn đề**.
>
> Ở đây: nếu trạng thái cài (`status = Success/Failed`) hoặc dấu vết của nó lọt vào feature set, model sẽ "ăn gian" bằng cách học **kết cục cài đặt** thay vì **hành vi độc hại**. Ra thực tế gặp malware cài trót lọt là nó mù.

**Biện pháp:**
- Giữ `status` **ngoài** feature set
- Chạy thêm một thí nghiệm **chỉ trên các gói cài thành công** xem model còn hoạt động không. Nếu accuracy sụt mạnh ⇒ đã có rò rỉ

### 11.2 Nhiễu từ cache pip (G15)

Xem §8.2. **Biện pháp:** đặt biến `PIP_CACHE_DIR` trỏ vào một thư mục tạm **riêng cho từng lần cài**, xoá sạch sau mỗi gói. Cách này làm mọi gói đều gặp "cache lạnh" như nhau ⇒ biến này trở thành hằng số ⇒ model không học được gì từ nó.

### 11.3 Selection bias ở tập gói lành (phần còn lại của G8)

Ép điều kiện `.tar.gz/.zip` sẽ kéo tập gói lành lệch về phía **gói cũ hoặc ít được bảo trì**, vì nhiều gói phổ biến ngày nay chỉ phát hành wheel. Cần ghi nhận vào báo cáo, và nếu được thì đo xem tỉ lệ bị loại là bao nhiêu.

---

## 12. Tái lập trên phần cứng x86_64 (không có Raspberry Pi)

> ⚠️ **Mục 12.3–12.7 là đề xuất ban đầu (viết trước khi chạy).** Nhóm thực tế dùng **VMware Workstation, 4 VM** (VM-M và VM-B cho mỗi hệ điều hành, 24.04 và 20.04), không có VM gateway và không dùng Hyper-V. `netguard` chặn mạng nội bộ nhưng vẫn mở Internet. Quay snapshot định kỳ mỗi 27 gói độc. Xem [10 (QĐ-1)](../3-thuc-nghiem/10-QUYET-DINH-CHAY-THU-THAP.md), [14](../4-van-hanh/14-HUONG-DAN-DUNG-VM.md), [17](../1-doi-tuong/17-THREAT-MODEL.md). Số liệu "~2.000–3.000 gói" ở 12.x cũng đã đổi: nhóm thu 270 gói mới.

### 12.1 Pi 4 trong bài phục vụ việc gì?

| Lý do | Có bắt buộc không? |
|---|---|
| **Thông lượng** — 16 máy chạy song song | ❌ thay bằng N máy ảo |
| **Cách ly vật lý** — malware chạy trên phần cứng rời, mạng rời | ⚠️ thay được bằng máy ảo + mạng ảo cách ly, nhưng phải làm cho đúng |
| **Kiến trúc ARM64** | ⚠️ **có hệ quả thật** — xem §8.1 |

**Bỏ được hoàn toàn:** cụm HPC với A100 + 128 GB RAM. Huấn luyện RF/DT/SVM/GB trên ma trận `14,271 × 36` chỉ mất **vài giây trên CPU laptop**. Cụm HPC trong bài là để **tiền xử lý khối log thô khổng lồ**, không phải để train.

**Vì sao cần 16 Pi:** 14,271 gói × 120 giây = **475 giờ** thuần thời gian trace, chia 16 máy ≈ 30 giờ. Thuần bài toán thông lượng, không có ý nghĩa khoa học nào.

### 12.2 36 feature phân theo mức độ nhạy với kiến trúc CPU

| Nhóm | #Feat | Chạy trên x86_64 có ảnh hưởng? |
|---|---|---|
| InstallTraces | 3 | ❌ trung tính — thuần pip |
| OpensnoopTraces | 7 | ❌ trung tính — thuần đường dẫn |
| TCPTraces | 5 | ❌ trung tính — thuần mạng |
| FiletopTraces | 5 | ❌ trung tính — thuần vào/ra |
| SysCallTraces | 6 | ⚠️ có, nhưng **ánh xạ lại được** (`open`→`openat`, `fork`→`clone`, `poll`→`ppoll`…) |
| PatternTraces | 10 | 🔴 **phải dẫn xuất lại 56 chuỗi trên kiến trúc của mình** |

**20/36 feature hoàn toàn trung tính với kiến trúc.** Chỉ 10 feature Pattern phải làm lại — nhưng **quy trình làm lại giống hệt bài**: trích n-gram → gom vào 10 nhóm → chọn top theo `feature_importances_`.

Lưu ý thêm: x86_64 gọi `arch_prctl` ở **mọi lần khởi chạy chương trình**, ARM64 không có syscall này ⇒ phân phối n-gram của mày sẽ lệch một cách hệ thống so với bài. Chuyện bình thường, chỉ cần ghi rõ vào báo cáo.

> ⚠️ **Hệ quả:** **không thể dùng model đã train trên ARM64 để chấm trace x86_64** và ngược lại. Bắt buộc train lại trên dữ liệu của chính mình.

### 12.3 Phương án trên máy hiện có

**Cấu hình máy:** Ryzen 7 255 (8 nhân / 16 luồng), RAM 31.3 GB, Hyper-V đang bật, đã cài sẵn WSL2 Ubuntu + Docker Desktop, ổ C: còn 108 GB / ổ D: còn 92 GB.

| Phương án | Cách ly malware | eBPF/bcc | Song song | Đánh giá |
|---|---|---|---|---|
| WSL2 Ubuntu | 🔴 kém — nhìn thấy `/mnt/c`, chung mạng với Windows | ⚠️ nhân WSL thường **thiếu BTF** nên bcc hay gãy | 1 nhân duy nhất | **Chỉ dùng để viết/test parser**, TUYỆT ĐỐI không chạy malware |
| Docker Desktop | 🔴 **chung nhân** với máy chủ | ✅ chạy được nếu `--privileged` | 🔴 trace bị **trộn lẫn** giữa các container | Không dùng để thu trace |
| **Hyper-V VM** | ✅ nhân riêng, switch ảo Private | ✅ nhân Ubuntu 24.04 generic có BTF đầy đủ | ✅ mỗi VM = 1 nhân sạch | ✅ **KHUYẾN NGHỊ** |
| ARM64 SBC / cloud Ampere | ✅ sát bài nhất | ✅ | tuỳ | Chỉ nếu muốn giữ nguyên ARM64 |

**Cấu hình đề xuất:** 6 máy ảo × 2 vCPU × 4 GB RAM = 12 vCPU / 24 GB, chừa cho Windows 4 nhân + 7 GB.

- Mỗi VM: Ubuntu Server 24.04 x86_64 + cài `bpfcc-tools linux-headers-$(uname -r)`
- **Virtual switch loại Internal hoặc Private**, KHÔNG dùng Default Switch (vì nó cho ra Internet tự do)
- Dựng thêm **VM thứ 7 làm cổng (gateway)**: NAT ra ngoài, dùng `nftables` chỉ cho đi tới `pypi.org` + `files.pythonhosted.org`, mọi đích khác **ghi log rồi chặn** — đúng tinh thần "dedicated router" của bài
- Tắt Integration Services / Enhanced Session, **không chia sẻ thư mục nào với Windows**
- Dùng **checkpoint + revert sau mỗi gói** — sạch hơn cả lệnh `rm -rf` của bài

### 12.4 Ràng buộc then chốt: eBPF nhìn TOÀN hệ thống

`opensnoop`, `filetop`, `tcpconnect` cắm probe ở tầng nhân, **không phân biệt tiến trình nào** trừ khi ta chủ động lọc. Nên nếu chạy 6 gói song song trên **cùng một nhân** ⇒ 6 trace trộn vào nhau ⇒ dữ liệu vô nghĩa.

> 🎯 **Nguyên tắc bất di bất dịch: 1 gói / 1 nhân / 1 thời điểm.**
> Đó là lý do phải dùng **máy ảo** (mỗi máy một nhân riêng), **không dùng container** (dùng chung nhân với máy chủ).

Khuyến nghị bổ sung cho G17: lọc theo **cgroup** — chạy `pip install` bên trong `systemd-run --scope` rồi dùng tuỳ chọn `--cgroupmap` của bcc để bảo probe "chỉ theo dõi nhóm này". Ghi rõ đây là deviation có chủ đích.

### 12.5 Vấn đề dung lượng — phải xử lý TRƯỚC khi chạy

Bài tự thừa nhận ở Section VI: *"the trace collection process generates large volumes of data"*.

Trace syscall thô trong 120 giây dễ dàng ra **hàng trăm MB mỗi gói** × 14,271 gói = **hàng TB**. Máy chỉ có ~108 GB trống.

> 🎯 **Giải pháp bắt buộc: KHÔNG ghi log thô ra đĩa.**
> Cho output của tracer chảy thẳng qua một script rút gọn, chỉ xuất ra:
> - 6 con số đếm theo nhóm syscall
> - bảng đếm n-gram (đã gom vào 10 nhóm Pattern)
> - các con số của Filetop/Opensnoop/TCP/Install
>
> → vài KB mỗi gói → **~100 MB cho cả dataset**. Đây cũng chính là lý do không cần HPC.

### 12.6 Ngân sách thời gian

Tính ~150 giây/gói (120s trace + tạo venv + dọn dẹp + revert checkpoint):

| Quy mô dataset | Với 6 VM song song |
|---|---|
| 14,271 gói (đầy đủ) | **~99 giờ ≈ 4 ngày** chạy liên tục |
| 3,000 gói (1.5k lành / 1.5k độc) | **~21 giờ ≈ 1 ngày** |
| 2,000 gói (1k / 1k) | **~14 giờ** |

> 💡 **Khuyến nghị cho đồ án:** chạy pipeline **đầy đủ** trên **~2,000–3,000 gói cân bằng**, và ghi rõ trong phần Phương pháp rằng đã thu nhỏ quy mô vì ràng buộc phần cứng.
> Phương pháp luận vẫn được tái lập 100%; con số accuracy sẽ lệch khỏi 95.99% nhưng đó là điều **phải kỳ vọng và giải thích được**. Mở rộng lên full sau nếu còn thời gian.

### 12.7 ⚠️ Cảnh báo an toàn

Đây là **malware PyPI thật**, và máy này đang chứa đồ án.

- **TUYỆT ĐỐI không chạy trong WSL2 hay Docker Desktop** — chúng dùng chung nhân với Windows và nhìn thấy ổ C:
- Chỉ chạy trong Hyper-V VM với switch Private + VM gateway lọc traffic
- Không chia sẻ thư mục nào với Windows
- Revert checkpoint sau mỗi gói

---

## 13. Bốn biến môi trường phải tự chốt (không có trong bài)

| # | Biến | Quyết định đề xuất | Căn cứ |
|---|---|---|---|
| 1 | Phiên bản Python | **3.12 duy nhất** cho toàn dataset (thay vì khoảng 3.8–3.12) | bằng chứng `/usr/lib/python3.12` — §8.2 |
| 2 | Phiên bản pip | **pin cứng 24.0**, nâng cấp **TRƯỚC** khi bật tracer để lượt nâng cấp không lọt vào trace | `ensurepip` của Python 3.12 trên Ubuntu 24.04 |
| 3 | Build isolation | **để mặc định (BẬT)**, nhưng tải sẵn `setuptools`/`wheel` từ trước để nó không sinh traffic nhiễu | mặc định của pip 24.0; phản ánh đúng hành vi `pip install` mà người dùng thật gặp |
| 4 | `PIP_CACHE_DIR` | **thư mục riêng mỗi lần cài, xoá sau mỗi gói** (cache lạnh đồng đều) | loại bỏ hiệu ứng thứ tự — G15 |

> Cả bốn phải ghi vào phần Phương pháp của đồ án như **deviation có chủ đích**. Chúng làm thí nghiệm **chặt chẽ hơn bản gốc**, nên đây là điểm cộng chứ không phải điểm trừ.

---

## 14. Tài nguyên & đầu mối

| Nguồn | Nội dung | Trạng thái |
|---|---|---|
| `dysec.io` | danh sách package đã dùng | chưa kiểm chứng |
| `DySec/` (trong thư mục dự án) | repo chính thức, 4 thư mục theo 4 pha + Figures | **CHƯA ĐỌC** |
| `QUT-DV25/` (trong thư mục dự án) | dataset chính thức của nhóm tác giả, kèm `Environment Setup with eBPF Program and Linux Kernel Installation Guidelines.pdf` và `Run Instructions.pdf` | **CHƯA ĐỌC** |
| `QUT-DV25_Datasets/QUT-DV_Raw_Datasets` | trace thô | **CHƯA ĐỌC** |
| Email tác giả | tanzir.mehedi@hdr.qut.edu.au | — |
| Tài khoản VirusTotal | `virustotal.com/gui/user/tanzirmehedi.qut` | — |
| Đối chứng metadata | Halder et al., WWW'24, doi 10.1145/3589334.3645543 | — |
| Đối chứng static | Samaana et al., arXiv:2412.05259 | — |

---

## 15. Việc cần làm tiếp

1. **Đọc `QUT-DV25/Environment Setup with eBPF Program and Linux Kernel Installation Guidelines.pdf`**
   → khả năng cao giải quyết **G9** (công cụ syscall), **G13–G15** (pip/cache/build isolation), **G17** (lọc trace)
2. **Đọc `QUT-DV25/Run Instructions.pdf` + `Details Overview of QUT-DV25 Datasets.pdf`**
   → khả năng cao giải quyết **G1–G5** (62 feature, n-gram, cách tính Pattern), **G19** (quy tắc phân loại thư mục)
3. **Kiểm tra `QUT-DV25_Datasets/QUT-DV_Raw_Datasets`**
   → xác định có trace thô hoặc file gói độc không ⇒ **giải quyết G18 — blocker số 1**
4. **Đọc repo `DySec/` theo 4 pha** → đối chiếu code thật với mô tả trong bài
5. Sau khi lấp xong các lỗ hổng: chốt lại bảng G1–G19, **rồi mới** bắt tay dựng môi trường

> 📌 **Lưu ý về cách dùng tài liệu này:** nó cố ý **chỉ dựa trên bài báo**. Sau khi đọc repo/dataset, hãy **cập nhật trực tiếp vào các mục G1–G19 và §9** chứ đừng tạo file mới — để giữ được dấu vết **"bài báo nói gì"** so với **"code thật làm gì"**.
>
> Chênh lệch giữa hai cái đó chính là **một đóng góp đáng giá của đồ án**: chỉ ra những chỗ bài báo mô tả không đủ để tái lập.
