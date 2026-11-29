# Quyết định cho mẻ thu thập thật (RQ3)

> **Tài liệu này là gì:** chốt 2 quyết định thay đổi cách chạy mẻ 270 gói so với thiết kế gốc
> ([05-THIET-KE-THU-TRACE.md](../2-tai-lap/05-THIET-KE-THU-TRACE.md)), kèm **toàn bộ lý do kỹ thuật** để người
> tiếp nhận không phải hỏi lại, và **những gì bắt buộc phải ghi vào báo cáo** khi làm theo.
> **Ngày lập:** 2026-11-20 · **Bối cảnh:** sau mẻ test 14 gói (xem [08-QUY-TRINH-TEST-MAU-NHO.md](../4-van-hanh/08-QUY-TRINH-TEST-MAU-NHO.md))
> File 09 (danh sách việc nội bộ lúc đó) đã gỡ khỏi repo; các chỗ ghi "09 §…" chỉ để đối chiếu lịch sử.

| Quyết định | Nội dung | Lệch thiết kế gốc? |
|---|---|---|
| **QĐ-1** | Chạy **toàn bộ** (cả độc lẫn lành) trên **Ubuntu 24.04 + Python 3.12** | ✅ có — 05 §3 đòi gói độc chạy 20.04/3.8 |
| **QĐ-2** | **Chấm điểm ngay sau mỗi gói**, in kết quả ra màn hình trong lúc chạy | ✅ có — Algorithm 1 chỉ thu log, chấm điểm ở pha sau |

---

## 1. Thứ tự gốc theo Algorithm 1 — để biết mình đang lệch ở đâu

Bài báo (01 §3.2) chia làm **3 pha tách bạch**, chấm điểm **không** nằm trong vòng lặp thu log:

```
Pha 1 — THU LOG (Algorithm 1, bước 2-4)
   với mỗi gói πj:  scp gói sang máy → bật 4 bộ theo dõi (cửa sổ 120s)
                    → pip install → tắt bộ theo dõi → scp log thô về
                    → ghi manifest (tên, phiên bản, trạng thái, thiết bị)
                    → dọn /tmp → sang gói kế
   (song song trên 16 máy, nhưng MỖI MÁY xử lý tuần tự từng gói một)
          ↓   chỉ có log thô + manifest, CHƯA có feature nào
Pha 2 — TÁCH FEATURE  (ngoài Algorithm 1, bài báo không viết pseudo-code)
   chạy một lượt trên toàn bộ log thô → bảng CSV 36 feature (1 dòng = 1 gói)
          ↓
Pha 3 — CHẤM ĐIỂM / TRAIN-TEST
   model chạy trên bảng CSV đó
```

⚠️ Điểm hay nhầm: `Traces/data.csv` ở bước 4 của Algorithm 1 **chỉ là manifest** (tên, phiên bản,
trạng thái, thiết bị) — **không chứa 36 feature**. Feature được tính ở Pha 2, sau khi đã có đủ log thô.

**QĐ-2 chỉ gộp Pha 2 + Pha 3 vào cuối mỗi vòng lặp của Pha 1.** Không đổi thứ tự nào khác.

---

## 2. QĐ-1 — Đo toàn bộ trên Ubuntu 24.04 / Python 3.12

### 2.1 Vì sao thiết kế gốc đòi Ubuntu 20.04 cho gói độc

Dò log gốc của tác giả (05 §3) thấy môi trường **tương quan với nhãn**:

| Lớp | Đường dẫn Python hệ thống trong log | ⇒ OS |
|---|---|---|
| Malicious | `/usr/lib/python3.8`, `python38.zip`, `python3.8/dist-packages` | Ubuntu 20.04 |
| Benign | `/usr/lib/python3.12`, `python312.zip`, `python3.12/dist-packages` | Ubuntu 24.04 |

`dist-packages` là quy ước **riêng của Debian/Ubuntu khi cài qua APT** ⇒ đây là Python hệ thống của
distro, không phải pyenv hay build từ nguồn. Thiết kế gốc giữ nguyên sự bất đối xứng này để mẫu kiểm
tra nằm **đúng phân phối** với tập huấn luyện.

### 2.2 Vì sao không thể "cài Python 3.8 lên 24.04" cho xong

Mục tiêu **không phải** "chạy được Python 3.8", mà là **đường dẫn stdlib phải ra đúng**
`/usr/lib/python3.8/dist-packages` (nếu không, feature nhóm đường dẫn như `User_DIR_Access` sẽ sai):

| Cách | Chạy được 3.8? | Đường dẫn stdlib sinh ra | Khớp log tác giả? |
|---|---|---|---|
| Ubuntu 20.04 (python3.8 hệ thống) | ✅ | `/usr/lib/python3.8/dist-packages` | ✅ **khớp** |
| deadsnakes PPA trên 24.04 | ❌ | — | không hỗ trợ 3.8 cho "noble" |
| pyenv | ✅ | `~/.pyenv/versions/3.8.x/lib/python3.8/` | ❌ sai hẳn |
| Build từ source | ✅ | mặc định `/usr/local/lib/python3.8/` | ❌ sai |
| Docker image `python:3.8` | ✅ | `/usr/local/lib/python3.8/` (Debian base, không có `dist-packages`) | ❌ sai |
| Docker base `ubuntu:20.04` + `apt install python3.8` | ✅ | `/usr/lib/python3.8/dist-packages` | ✅ khớp **nhưng** eBPF phức tạp¹ |

> ¹ Container **dùng chung kernel với host**, không ảo hoá kernel riêng. `filetop-bpfcc`/`opensnoop-bpfcc`/
> `tcpstates-bpfcc` chạy trong container 20.04 vẫn bám kernel của host, cần `--privileged` + mount
> `/sys/kernel/debug` + kernel headers khớp kernel **host**. Rối hơn mà không lợi gì so với dựng thẳng
> 1 VM Ubuntu 20.04.

⇒ **Chỉ có 2 lựa chọn thật:** VM Ubuntu 20.04 thật, hoặc chấp nhận chạy 3.12 cho cả hai lớp (QĐ-1).

### 2.3 Căn cứ thực nghiệm dẫn tới QĐ-1

Mẻ test 14 gói (08 §10) đã chạy **sai môi trường có chủ đích** — gói độc chạy trên Python 3.12/Ubuntu
24.04 — và kết quả **vẫn tốt**: 9/10 gói độc bị bắt đúng với độ tin cậy 98-99% (E0-clean), 3/3 gói lành
đúng. Gói duy nhất sai (`aiotoolsbox`) sai vì lý do **không liên quan OS** (khai dependency thật làm
nhiễu trace — xem 08 §10).

Giải thích: confound OS chủ yếu rò vào qua **một nhóm feature đường dẫn** (`User_DIR_Access`), trong khi
tín hiệu quyết định đến từ hành vi (`Total_System_Calls`, `Pattern_1-5`, nhóm mạng, `Direct_Dependency_Count`).
Với mẫu độc lộ liễu, tín hiệu hành vi lấn át được confound.

### 2.4 Đây chính là "Run A" đã có sẵn trong thiết kế

05 §15 đã mô tả sẵn thí nghiệm này và tự đánh giá là *"phần có giá trị học thuật cao nhất của đồ án"*:

```
Cùng 270 gói, nhãn biết trước
   ├── Run A: TẤT CẢ (cả độc lẫn lành) chạy Ubuntu 24.04 + python3.12   ← QĐ-1 làm cái này
   └── Run B: TẤT CẢ (cả độc lẫn lành) chạy Ubuntu 20.04 + python3.8    ← tạm hoãn
            ↓  so sánh dự đoán giữa A và B
   Đảo hàng loạt  ⇒ 🎯 model học MÔI TRƯỜNG THU THẬP, không học hành vi gói
   Ổn định        ⇒ model thật sự học hành vi — bài báo được củng cố
```

QĐ-1 = làm Run A trước. Không phải bỏ thiết kế, mà là **đảo thứ tự ưu tiên**: thí nghiệm giá trị nhất
được làm trước, bằng hạ tầng đã debug xong, chi phí dựng = 0.

### 2.5 ⚠️ Hai hệ quả BẮT BUỘC ghi vào báo cáo

**(a) Mất khả năng so trực tiếp với Table V của bài báo.** Khác môi trường thu ⇒ số đo được là **số của
mình**, không được phát biểu là "tái lập được X% của bài báo". Phải nói rõ: *"đo trên môi trường thống
nhất 24.04/3.12 cho cả hai lớp, khác với môi trường bất đối xứng của tập huấn luyện"*.

**(b) Chiều lệch đã biết trước — và cách diễn giải kết quả.** Gói độc chạy 3.12 ⇒ feature đường dẫn
trùng chữ ký của lớp **LÀNH** trong tập train ⇒ model bị đẩy về phía "benign" ⇒ **kỳ vọng FN tăng**.

| Kết quả Run A | Kết luận được phép rút ra |
|---|---|
| Recall lớp độc **vẫn cao** | 🎯 Bằng chứng **mạnh**: model học hành vi thật, không học môi trường. Kết quả này *mạnh hơn* một bản tái lập trung thành, vì nó vượt qua phép thử khắc nghiệt hơn. |
| Recall lớp độc **sập** | ❌ **Chưa kết luận được gì.** Không phân biệt được "model chỉ học môi trường" với "model dở thật". Bắt buộc phải chạy Run B (VM 20.04) mới tách được hai khả năng. |

### 2.6 ~~Điều kiện quay lại dựng VM Ubuntu 20.04~~ → **Run B là BẮT BUỘC**

> 🔄 **ĐÃ HUỶ ĐIỀU KIỆN (2026-11-21).** Mục này viết khi chưa đối chiếu [../YC_R49.txt](../yeu-cau/YC_R49.txt).
> YC yêu cầu thẳng *"phân tích tác động của **OS**, thời gian chạy, dependency và sandbox tới quan sát"*
> ⇒ không có Run B thì không có dữ liệu trả lời phần OS. **Run B nay là bắt buộc, không còn phụ thuộc
> vào recall của Run A.** Kế hoạch: [11-KE-HOACH-CHAY.md §7](11-KE-HOACH-CHAY.md); thao tác:
> [src/trace/README.md §4](../../src/trace/README.md); phép so A↔B: 11 §11.
>
> Đồng thời nhóm **bỏ hẳn thí nghiệm sandbox / mạng giả lập** — giữ `netguard` như hiện tại, ghi phần
> "sandbox" ở mức mô tả cấu hình + threat model và **nói rõ giới hạn** trong báo cáo.

Lý do cũ (giữ lại cho rõ lịch sử) — dựng 20.04 chỉ khi:
1. Run A cho recall lớp độc thấp → cần Run B để phân biệt (xem bảng trên), **hoặc**
2. Còn thời gian, muốn hoàn thiện đủ cặp A/B của 05 §15.

Chi phí nếu phải làm: VM mới + kernel 5.4 + bcc 0.12 (cũ hơn nhiều bản đã test) ⇒ **phải lường trước
việc debug lại** các lỗi hạ tầng tương tự 5 lỗi ở 08 §9, vì phiên bản công cụ khác hẳn.

### 2.7 ⚠️ Cảnh báo về kỳ vọng

Mẫu test 10 gói độc **không đa dạng**: 8/10 là biến thể tên của `aiohttp`
(`aaiohttp`, `aihottp`, `aiohhttp`, `aiohtpt`, `aiohtt`, `aiohttpp`, `aioohttp`, `aiothtp`) — gần như
cùng payload. Thực chất chỉ khoảng **3 họ mã độc**. Tỉ lệ 9/10 **không bảo chứng** cho 135 gói độc đa
dạng. Cứ chạy Run A, nhưng đừng coi kết quả mẻ nhỏ là đã xong phần kết luận.

---

## 3. QĐ-2 — Chấm điểm ngay sau mỗi gói

### 3.1 Mục đích

Chạy 270 gói mất nhiều giờ. Nếu hạ tầng hỏng (log rỗng, trace cụt, install fail hàng loạt) mà chỉ phát
hiện ở bước xử lý cuối thì mất trắng cả mẻ. In kết quả từng gói ⇒ **phát hiện sớm, dừng sửa kịp**.

### 3.2 ⚠️ Cái bẫy: không dựng lại được stack ML trong VM 24.04

Artifact `.pkl` được train trên host bằng:

```
Python 3.8.10 · scikit-learn 1.3.2 · numpy 1.24.4 · pandas 2.0.3 · joblib 1.4.2
```

`numpy 1.24.4` và `pandas 2.0.3` **không cài được trên Python 3.12** (numpy hỗ trợ 3.12 từ 1.26, pandas
từ 2.1.x) ⇒ **không thể dựng lại đúng stack này trong VM Ubuntu 24.04**.

Nếu lách bằng cách cài sklearn/numpy mới hơn rồi load pickle cũ → `InconsistentVersionWarning`, và với
pipeline có `CountVectorizer` + `GradientBoosting` thì **có thể load được nhưng cho số sai âm thầm** —
đúng kiểu lỗi tệ nhất cho một cơ chế sinh ra để "nhìn số mà quay đầu".

> Nếu **bắt buộc** phải chấm trong VM: dựng Python 3.8 bằng pyenv **chỉ cho venv chấm điểm**. Việc này
> hoàn toàn hợp lệ về mặt khoa học (scorer **không bị trace**, nên đường dẫn `~/.pyenv/...` của nó không
> ảnh hưởng feature) — nhưng tốn công hơn cách dưới.

### 3.3 Thiết kế: cắt đúng chỗ nối VM ↔ host

Tin tốt: **`extractor/extract_one.py` chỉ dùng stdlib** (`pathlib` + 5 parser con) ⇒ chạy được trong VM
mà **không cần cài gì thêm**, không đụng vào môi trường đo.

| Chạy ở đâu | Làm gì | Phụ thuộc |
|---|---|---|
| **VM** | `extract_one()` → ghi `out/<pkg>/features.json` + in 1 dòng số thô | stdlib, 0 cài đặt |
| **Host** | đọc `features.json` → `train/score.py` → in `pkg → nhãn (xác suất)` | stack 3.8 đã có sẵn |

Kiến trúc gọn nhất cho 1 VM — **vòng lặp điều khiển đặt ở host**:

```
HOST (vòng lặp, mỗi gói một vòng)
  ├─ ssh  dysec@vm  "bash trace_one.sh <pkg> <archive> 1"     ← trace_one.sh GIỮ NGUYÊN
  ├─ ssh  dysec@vm  "python3 vm_extract.py out/<pkg>"         ← stdlib, in dòng số thô
  ├─ scp  out/<pkg>/features.json  →  host
  ├─ python -m train.score ... (host)  →  in "pkg → độc 0.98"
  └─ sang gói kế
```

Đây **chính là orchestrator** mà 09 §1.3 đang thiếu, chỉ ở quy mô 1 VM — làm bây giờ không phí, mở rộng
ra nhiều VM sau này chỉ là thêm vòng lặp ngoài.

### 3.4 Dòng số thô quan trọng hơn điểm ML

Hầu hết ca "số nhìn sai sai" là **hỏng hạ tầng**, không phải lệch tinh vi. Điểm ML trên 1 gói thì nhiễu
và không chẩn đoán được gì. Nên in kèm các số thô sau — chúng bắt được gần như toàn bộ lỗi hạ tầng:

| Số in ra | Bắt được lỗi gì |
|---|---|
| `install_status` | pip fail hàng loạt (sai cờ, sai môi trường) |
| `Total_System_Calls` | = 0 ⇒ strace không gắn được (ptrace_scope) |
| `Total_Paths` | = 0 ⇒ opensnoop chết (quyền root) |
| `Total_Entries` | = 0 ⇒ tcpstates rỗng (lỗi buffering `PYTHONUNBUFFERED`) |
| `Total_Reads` | = 0 ⇒ filetop chết |
| `Direct_Dependency_Count` | bất thường ⇒ parse install log sai |

### 3.5 Không cần gỡ lúc demo

Chấm điểm inline **không làm đổi dữ liệu**: extractor chỉ chạy **sau khi cửa sổ trace đã đóng** (trong
`trace_one.sh`, sau `kill $(jobs -p)` + `wait`), nên 36 feature giống hệt dù chấm ngay hay chấm sau.
Nó thuần tuý là **tiện ích giám sát**, không phải thay đổi phương pháp.

⇒ Chỉ cần ghi 1 dòng trong báo cáo: *"bổ sung chấm điểm inline cho mục đích giám sát chất lượng khi thu
thập; không ảnh hưởng tới giá trị 36 feature vì extractor chạy sau khi cửa sổ quan sát 120s đã đóng"*.
Không bắt buộc phải tắt khi demo.

> ⚠️ Ràng buộc kỹ thuật duy nhất phải giữ: extractor/scorer **không được chạy khi bộ theo dõi của gói kế
> tiếp đã bật**. Với vòng lặp tuần tự ở §3.3 thì điều này tự thoả, vì `trace_one.sh` đã tắt hết bộ theo
> dõi trước khi thoát.

---

## 4. Ảnh hưởng tới các tài liệu khác

| File | Thay đổi |
|---|---|
| [05-THIET-KE-THU-TRACE.md](../2-tai-lap/05-THIET-KE-THU-TRACE.md) §3 | Yêu cầu "VM 20.04 cho gói độc" **tạm hoãn**, không bỏ — xem §2.6 để biết khi nào quay lại |
| 05 §15 | Từ "ngoài phạm vi" → **Run A được đưa vào phạm vi chính** (QĐ-1) |
| 09 §1.2 | Hạ ưu tiên, thành **có điều kiện** |
| 09 §1.3 | Giải quyết một phần bằng orchestrator 1-VM ở §3.3 |
| [08-QUY-TRINH-TEST-MAU-NHO.md](../4-van-hanh/08-QUY-TRINH-TEST-MAU-NHO.md) §7 | Ghi chú "sai môi trường" nay thành **có chủ đích** theo QĐ-1 |

---

## 5. Việc cần code tiếp (theo thứ tự)

1. **`trace/vm_extract.py`** — stdlib thuần, nhận `out/<pkg>`, gọi `extract_one()`, ghi `features.json`,
   in dòng số thô ở §3.4. Chạy trong VM.
2. **`trace/run_remote.sh`** (hoặc `.ps1`) — vòng lặp host ở §3.3: ssh trace → ssh extract → scp → score
   → in điểm. Dùng lại `trace_one.sh` nguyên vẹn.
3. **`train/score_one.py`** hoặc thêm cờ `--input-json` cho `train/score.py` — chấm 1 gói từ
   `features.json` thay vì cả CSV.
4. **`select_new_packages.py`** — chọn 270 gói mới (09 §1.1). **Vẫn là chặn tiến độ lớn nhất**, QĐ-1 và
   QĐ-2 không động tới việc này.
