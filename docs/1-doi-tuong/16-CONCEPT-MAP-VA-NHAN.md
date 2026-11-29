# Concept map, định nghĩa nhãn và phân loại hành vi

> **Phục vụ:** `YC_R49.txt` rubric 1 — "Concept map, threat model, định nghĩa nhãn, bảng đặc trưng".
> Threat model nằm ở [17-THREAT-MODEL.md](17-THREAT-MODEL.md); bảng đặc trưng ở [04-BANG-36-FEATURE.md](04-BANG-36-FEATURE.md).
> **Mọi số liệu trong file này đo trực tiếp trên 270 gói Run B đã thu**, không lấy từ bài báo.
> **Ngày lập:** 2026-11-22

---

## 1. Concept map

```mermaid
flowchart TB
    subgraph ATK["① Kẻ tấn công"]
        A1["Soạn gói độc<br/>payload trong setup.py / build hook"]
        A2["Chọn tên đánh lừa<br/>typosquat · combosquat · lure"]
        A3["Đẩy version cao<br/>(dependency confusion)"]
        A1 --> A4["Publish lên PyPI<br/>(không cần kiểm duyệt)"]
        A2 --> A4
        A3 --> A4
    end

    A4 --> V1

    subgraph VIC["② Nạn nhân"]
        V1["Lập trình viên / CI chạy<br/><b>pip install &lt;gói&gt;</b>"]
        V1 --> V2{"Cơ chế kích hoạt<br/>lúc CÀI ĐẶT"}
        V2 -->|"setup.py<br/>68/135 gói"| V3["Thực thi code tuỳ ý<br/>với quyền của người cài"]
        V2 -->|"pyproject.toml<br/>+ build backend<br/>54/135 gói"| V3
    end

    V3 --> OBS

    subgraph OBS["③ Bề mặt quan sát (cửa sổ 120 giây)"]
        O1["strace<br/>lời gọi hệ thống"]
        O2["opensnoop<br/>đường dẫn mở"]
        O3["filetop<br/>khối lượng đọc/ghi"]
        O4["tcpstates<br/>kết nối TCP"]
        O5["pip stdout<br/>phụ thuộc, trạng thái cài"]
    end

    OBS --> F["④ Trích 36 đặc trưng<br/>22 cột số + 14 cột văn bản"]
    F --> M["⑤ Mô hình ML<br/>GB / RF / DT / SVM"]
    M --> D{"⑥ Phán quyết<br/>độc / lành"}

    subgraph BLIND["⑦ Điểm mù — KHÔNG quan sát được"]
        B1["Payload chỉ chạy lúc <b>import</b>,<br/>không chạy lúc cài"]
        B2["Hành vi <b>trì hoãn</b><br/>(hẹn giờ, điều kiện môi trường)"]
        B3["Gói <b>không cài được</b><br/>37/135 gói độc = 27,4%"]
        B4["Kháng phân tích<br/>(phát hiện sandbox rồi im lặng)"]
    end

    V3 -.->|"nằm ngoài cửa sổ"| BLIND
    BLIND -.->|"làm sai lệch<br/>phán quyết"| D

    style ATK fill:#3a1f1f,stroke:#c0392b,color:#fff
    style VIC fill:#3a2f1f,stroke:#d68910,color:#fff
    style OBS fill:#1f3a2f,stroke:#27ae60,color:#fff
    style BLIND fill:#2f2f3a,stroke:#7f8c8d,color:#fff
    style D fill:#1f2f3a,stroke:#2980b9,color:#fff
```

### Đọc hiểu sơ đồ

| Khối | Nội dung | Bằng chứng đo được trên Run B |
|---|---|---|
| ① Kẻ tấn công | Không cần chiếm quyền gì — PyPI cho publish tự do, không kiểm duyệt nội dung | 8/135 gói dùng version thổi phồng ≥ 99 để thắng việc phân giải phụ thuộc |
| ② Kích hoạt | Mã độc chạy **ngay lúc `pip install`**, trước khi người dùng `import` dòng nào | 68 gói chỉ có `setup.py`, 54 gói chỉ có `pyproject.toml`, 9 gói có cả hai, 4 gói lỗi ngay ở bước cài build dependencies (log không nêu tệp cấu hình); tổng 135 |
| ③ Quan sát | 4 nguồn telemetry kernel/user-space + log pip, cửa sổ cố định 120 giây | 5 loại log/gói × 270 gói |
| ④ Đặc trưng | 36 đặc trưng, 6 nhóm (SysCall, Opensnoop, TCP, Filetop, Install, Pattern) | — |
| ⑤–⑥ Mô hình | Huấn luyện trên 14.271 gói CSV của tác giả, suy luận trên 270 gói mới | recall tốt nhất 70,4% (E0-clean/GB, chỉ tính gói cài thành công) |
| ⑦ Điểm mù | **Phần quan trọng nhất của đồ án** — xem mục 4 | 37/135 gói độc không chạy được dòng code nào |

---

## 2. Định nghĩa nhãn

### 2.1 Nhãn đến từ đâu

| Lớp | Nhãn | Nguồn | Số gói (Run B) |
|---|---|---|---|
| Độc hại | `Level = 1` | `pypi_malregistry` — kho gói PyPI đã bị xác nhận độc hại và gỡ khỏi index | 135 |
| Lành tính | `Level = 0` | Danh sách gói tải nhiều nhất trên `pypistats.org/top` | 135 |

**Nguyên tắc chọn:** 270 gói đều **không nằm trong 14.271 gói** mà tác giả dùng để huấn luyện (đối chiếu tên đã chuẩn hoá PEP 503). Đây là điều kiện bắt buộc để phép đo là *đánh giá ngoài tập huấn luyện*, không phải đo lại trên dữ liệu đã học.

### 2.2 "Độc hại" ở đây nghĩa chính xác là gì

Nhãn **không** phải kết luận của nhóm sau khi phân tích mã. Nhãn nghĩa là: *gói này đã được cộng đồng/registry ghi nhận là độc hại tại thời điểm thu thập*. Nhóm **kế thừa** nhãn, không tự gán.

Hệ quả bắt buộc ghi vào báo cáo: nhãn kế thừa thì cũng kế thừa luôn sai sót của nguồn.

### 2.3 Nhiễu nhãn đã phát hiện — phải nêu rõ

Rà tên 135 gói độc cho thấy **13 gói (9,6%)** mang dấu hiệu là **mẫu thử nghiệm của nhà nghiên cứu bảo mật**, không phải mã độc thật nhắm vào nạn nhân:

```
aet_test-1.0.1              atlasctf_21_prod_14-99.99.99.1    blobhunter_depconf_poc-999.0.0
ctf-q21-empire-tmp-...      ctf_toolkit-0.1.0                 gt_tester_exp_profiler_exp_...
iscc_flag-0.0.1             mi_test_99_tuapellido-99.9        my_pipeline_watcher_poc-...
test422-1.0.1               testcatplzignore-0.0.1            thisismytest-2.0.0
veriftest1asdlaaa-1
```

Các gói này thường là **PoC dependency-confusion** do chính nhân viên bảo mật của doanh nghiệp đẩy lên để kiểm tra hệ thống của họ (`blobhunter_depconf_poc`, `my_pipeline_watcher_poc`), hoặc **mẫu CTF** (`ctf_toolkit`, `iscc_flag`, `atlasctf_...`). Chúng vẫn bị registry gắn nhãn độc vì *hành vi* giống hệt (gọi về máy chủ ngoài lúc cài), nhưng **ý đồ** khác hẳn.

→ Ảnh hưởng: nhóm này làm **ranh giới nhãn mờ đi**, và phải được nêu khi diễn giải cả FN lẫn FP. Không loại chúng khỏi tập đánh giá (vì loại bỏ cũng là một dạng thiên lệch), nhưng phải báo cáo tỉ lệ.

### 2.4 Phân tầng theo trạng thái cài đặt — bắt buộc khi đọc kết quả

Nhãn `Level` **không** đồng nghĩa với "đã quan sát được hành vi". Mỗi gói có thêm cột `install_status`:

| `install_status` | Ý nghĩa | Gói độc (Run B) |
|---|---|---|
| `success` | Cài xong, code của gói **đã thực sự chạy** | 98 |
| `build_failed` | Lỗi build, code gói **chưa từng chạy** | 19 |
| `unknown` | Không xác định được từ log | 11 |
| `no_distribution` | pip không tìm được bản phân phối phù hợp | 4 |
| `missing_setup` | Thiếu `setup.py` | 3 |

**Chỉ 98/135 gói độc (72,6%) thực sự thực thi code.** Mọi con số recall phải báo cáo **tách hai tầng**: toàn bộ 135 gói (phản ánh thực tế vận hành) và riêng 98 gói `success` (phản ánh năng lực thật của mô hình). Gộp chung là che mất chính phát hiện quan trọng.

---

## 3. Phân loại kỹ thuật tấn công (TTP) quan sát được

| TTP | Cơ chế | Bằng chứng trên 135 gói độc |
|---|---|---|
| **Typosquatting** | Tên sai chính tả 1–2 ký tự so với gói phổ biến | `py_requests` (↔ `requests`), `pyrogrom` (↔ `pyrogram`), `fsspecc` (↔ `fsspec`), `spyderlib` (↔ `spyder`) |
| **Combosquatting** | Tên = gói thật + hậu tố nghe hợp lý | `web3-request`, `web3_checksums`, `telethon_pro_safe`, `mlflow_ui`, `ariadne_federation` |
| **Dependency confusion** | Trùng tên gói nội bộ + **version thổi phồng** để thắng phân giải | 8 gói version ≥ 99: `999.0.0`, `99999.99999.1`, `99.99.99.1` |
| **Lure / trojan theo chủ đề** | Giả làm SDK tiền mã hoá, công cụ hot | `dexscreener_charts`, `polymarkets_sdk`, `tronlinknet`, `gemini_ai_api`, `anthropic_sdk` |
| **Gọi về máy chủ ngoài lúc cài** | Beacon/exfil ngay trong `pip install` | **12/135 gói (8,9%)** kết nối tới đích **không hề xuất hiện** trong toàn bộ traffic của 135 gói lành |

### 3.1 Đích mạng chỉ thấy ở gói độc

Đối chiếu tập IP đích của 135 gói lành (20 IP) với 135 gói độc (31 IP) → **16 IP chỉ xuất hiện phía gói độc**.

Toàn bộ 20 IP phía gói lành đều thuộc **hạ tầng phân phối phần mềm hợp lệ**: CDN của PyPI (Fastly `151.101.*`), kho Ubuntu/Canonical (`91.189.91.*`, `185.125.190.*`) và Azure/GitHub (`20.205.243.165`, `20.247.166.64`).

16 IP riêng của gói độc thì khác hẳn: nhiều địa chỉ núp sau Cloudflare (`104.21.*`, `172.67.*`) và VPS thuê lẻ (`206.189.156.69` — DigitalOcean, `178.238.230.10`, `54.172.45.38` — AWS), kể cả `127.0.0.1` (thử kết nối dịch vụ nội bộ).

Đây là **tín hiệu hành vi độc rõ ràng nhất** quan sát được — và cũng là bằng chứng cho thấy việc cho phép ra Internet trong môi trường thí nghiệm là một rủi ro có thật (xem [17-THREAT-MODEL.md](17-THREAT-MODEL.md) mục 4).

---

## 4. Các điểm dễ gây nhầm lẫn (bắt buộc cho rubric 1 mức khá/giỏi)

### 4.1 Gói lành cũng làm đúng những việc "trông như độc"

Gói lành hiện đại khi cài **cũng** tải file từ Internet, ghi vào `/home`, `/tmp`, sinh tiến trình con, mở hàng nghìn file. Về mặt telemetry thô, `pip install requests` và một gói độc tải payload **không khác nhau về loại hành vi**, chỉ khác về *đích đến* và *nội dung* — mà hai thứ đó lại **không nằm trong 36 đặc trưng**.

### 4.2 Gói lành có install hook hợp lệ

Nhiều gói lành chạy code lúc cài một cách chính đáng (biên dịch extension C, sinh file cấu hình). Đây là **nguồn FP có cơ sở**, không phải lỗi gán nhãn.

### 4.3 Số lượng phụ thuộc là đặc trưng gây nhầm lẫn mạnh nhất

Trong tập huấn luyện của tác giả: **1/7.127 gói độc** khai phụ thuộc trực tiếp, so với **3.597/7.144 gói lành (50,4%)**. Mô hình vì thế học được một quy tắc gần tuyệt đối — *"có phụ thuộc ⇒ lành"* — đúng 99,986% trên tập huấn luyện.

Trên 98 gói độc cài thành công của Run B: **29 gói khai phụ thuộc thật** (trung vị 10 artifact phải tải), và **toàn bộ 29 gói đều bị bỏ sót**. Nhóm 69 gói không phụ thuộc thì bị bắt gần như tuyệt đối.

→ Đây **không phải lỗi mô hình hay lỗi hạ tầng**, mà là **đặc trưng tương quan giả** sinh ra từ cách tập huấn luyện được thu thập. Chi tiết và số liệu đầy đủ: xem phần phân tích kết quả.

**Đã kiểm chứng bằng thực nghiệm có kiểm soát (phản chứng), không chỉ tương quan quan sát được.** Lấy 8 gói độc đang bị mô hình bắt đúng với độ tin cậy 0,96–0,99 (toàn bộ `Direct_Dependency_Count = 0`, chỉ có `setup.py`), chèn đúng 2 dòng `install_requires=["requests", "aiohttp"]` vào đầu `setup.py` bằng cách bọc `setuptools.setup`, **không sửa bất kỳ dòng payload nào**, rồi trace lại trên cùng VM, cùng snapshot sạch:

| | Trước (0 dependency, nguyên bản) | Sau (+2 dependency thật) |
|---|---|---|
| Recall trên 8 gói | **8/8 (100%)** | **0/8 (0%)** |
| `proba_malicious` (E0-clean, trung vị) | 0,987 → "độc" | 0,006 → "lành" |
| `Total_System_Calls` (trung vị) | 1.446 | 27.755 |

Cả 8/8 gói lật từ "độc" sang "lành" trên **cả ba biến thể mô hình** (E0-clean, E1, E2) — không phải đặc thù của một cấu hình. Thêm dependency thật kéo theo toàn bộ khối lượng cài đặt (tải + build + cài thêm ~13 artifact), đẩy luôn các đặc trưng khối lượng khác (không riêng `Direct_Dependency_Count`) về đúng vùng giá trị của gói lành.

**Tách biến: cái gì thực sự làm mô hình lật?** Thêm dependency thật làm thay đổi đồng thời hai thứ (cột đếm dependency và khối lượng cài đặt), nên đã hoán đổi từng nhóm đặc trưng giữa bản gốc (PRE) và bản phản chứng (CF) trên cùng 8 gói (`analysis/ablate_dependency.py`). Số gói còn bị bắt, trên nền PRE (ban đầu 8/8):

| Nhóm được đổi sang giá trị CF | E0-clean | E1 | E2 |
|---|---|---|---|
| chỉ `Direct_Dependency_Count` (**1 cột**) | **0/8** | 8/8 | 8/8 |
| chỉ nhóm SysCall (6 cột đếm) | 8/8 | **0/8** | **0/8** |
| chỉ nhóm Opensnoop (7 cột đường dẫn) | 8/8 | 4/8 | 4/8 |
| Filetop / TCP / Pattern | 8/8 | 8/8 | 8/8 |
| đổi hết (= CF) | 0/8 | 0/8 | 0/8 |

Và chiều ngược lại: trên nền CF, chỉ trả `Direct_Dependency_Count` về giá trị gốc thì E0-clean **bắt lại 8/8** (proba trung vị 0,883).

→ Có **hai cơ chế khác nhau cho cùng một lỗ hổng**. Với E0-clean, **một cột duy nhất** (`Direct_Dependency_Count`) là điều kiện cần và đủ: mô hình dùng nó làm đường tắt. Khi cột này bị bỏ (E1/E2), mô hình chuyển sang dựa vào **khối lượng syscall** (cùng phản ánh quy mô cài đặt) và lỗ hổng vẫn nguyên, chỉ đổi chỗ bám. Vì vậy **bỏ cột dependency không vá được lỗ hổng**, chỉ làm lộ cơ chế dự phòng.

**Hệ quả an ninh trực tiếp:** đây là cách bỏ qua hệ thống phát hiện với chi phí tấn công gần như bằng 0 — không cần làm rối mã, không cần kỹ thuật kháng phân tích, chỉ cần khai thêm vài dòng phụ thuộc hợp lệ. Xem phân tích đầy đủ ở [17-THREAT-MODEL.md](17-THREAT-MODEL.md) Phần A mục 6.

**Đối chiếu với mức nhiễu nền (R5).** Để khẳng định độ lật trên không phải do nhiễu đo đạc, đã đo riêng mức nhiễu khi chạy lại nguyên trạng (không đổi gì) 10 gói độc + 10 gói lành `success` của Run B trên cùng VM: **0/20 gói đổi nhãn dự đoán**, lệch `proba_malicious` trung vị chỉ 0,24% (tối đa 2,68%). Mức lật 100%→0% ở thí nghiệm phản chứng lớn hơn biên độ nhiễu nền hơn 35 lần — không thể giải thích bằng ngẫu nhiên của phép đo.

### 4.4 Mã độc không chạy được vẫn bị đoán là độc

Trong 37 gói độc **không cài được** (trace gần như rỗng), mô hình vẫn đoán "độc" tới **67,6%**. Nghĩa là mô hình **không phân biệt được** "không có hành vi độc" với "chưa từng chạy được dòng nào" — một dạng *đúng vì lý do sai*, và tuyệt đối không được tính vào recall như một thành công.

---

## 5. Câu hỏi nghiên cứu

| Mã | Câu hỏi | Trạng thái |
|---|---|---|
| **RQ1** | Có tái lập được pipeline DySec (36 đặc trưng + mô hình) từ mô tả trong bài báo không? | ✅ đã trả lời — tái lập được, đối chiếu với CSV tác giả khớp 94–100% ở hầu hết nhóm đặc trưng |
| **RQ2** | Nhóm đặc trưng TCP có gây nhiễu/rò rỉ không? So E0 (đủ 36) với E1/E2 (bỏ dần) | ✅ đã trả lời — nhóm TCP **không** có tác dụng; nhóm Install (đếm dependency) mới là cái neo giữ mô hình ổn định (đặt về 0: 0→94/111 gói lành bị đoán nhầm). Xem [18-KET-QUA-SO-SANH-A-B.md](../3-thuc-nghiem/18-KET-QUA-SO-SANH-A-B.md) |
| **RQ3** | Mô hình huấn luyện trên dữ liệu 2023–2024 còn hiệu quả trên gói PyPI 2025–2026 không? | ✅ đã trả lời — recall tụt còn 70,4%, nguyên nhân là domain shift ở đặc trưng phụ thuộc (mục 4.3) |
| **RQ4** | Môi trường hệ điều hành (Ubuntu 20.04/Python 3.8 vs 24.04/Python 3.12) ảnh hưởng thế nào tới quan sát và tới phán quyết? | ✅ đã trả lời — E0-clean ổn định qua OS (0 gói đổi nhãn), E1/E2 bị 24.04 đẩy lệch một chiều về "độc" (FPR 3,4%→76,0%). Chưa tách được yếu tố nào trong OS/Python/kernel chịu trách nhiệm. Xem [18-KET-QUA-SO-SANH-A-B.md](../3-thuc-nghiem/18-KET-QUA-SO-SANH-A-B.md) |
| **RQ5** | Đặc trưng phụ thuộc có quan hệ **nhân quả** với phán quyết, hay chỉ là tương quan quan sát được? | ✅ đã trả lời — thí nghiệm phản chứng: thêm dependency thật vào 8 gói đang bị bắt đúng, giữ nguyên payload, lật 8/8 dự đoán sang "lành" (mục 4.3) |

### 5.1 Độ tái lập của phép đo (R5)

Chạy lại **nguyên trạng** (không đổi gì) 10 gói độc + 10 gói lành `success` của Run B trên cùng VM, cùng snapshot: **0/20 gói đổi nhãn dự đoán**, lệch `proba_malicious` trung vị 0,24% (tối đa 2,68%). Đây là đường nền nhiễu dùng để phân biệt "khác do chạy lại" với "khác do đổi môi trường/đổi dữ liệu" ở mọi so sánh khác trong đồ án (RQ4, RQ5).
