# Phân tích repo QUT-DV25 — Hồ sơ tái lập (phần 3)

> **Tài liệu này là gì:** toàn bộ thông tin trích xuất từ **repo dataset chính thức `QUT-DV25/`** của cùng nhóm tác giả — gồm README (888 dòng), 2 file PDF, 7 shell script, 3 file Python và 27 notebook.
> **Chưa đọc:** `QUT-DV25_Datasets/` (log thô).
> **Đọc kèm:** [01-PHAN-TICH-BAI-BAO-DySec.md](01-PHAN-TICH-BAI-BAO-DySec.md) · [02-PHAN-TICH-REPO-DySec.md](02-PHAN-TICH-REPO-DySec.md)
> **Ngày lập:** 2026-11-20

---

## MỤC LỤC

- [0. Thuật ngữ mới](#0-thuật-ngữ-mới)
- [1. Kiểm kê repo](#1-kiểm-kê-repo)
- [2. 🎯 Bốn phát hiện quyết định](#2--bốn-phát-hiện-quyết-định)
- [3. Thông tin dataset chính thức](#3-thông-tin-dataset-chính-thức)
- [4. ✅ Xác nhận cứng kiến trúc ARM64](#4--xác-nhận-cứng-kiến-trúc-arm64)
- [5. Phase (i) — Thu thập dữ liệu](#5-phase-i--thu-thập-dữ-liệu)
- [6. Phase (ii) — Gán nhãn và xác thực](#6-phase-ii--gán-nhãn-và-xác-thực)
- [7. Phase (iii) — Thu trace](#7-phase-iii--thu-trace)
- [8. 🚨 Pipeline huấn luyện THẬT](#8--pipeline-huấn-luyện-thật)
- [9. 36/36 feature + xác nhận "56 chuỗi pattern"](#9-3636-feature--xác-nhận-56-chuỗi-pattern)
- [10. Mâu thuẫn mới phát sinh](#10-mâu-thuẫn-mới-phát-sinh)
- [11. Vẫn thiếu gì](#11-vẫn-thiếu-gì)
- [12. Bảng gap cập nhật G1–G23](#12-bảng-gap-cập-nhật-g1g23)
- [13. Đặc tả cập nhật cho bản tái lập](#13-đặc-tả-cập-nhật-cho-bản-tái-lập)
- [14. Việc cần làm tiếp](#14-việc-cần-làm-tiếp)

---

## 0. Thuật ngữ mới

| Thuật ngữ | Giải thích ngắn |
|---|---|
| **`CountVectorizer`** | Công cụ sklearn biến văn bản thành vector **đếm tần suất**. `ngram_range=(2,3)` nghĩa là đếm mọi cụm **2 từ và 3 từ liên tiếp**. Trên văn bản dài sẽ sinh ra **hàng trăm nghìn chiều**. |
| **`TfidfVectorizer`** | Giống trên nhưng có trọng số: từ xuất hiện ở ít tài liệu thì quan trọng hơn. |
| **`StandardScaler(with_mean=False)`** | Chuẩn hoá về **độ lệch chuẩn = 1** nhưng **không trừ trung bình**. Bắt buộc phải `with_mean=False` khi dữ liệu ở dạng ma trận thưa, vì trừ trung bình sẽ làm ma trận đặc lại và nổ bộ nhớ. **Khác hẳn Min-Max** (ép về [0,1]). |
| **Ma trận thưa (sparse)** | Cách lưu ma trận mà hầu hết ô bằng 0 — chỉ lưu vị trí khác 0. `csr_matrix` là một định dạng; `hstack` ghép các ma trận thưa theo chiều ngang. |
| **`packagetype`** | Trường trong PyPI JSON API cho biết file là `sdist` (mã nguồn) hay `bdist_wheel` (đã build). |
| **`pypi_malregistry`** | Kho lưu trữ công khai các gói PyPI độc hại dưới dạng `.tar.gz`, cấu trúc `<tên gói>/<phiên bản>.tar.gz`. **Nguồn gói độc của QUT-DV25.** |
| **Harvard Dataverse** | Nền tảng lưu trữ dataset học thuật. QUT-DV25 có DOI `10.7910/DVN/LBMXJY`. |
| **Croissant** | Chuẩn metadata của MLCommons để mô tả dataset ML. |
| **`cohen_kappa_score`** | Chỉ số đo mức đồng thuận có hiệu chỉnh theo may rủi. Cao hơn accuracy về mặt chặt chẽ khi lớp mất cân bằng. |
| **Nhiễm chéo train/test (contamination)** | Mẫu trong tập kiểm tra đã từng xuất hiện ở tập huấn luyện ⇒ điểm kiểm tra bị thổi phồng, không còn phản ánh năng lực thật. |

---

## 1. Kiểm kê repo

**377 file** — phong phú hơn hẳn repo `DySec/`.

| Loại | SL | So với repo DySec |
|---|---|---|
| `.ipynb` | **27** | DySec chỉ có 3 |
| `.sh` | **7** | DySec có 1 (3 script gộp) |
| `.py` | **3** | DySec có 0 |
| `.csv` | 11 | 9 |
| `.pdf` | 5 | 1 |
| `.md` | 2 | 1 |
| `.json` | 2 | 0 |
| `.png`/`.jpg` | 250 | 236 |
| `.pkl` | 54 | 54 (trùng) |
| `.keras` / `.pth` | 2 | 0 — **model CNN + Transformer** |

**Cấu trúc:** Phase (i) Dataset Collection → Phase (ii) Dataset Labeling and Validation → Phase (iii) Trace Extraction → Technical Validation and Benchmarks.

> Lưu ý: `Preprocessing-0/1/2.ipynb` trong repo này **trùng y hệt** (cùng kích thước byte) với bản trong repo DySec. Các file `.pkl` và `model_comparison_results.csv` cũng trùng.

---

## 2. 🎯 Bốn phát hiện quyết định

### 2.1 Nguồn gốc gói độc — **`pypi_malregistry`**

`validation.py`:
```python
zip_file_path = 'Dataset/pypi_malregistry.zip'
...
if file.endswith('.tar.gz'):
    package_name = parts[-3]
    version = parts[-2].replace('.tar.gz', '')
```

**`pypi_malregistry`** là archive công khai lưu các gói PyPI độc hại dưới dạng `.tar.gz`, cấu trúc `<tên gói>/<phiên bản>.tar.gz`.

⇒ **Giải quyết nghịch lý "gói đã bị gỡ khỏi PyPI thì cài kiểu gì"**: họ có sẵn file ở local. Script `trace.sh` công bố (cài theo tên) **không phải thứ đã dùng thật**.
⇒ **Đây cũng là nguồn mày dùng được** nếu cần thu trace lại.

### 2.2 🎯 Không có confound wheel/sdist — **G8 ĐÓNG**

`DownloadSelectedBenignPackages.ipynb`:
```python
# Ưu tiên .zip
file_url = next((f['url'] for f in data['urls']
                 if f['packagetype'] == 'sdist' and f['filename'].endswith('.zip')), None)
# Không có thì lùi về .tar.gz
if not file_url:
    file_url = next((f['url'] for f in data['urls']
                     if f['packagetype'] == 'sdist' and f['filename'].endswith('.tar.gz')), None)
if file_url:  tải về
else:         skipped_packages.append(...)   # "No source file (.zip or .tar.gz) found"
```

**Lọc tường minh `packagetype == 'sdist'`.** Gói chỉ có wheel bị **loại khỏi dataset**, không tải.

⇒ **Gói lành và gói độc đều là sdist.** Mô tả trong bài báo đúng; `trace.sh` công bố mới là bản sai.

⚠️ **Hai điều kiện vẫn còn lại:**
1. **Selection bias:** gói phổ biến chỉ phát hành wheel đều bị loại ⇒ tập benign lệch về phía gói còn duy trì sdist
2. **Chưa loại trừ ở khâu trace:** nếu lúc trace chạy `pip install <tên>` thì pip vẫn ưu tiên wheel dù gói có sdist. Bằng chứng cuối cùng phải lấy từ `*_install_log.txt` trong log thô

### 2.3 🚨 Nguồn gốc 168,778 feature — **`CountVectorizer(ngram_range=(2,3))`**

Xem §8. Toàn bộ cột dạng text được **gộp thành một chuỗi**, rồi đếm mọi cụm 2–3 từ liên tiếp.

### 2.4 Tập benign gồm **hai nguồn**, bài báo chỉ mô tả một

`FinalSelectedBenignPackages.ipynb`:
```python
top_500_csv_df = csv_df.nlargest(500, 'downloads')              # Step 6: TOP 500 tải nhiều nhất
excel_df = pd.read_excel(".../Step 5 ConsiderableBenignPackages/...")  # đối ứng similarity
combined_df = pd.concat([excel_df, top_500_csv_df])
```

⇒ Tập benign = **gói đối ứng tìm bằng similarity** + **500 gói PyPI phổ biến nhất**.

🚨 **Nghi vấn nhiễm chéo (G23):** bài báo nói tập RQ3 lấy *"500 benign từ gói phổ biến và tải nhiều nhất, **chưa từng được model nhìn thấy**"*. Nếu 500 gói phổ biến đã nằm trong tập train thì tuyên bố "unseen" của RQ3 bị đe doạ. **Cần đối chiếu danh sách thật để kết luận.**

---

## 3. Thông tin dataset chính thức

### 3.1 Phiên bản phần mềm — lần đầu được công bố đầy đủ

| Thành phần | Phiên bản |
|---|---|
| eBPF | **v0.20.0** |
| Ubuntu | **24.04 LTS** |
| Python | **3.8 – 3.12** |
| bpftool | **v7.4.0** |
| bpftrace | **v0.20.2** |
| linux-headers | **6.8.0-1012-raspi** ← kernel flavor `-raspi` = ARM64 |
| Phần cứng | **Raspberry Pi 4** |
| pip (chỉ cho chạy notebook) | **≥ 21.0** |

> **Vẫn KHÔNG có phiên bản pip dùng lúc thu trace.** Con số 21.0 là yêu cầu để chạy notebook phân tích, không phải cho khâu cài gói.

### 3.2 Thống kê dataset

| Chỉ số | Giá trị |
|---|---|
| Số biến | **38** (PDF) / **36** (README) ⇒ 36 feature + `Package_Name` + `Labels` |
| Số quan sát | 14,271 |
| Ô thiếu | 0 (0.0%) |
| Dòng trùng | 0 (0.0%) |
| **Kích thước log thô** | **2.2 TB** |
| Kích thước sau xử lý | 3.6 GB |

**Phân loại biến** — hai tài liệu cho hai cách khác nhau, nhưng **đều thống nhất 11 biến số**:

| | Text | Categorical | Pattern | Numeric |
|---|---|---|---|---|
| PDF (38 biến) | 18 | 9 | — | **11** |
| README (36 biến) | — | 14 | 11 | **11** |

### 3.3 Hạ tầng

- **16 Raspberry Pi 4** chia 2 cluster, hostname `TruNETS-QUT-1..16.local`, IP `192.168.0.50–65`, router `192.168.0.1`
- RAM 4 GB mỗi node, riêng node 13 là 16 GB
- UFW: chỉ mở SSH vào, **outbound mở hoàn toàn** ⇒ xác nhận lại **không air-gap**
- `avahi-daemon` (mDNS) → sinh traffic multicast nền, parser cần lọc

### 3.4 Công bố

- **DOI:** `10.7910/DVN/LBMXJY` (Harvard Dataverse)
- **Ngày công bố:** 08/05/2025
- **Trích dẫn:** Mehedi, Sk Tanzir; Jurdak, Raja; Islam, Chadni; Ramachandran, Gowri. (2025). QUT-DV25 [Data set]. Harvard Dataverse.
- Có `Croissant.json` (chuẩn metadata MLCommons) — đã pass validation

### 3.5 🔴 Mâu thuẫn: khoảng thời gian thu dữ liệu

| Nguồn | Khoảng thời gian |
|---|---|
| **Bài báo** | **11/2021 – 06/2024** |
| **QUT-DV25 (README + PDF)** | **01/06/2024 – 28/12/2024** |

Hai khoảng **không giao nhau**. Không rõ cái nào đúng.

---

## 4. ✅ Xác nhận cứng kiến trúc ARM64

`OS Name and Version.txt` ghi `ubuntu-24.04-desktop-amd64.iso` — thoạt nhìn mâu thuẫn. Nhưng đó chỉ là danh sách ảnh OS của cả phòng lab (Pi Imager + desktop + Windows), không phải node thu trace.

**Kiểm chứng dứt khoát bằng grep syscall trên toàn bộ 27 notebook:**

| x86-only / legacy (ARM64 KHÔNG có) | Số lần | ARM64-style | Số lần |
|---|---|---|---|
| `arch_prctl` | **0** | `openat` | 168 |
| `fork` | **0** | `newfstatat` | 330 |
| `dup2` | **0** | `clone` | 12 |
| `pipe` | **0** | `dup3` | 20 |
| `poll` · `alarm` · `creat` · `select` | **0** | `pipe2` | 6 |

`arch_prctl` được gọi ở **mọi lần exec** trên x86_64 — xuất hiện 0 lần là bằng chứng không thể chối. Cặp `dup3`/`pipe2` có mà `dup2`/`pipe` không có chính là chữ ký ARM64.

> 🎯 **Cảnh báo kiến trúc ở §13.4 file 02 đứng vững.** Train trên log ARM64 rồi test trên trace x86_64 sẽ làm hỏng toàn bộ 10 feature Pattern.

---

## 5. Phase (i) — Thu thập dữ liệu

### 5.1 Quy trình 4 bước

| Bước | File | Nội dung |
|---|---|---|
| 1 | `MaliciousPackagesNameAndVersion.ipynb` | Lập danh sách tên + phiên bản gói độc |
| 2 | `MaliciousPackagesDetailsFromDifferentWebsites.ipynb` | Đối chiếu thông tin từ nhiều nguồn web (`..._REST.csv` 6.5 MB) |
| 3 | `SimilarityCheck.py` + `runSimilarityChecking.sh` | Tìm gói lành đối ứng |
| 4 | `CounterpartBenignPackages` → `DownloadSelectedBenignPackages` → `FinalSelectedBenignPackages` | Chốt và tải gói lành |

### 5.2 ✅ G6 ĐÓNG — thuật toán similarity

`SimilarityCheck.py`:
```python
SIMILARITY_THRESHOLD = 0.20     # ngưỡng chấp nhận  ← ngưỡng VẬN HÀNH
BEST_LOG_THRESHOLD   = 0.50     # chỉ để ghi log
LOG_THRESHOLD        = 0.90     # chỉ để ghi log
```

**Cơ chế:**
1. Tải **toàn bộ** danh sách gói từ `https://pypi.org/simple/`
2. **TF-IDF** trên tên gói → **cosine similarity**
3. Giữ **top-1** match duy nhất (`best_matches[0]`), miễn là ≥ 0.20
4. Lấy phiên bản bằng `max(releases.keys())`

**Hai vấn đề trong code:**
- `max(releases.keys())` so sánh **chuỗi**, không phải semver ⇒ `"9.0" > "10.0"` — **bug thật**
- Tải lại toàn bộ index PyPI và fit lại `TfidfVectorizer` trên ~500k tên gói cho **mỗi** gói độc — cực kỳ lãng phí

Bốn thuật toán trong bài (SM/LS/JS/CS) là 4 biến thể của script này, mỗi cái ghi một file log riêng. **"String Matching (SM)" = `SequenceMatcher` của difflib** (suy từ tên file `SequenceMatcherSimilarity.log`).

### 5.3 Tập benign = 2 nguồn

Xem §2.4. `Step 5 ConsiderableBenignPackages` (đối ứng similarity) + `Step 6 MostPopularBenignPackages` (top 500 theo lượt tải).

---

## 6. Phase (ii) — Gán nhãn và xác thực

### 6.1 ✅ G7 ĐÓNG — ngưỡng VirusTotal

`validation.py` chỉ **ghi lại** số liệu vào `scan_results.csv`:
```python
malicious_count   = last_analysis_stats.get('malicious', 0)
suspicious_count  = last_analysis_stats.get('suspicious', 0)
undetected_count  = last_analysis_stats.get('undetected', 0)
harmless_count    = last_analysis_stats.get('harmless', 0)
popular_threat_name / popular_threat_category / suggested_threat_label
```

Quyết định nằm ở notebook phân tích:
```python
(data['malicious_count'] == 0).sum()
(data['malicious_count'] >  0).sum()
```

→ **Ngưỡng = `malicious_count > 0`**, tức **chỉ cần 1 trong 62 vendor gắn cờ**.

> ⚠️ Ngưỡng rất lỏng. Một hit đơn lẻ trên VirusTotal nổi tiếng là nhiễu. Khi tái lập nên thử thêm ngưỡng ≥2 hoặc ≥3 và báo cáo độ nhạy của kết quả theo ngưỡng.

### 6.2 Chi tiết kỹ thuật

- Upload file để quét bằng `client.scan_file_async()` (thư viện `vt`)
- Giới hạn **20,000 request/ngày** (gói academic); chạm trần thì `sleep` tới nửa đêm
- `time.sleep(15)` giữa các lần, retry 3 lần với backoff 30→60→120s
- `aiohttp.TCPConnector(ssl=False)` — **tắt xác thực SSL**
- Lưu tiến độ mỗi 5 file
- Nguồn: malicious ← `Dataset/pypi_malregistry.zip`; benign ← thư mục `Benign_Dataset`

### 6.3 🔑 Lưu ý bảo mật

**API key VirusTotal thật bị commit thẳng vào `validation.py` và `MaliciousValidatorHPC.ipynb`** (`0cb4de...8026a2`). Đây là credential của tác giả bị lộ trong repo công khai.

→ Đừng dùng. Nên ghi vào đồ án như một ghi chú về thực hành bảo mật trong nghiên cứu học thuật.

---

## 7. Phase (iii) — Thu trace

### 7.1 Hai bộ script riêng cho malicious và benign

Repo này tách rõ: `Step 2 Malicious Packages Traces/` và `Step 3 Benign Packages Traces/`, mỗi thư mục có `prerequisites.sh` + `trace.sh`.

`prerequisites.sh` của hai bên **giống hệt nhau**.

### 7.2 🔴 `trace.sh` — ba điểm khác nhau giữa hai lớp

```diff
  diff malicious/trace.sh benign/trace.sh
- 12: PackageName="setuptools"
- 44:     delete_if_exists "$VENV_PATH"          # trong clear_package_files
- 65: pip install $PackageName --break-system-packages
```

| Khác biệt | Bản malicious | Bản benign | Hệ quả |
|---|---|---|---|
| Cài sẵn `setuptools` trước khi bật tracer | ✅ có | ❌ không | venv hai lớp có trạng thái build backend khác nhau |
| Xoá venv khi dọn dẹp | ✅ có | ❌ **không** | **venv benign tồn tại qua các lần retry** ⇒ lần thử thứ 2 dùng venv đã bẩn |

> Đây là **bất đối xứng xử lý giữa hai lớp** — một rủi ro phương pháp luận cần ghi nhận.

### 7.3 `monitor.sh` KHÔNG tồn tại

Cả ba tài liệu (README + 2 PDF) đều liệt kê `monitor.sh` trong cây thư mục, và `trace.sh` gọi `sudo ./monitor.sh`. Nhưng **file không có trong repo**.

May mắn: bản nhúng trong file `.sh` gộp của repo `DySec/` đã có — xem §2.3 file 02.

### 7.4 Danh sách file "ma" khác

Tài liệu liệt kê nhưng repo không có: `benign_run.sh`, `Analysis_BenignValidator.ipynb`, `MetadataAnalysis.ipynb`, `StaticAnalysis.ipynb`, `CNN_Training and Validation.ipynb`, `requirements.txt`, `Run Procedure for Model Training and Evaluation.pdf`.

---

## 8. 🚨 Pipeline huấn luyện THẬT

Đây là thứ **cả repo DySec lẫn bài báo đều không có**. Nằm trong `TML CombinedTraces.ipynb`.

### 8.1 Mã nguồn lõi

```python
file_path = 'D:/Final Version/Step 14 CombinedTraces/CombinedDataset/FinalCombinedBenignMaliciousDataset-v3.csv'
data = pd.read_csv(file_path)

# 1. Bỏ cột ID
if 'Package_Name' in data.columns:
    data = data.drop(columns=['Package_Name'])

# 2. GỘP TẤT CẢ cột dạng text thành MỘT chuỗi duy nhất
categorical_columns = [c for c in data.columns if data[c].dtype == 'object' and c != 'Level']
data['Combined_Categorical'] = data[categorical_columns].fillna('').astype(str).agg(' '.join, axis=1)

# 3. ĐẾM mọi cụm 2 từ và 3 từ liên tiếp  ← NGUỒN 168,778 CHIỀU
vectorizer = CountVectorizer(ngram_range=(2, 3))
categorical_ngrams = vectorizer.fit_transform(data['Combined_Categorical'])

# 4. Cột số
numerical_columns = [c for c in data.columns
                     if pd.to_numeric(data[c], errors='coerce').notnull().all() and c != 'Level']
numerical_features = data[numerical_columns].fillna(0).astype(float)

# 5. Ghép số + n-gram thành ma trận thưa
X = hstack([csr_matrix(numerical_features.values), categorical_ngrams])

# 6. Chuẩn hoá — KHÔNG phải Min-Max
X_scaled = StandardScaler(with_mean=False).fit_transform(X)

y = data['Level']

# 7. Chia 70 / 15 / 15
X_train, X_temp, y_train, y_temp = train_test_split(X_scaled, y, test_size=0.3,
                                                     random_state=42, stratify=y)
X_val, X_test, y_val, y_test     = train_test_split(X_temp, y_temp, test_size=0.5,
                                                     random_state=42, stratify=y_temp)

# 8. Model
rf_model = RandomForestClassifier(n_estimators=10, max_depth=10, random_state=42)
rf_model.fit(X_train, y_train)

# 9. Metric
precision, recall, f1, _ = precision_recall_fscore_support(y_test, y_test_pred, average='weighted')
kappa = cohen_kappa_score(y_test, y_test_pred)

joblib.dump(rf_model, 'RF_best_model_ngrams.pkl')
```

### 8.2 Đối chiếu với bài báo

| Hạng mục | Code thật | Bài báo | |
|---|---|---|---|
| Vector hoá text | `CountVectorizer(ngram_range=(2,3))` trên chuỗi gộp | *"n-grams… vectorized into frequency-based representations"* | ✅ **khớp** — xem §9.1 file 06 |
| Chuẩn hoá | **`StandardScaler(with_mean=False)`** | **Min–Max Normalization** | ❌ **mâu thuẫn** |
| Chia dữ liệu | **70/15/15, `random_state=42`, stratify** | 70/15/15 | ✅ **khớp** |
| Cross-validation | **KHÔNG CÓ** | **5-fold stratified CV** | ❌ **mâu thuẫn** |
| RF | **`n_estimators=10, max_depth=10, random_state=42`** | 100 cây / depth 8 | ❌ **mâu thuẫn** |
| Metric | `average='weighted'` | không ghi | ✅ **đóng G10** |
| Cột ID | `Package_Name` **bị drop** ✓ | — | ✅ |

### 8.3 🔧 Sửa lại nhận định ở file 02

Ở §8.1 file 02 tao báo RF có `random_state=None` và `max_depth=None` (đọc từ pickle). Đó là giá trị của **template cây con bên trong `RandomForestClassifier`**, không phải tham số của RF.

**Giá trị thật, đọc từ mã nguồn:** `n_estimators=10`, `max_depth=10`, `random_state=42`.
(Riêng `n_estimators=10` thì trùng với kết quả đọc pickle ✓)

### 8.4 ⚠️ Kênh rò rỉ còn sót

Code chỉ drop `Package_Name`, **không nhắc tới `Filename`**. Nếu `Filename` còn trong `...-v3.csv` và là kiểu object, nó sẽ lọt vào `Combined_Categorical` → bị n-gram hoá.

Mức nguy hiểm thấp hơn vụ `factorize` ở Preprocessing-0 (vì n-gram của filename gần như duy nhất mỗi dòng nên không tổng quát hoá được), nhưng vẫn là kênh cần bịt khi tái lập: **drop cả `Filename` lẫn `Package_Name`**.

### 8.5 File dữ liệu khác nhau giữa hai nhánh

| Notebook | File input |
|---|---|
| `Preprocessing-0/1/2` | `Step 14 CombinedTraces/CombinedBenignMaliciousDataset.csv` |
| `TML *` | `Step 14 CombinedTraces/CombinedDataset/**FinalCombinedBenignMaliciousDataset-v3.csv**` |

⇒ Xác nhận: **`Preprocessing-*` là nhánh thăm dò, `TML *` là nhánh chính thức.** Cả hai file input đều không được công bố.

### 8.6 Còn có cả Deep Learning

`Step 3 DL Implementation/` có **CNN** (`CNN_best_model.keras` 2.4 MB + TensorBoard logs 19/01/2025) và **Transformer** (`Transformer Model_best_model.pth` 301 KB). **Bài báo không nhắc gì tới hai mô hình này.**

---

## 9. 36/36 feature + xác nhận "56 chuỗi pattern"

### 9.1 README có bảng định nghĩa đầy đủ 36 feature

Trùng khớp hoàn toàn với Appendix A1 của bài báo. **`File_Access_Processes` được xác nhận là tên thật** ⇒ hoàn tất bản đồ feature ở §6 file 02.

### 9.2 🎯 Xác nhận giả thuyết "56 chuỗi pattern"

README có bảng **số pattern riêng biệt theo từng cột**:

| | P1 | P2 | P3 | P4 | P5 | P6 | P7 | P8 | P9 | P10 | **Tổng** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Benign** | 3 | 2 | 3 | 4 | 2 | 1 | 1 | 2 | 2 | 2 | **22** |
| **Malicious** | 4 | 4 | 1 | 6 | 2 | 3 | 2 | 1 | 3 | 9 | **35** |

22 + 35 = **57 ≈ 56** ✓

→ **Xác nhận §5.4 file 02:** con số 56 là **tổng số giá trị riêng biệt trên 10 cột Pattern**, **tự sinh từ dữ liệu**, không phải danh sách định nghĩa trước.

Thêm: `State_TRX` (tức `State_Transition`) có **102** pattern riêng biệt ở benign, **63** ở malicious — và được xếp vào **nhóm Pattern**, không phải numeric.

### 9.3 Cột "N-grams" trong bảng README

| Feature | N-grams (B) | N-grams (M) | Avg (B) | Avg (M) |
|---|---|---|---|---|
| Pattern_1 | 7,144 | 6,768 | 1.000 | 0.950 |
| Pattern_10 | 7,122 | 6,607 | 0.997 | 0.927 |

Đây là **số dòng CÓ giá trị** ở cột đó. Benign gần như đủ 7,144; malicious chỉ 6,607–6,768 trên 7,127 ⇒ **khoảng 360–520 gói độc không sinh đủ pattern** (trace quá ngắn hoặc rỗng).

> 💡 Đây là một tín hiệu đáng chú ý cho extractor: phải xử lý được trường hợp **trace rỗng / không đủ 5 pattern**, và điền giá trị thiếu nhất quán (`'Unknown'` theo Preprocessing-1).

### 9.4 Thống kê mô tả 24 feature số

README có bảng mean/SD/min/max riêng cho benign và malicious trên 24 feature. **Dùng làm mốc kiểm chứng extractor.** Vài giá trị đáng nhớ:

| Feature | Mean (B) | Mean (M) | Nhận xét |
|---|---|---|---|
| `Security_Operations` | **0.36** | **3.70** | Malicious cao gấp **10 lần** — tín hiệu mạnh nhất |
| `Root_DIR_Access` | 51.54 | **87.17** | Malicious cao hơn |
| `User_DIR_Access` | 1796.54 | **3212.86** | Malicious cao hơn |
| `Total_Dependency` | **6.02** | 0.91 | Benign cao gấp 6.6 lần |
| `Direct_Dependency` | **1.84** | 0.03 | Benign cao gấp 61 lần |
| `Remote_IPs_Access` | **91.30** | 38.19 | Benign cao hơn |
| `Home_DIR_Access` | **1659.03** | 811.40 | Benign cao hơn |

---

## 10. Mâu thuẫn mới phát sinh

| # | Hạng mục | Bài báo | QUT-DV25 |
|---|---|---|---|
| 1 | **Khoảng thu dữ liệu** | 11/2021 – 06/2024 | **01/06/2024 – 28/12/2024** (không giao nhau) |
| 2 | **Chuẩn hoá** | Min–Max | **`StandardScaler(with_mean=False)`** |
| 3 | **Cross-validation** | 5-fold stratified | **không có** |
| 4 | **Hyperparameter RF** | 100 cây, depth 8 | **10 cây, depth 10** |
| 5 | **Nguồn tập benign** | chỉ nói đối ứng similarity | **đối ứng + top-500 phổ biến** |
| 6 | **Số biến** | 36 | 38 (PDF) / 36 (README) |
| 7 | **Mô hình** | 4 (RF/DT/SVM/GB) | **6 TML + CNN + Transformer** |
| 8 | **Xử lý 2 lớp** | đồng nhất | **bất đối xứng** (setuptools, xoá venv) |

---

## 11. Vẫn thiếu gì

| Thiếu | Trạng thái |
|---|---|
| **Code chuyển log thô → CSV đặc trưng** | 🔴 **XÁC NHẬN LẦN 3** — grep toàn bộ 27 notebook + 3 `.py` cho `opensnoop`/`filetop`/`tcpstates`/`Trace_Outputs`/`OLDSTATE` → **0 kết quả**. Và quy trình "Run Procedure" nhảy thẳng từ `bash trace.sh` sang `Preprocessing-0.ipynb` (đọc CSV đã dựng sẵn) |
| `monitor.sh` | 🟡 không có trong repo, nhưng repo DySec có bản nhúng |
| `CombinedBenignMaliciousDataset.csv` | 🔴 không công bố |
| `FinalCombinedBenignMaliciousDataset-v3.csv` | 🔴 không công bố |
| `trace_statistics_with_advanced_patterns.csv` | 🔴 không công bố |
| Harness production (SSH 16 Pi, bộ đếm 120s) | 🔴 không công bố |
| 14 bước xử lý trước "Step 14" | 🔴 không công bố |

> 🎯 **Kết luận cuối:** khâu trích feature **không tồn tại ở bất kỳ đâu trong cả hai repo**. Đây chính xác là phần phải tự viết, và không có đường tắt.

---

## 12. Bảng gap cập nhật G1–G23

🔴 còn trống · 🟡 suy ra được · 🟢 đã giải

| # | Gap | Sau file 02 | **Sau QUT-DV25** |
|---|---|---|---|
| **G1** | Danh sách feature | 🟢 35/36 | 🟢 **36/36** — README có bảng đầy đủ |
| **G2** | n trong n-gram | 🟢 n=3 (Pattern) | 🟢 **hai loại n-gram**: 3-gram syscall (extractor) + `CountVectorizer(2,3)` (train) |
| **G3** | Cách tính Pattern | 🟢 | 🟢 không đổi |
| **G4** | 56 chuỗi pattern | 🟢 tự sinh | 🟢 **xác nhận bằng số: 22 + 35 = 57 ≈ 56** |
| **G5** | `State_Transition` | 🟡 | 🟢 tên `State_TRX`, thuộc **nhóm Pattern**, 102 (B) / 63 (M) |
| **G6** | Ngưỡng similarity | 🔴 | 🟢 **`SIMILARITY_THRESHOLD = 0.20`**, TF-IDF + cosine, top-1 |
| **G7** | Ngưỡng VirusTotal | 🔴 | 🟢 **`malicious_count > 0`** (≥1/62 vendor) |
| **G8** | sdist vs wheel | 🔴 mở lại | 🟢 **ĐÓNG — lọc `packagetype=='sdist'` tường minh** |
| **G9** | Công cụ syscall | 🟢 strace | 🟢 không đổi |
| **G10** | weighted/macro | 🟡 | 🟢 **`average='weighted'`** |
| **G11** | Quy ước nhãn | 🟢 | 🟢 `Labels`/`Level`: 0 = benign, 1 = malicious |
| **G12** | Seed | 🟡 | 🟢 **`random_state=42`** cho cả split lẫn model |
| **G13** | Phiên bản pip | 🟡 | 🔴 **vẫn trống** cho khâu thu trace (≥21.0 chỉ áp cho notebook) |
| **G14** | Build isolation | 🔴 | 🔴 vẫn trống — `trace.sh` ghi `--no-build-isolation`, tài liệu không ghi gì |
| **G15** | Cache pip | 🔴 | 🔴 vẫn trống |
| **G16** | Phiên bản Python | 🟡 | 🟡 vẫn là khoảng 3.8–3.12 |
| **G17** | Lọc trace | 🟢 | 🟢 không đổi |
| **G18** | Nguồn gói độc | 🟢 (có log) | 🟢 **`pypi_malregistry.zip`** |
| **G19** | Phân loại thư mục | 🟡 | 🟡 vẫn phải tự định nghĩa quy tắc tiền tố |
| **G20** | Cửa sổ quan sát | 🔴 | 🔴 **vẫn trống** — không tài liệu nào ghi 120s trong code |
| **G21** | Lỗi `PIPESTATUS` | 🔴 | 🔴 chưa kiểm chứng (cần log thô) |
| **G22** | Cài gói đã bị gỡ | 🔴 | 🟢 **có file local từ `pypi_malregistry`** |
| **G23** | 🆕 **Nhiễm chéo RQ3** | — | 🔴 **MỚI** — top-500 phổ biến có thể vừa ở train vừa ở RQ3 |

**Tiến độ: 16/23 gap đã đóng.**

---

## 13. Đặc tả cập nhật cho bản tái lập

### 13.1 Hai hướng train — chạy cả hai để so sánh

| | **Hướng A — theo bài báo** | **Hướng B — theo code repo** |
|---|---|---|
| Feature | 36 cột đã chọn | gộp text → `CountVectorizer(2,3)` + cột số |
| Chuẩn hoá | `MinMaxScaler()` | `StandardScaler(with_mean=False)` |
| Split | 70/15/15 + **5-fold CV** | 70/15/15, **không CV** |
| RF | `n_estimators=100, max_depth=8` | `n_estimators=10, max_depth=10` |
| Seed | tự chọn (đề xuất 42) | `random_state=42` |
| Kỳ vọng | ~0.90–0.96 | ~0.96 |

> Chạy cả hai và so sánh chính là **đóng góp học thuật** của đồ án: cho thấy con số công bố đến từ cấu hình nào.

### 13.2 Bắt buộc khi tái lập

1. **Drop cả `Filename` LẪN `Package_Name`** trước khi train (bịt kênh rò rỉ — §8.4)
2. **Shuffle dữ liệu** trước khi chia (`stratify=y` đã có, nhưng vẫn nên shuffle)
3. **Xử lý trace rỗng**: ~360–520 gói độc không đủ 5 pattern → điền `'Unknown'` nhất quán
4. **Đối chiếu danh sách** `Combined Dataset.xlsx` với tập RQ3 để kiểm tra **G23**
5. **Ép sdist cho cả hai lớp** — nay đã biết tác giả cũng làm vậy ở khâu chọn mẫu
6. **Giữ nhất quán giữa hai lớp**: không pre-install `setuptools` cho riêng một lớp, luôn xoá venv (khắc phục bất đối xứng ở §7.2)

### 13.3 Mốc kiểm chứng extractor

| # | Phép kiểm | Kỳ vọng |
|---|---|---|
| 1 | `df[pattern_cols].stack().nunique()` | ≈ **56** |
| 2 | Số pattern riêng biệt mỗi cột | khớp bảng §9.2 (B: 3,2,3,4,2,1,1,2,2,2 · M: 4,4,1,6,2,3,2,1,3,9) |
| 3 | `State_TRX` riêng biệt | ≈ 102 (B) / 63 (M) |
| 4 | Mean `Security_Operations` | ≈ 0.36 (B) / 3.70 (M) |
| 5 | Mean `Direct_Dependency` | ≈ 1.84 (B) / 0.03 (M) |
| 6 | Số dòng có Pattern_1 | ≈ 7,144 (B) / 6,768 (M) |
| 7 | Tổng số cột sinh ra | ≈ 189 (tập cha) → 36 (sau chọn) |

> Đây là bộ test tốt nhất hiện có cho extractor. Nếu 7 mốc này khớp thì extractor coi như đúng.

---

## 14. Việc cần làm tiếp

1. **Mở `QUT-DV25_Datasets/QUT-DV_Raw_Datasets`** — xem format 4 loại log, lộ tên cột thật
2. **Phép kiểm chứng wheel/sdist cuối cùng** — grep `*_install_log.txt` của gói lành tìm `Downloading .*\.whl` vs `Building wheel for` / `Running setup.py`
3. **Kiểm chứng G21** (`PIPESTATUS`) — xem có gói nào chạy quá 1 lần thử
4. **Kiểm chứng G23** — đối chiếu `Combined Dataset.xlsx` với danh sách RQ3
5. **Kiểm chứng G20** — đo khoảng thời gian thật trong log (dấu thời gian strace `-t` và output filetop mỗi 5s)
6. Bắt đầu viết **extractor**, dùng 7 mốc ở §13.3 làm test

> 📌 **Nguyên tắc ba file:** 01 = "bài báo nói gì" · 02 = "repo DySec làm gì" · 03 = "repo dataset làm gì". Chênh lệch giữa ba cái — đặc biệt §10 ở đây và §9 file 02 — là **đóng góp học thuật của đồ án**: tài liệu công bố của DySec/QUT-DV25 mô tả ít nhất **bốn quy trình khác nhau**, và không bộ nào đủ để tái lập.
