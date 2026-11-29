# Thiết kế Train & Inference — DySec Tái lập

> **Tài liệu này là gì:** đặc tả giai đoạn 3–5 của pipeline — huấn luyện mô hình trên CSV của tác giả, chấm điểm 270 gói mới, và bộ thí nghiệm đánh giá.
> **Đọc kèm:** [04](../1-doi-tuong/04-BANG-36-FEATURE.md) (36 cột) · [05](05-THIET-KE-THU-TRACE.md) (thu trace) · [06](06-THIET-KE-EXTRACTOR.md) (extractor)
> **Ngày lập:** 2026-11-20

---

## MỤC LỤC

- [1. Toàn cảnh pipeline](#1-toàn-cảnh-pipeline)
- [2. Cấu hình đã chốt](#2-cấu-hình-đã-chốt)
- [3. Schema CSV của extractor](#3-schema-csv-của-extractor)
- [4. Dựng ma trận huấn luyện](#4-dựng-ma-trận-huấn-luyện)
- [5. `fit_pipeline()`](#5-fit_pipeline)
- [6. Artifact lưu lại](#6-artifact-lưu-lại)
- [7. `score_packages()` — chấm 270 gói](#7-score_packages--chấm-270-gói)
- [8. ⚠️ Rò rỉ dữ liệu trong code gốc](#8-️-rò-rỉ-dữ-liệu-trong-code-gốc)
- [9. Bộ thí nghiệm E0–E4](#9-bộ-thí-nghiệm-e0e4)
- [10. Metric & định dạng báo cáo](#10-metric--định-dạng-báo-cáo)
- [11. Thứ tự hiện thực hoá](#11-thứ-tự-hiện-thực-hoá)

---

## 1. Toàn cảnh pipeline

```
┌─ HUẤN LUYỆN (một lần) ──────────────────────────────────────────────┐
│  6 CSV của tác giả ──join──→ 14,271 × 78 ──chọn──→ 14,271 × 36      │
│         │                                              │             │
│         │                              ┌───────────────┴──────────┐  │
│         │                         22 cột SỐ            14 cột TEXT│  │
│         │                              │                     │     │  │
│         │                              └──→ hstack ←── CountVec ──┘  │
│         │                                     │                      │
│         │                          StandardScaler(with_mean=False)   │
│         │                                     │                      │
│         │                          4 model: RF · DT · SVM · GB       │
│         └──────────────────────────────────→ pipeline.pkl            │
└─────────────────────────────────────────────────────────────────────┘
                                                   │
┌─ CHẤM ĐIỂM (270 gói mới) ─────────────────────────┼──────────────────┐
│  5 file log/gói ──extractor──→ 270 × 36 ──transform──→ predict       │
│                                              (KHÔNG fit lại)         │
│                                                   │                  │
│                                         lành / độc + xác suất        │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. Cấu hình đã chốt

### 2.1 Ba mâu thuẫn bài báo ↔ repo

| Hạng mục | Bài báo | Repo | **Quyết định** | Lý do |
|---|---|---|---|---|
| Chuẩn hoá | Min–Max | `StandardScaler(with_mean=False)` | **StandardScaler(with_mean=False)** | ⚠️ **ràng buộc kỹ thuật** — xem §2.2 |
| Cross-validation | 5-fold stratified | không có | **5-fold stratified** | theo bài |
| RF | 100 cây / depth 8 | 10 cây / depth 10 | **100 cây / depth 8** | theo bài |

### 2.2 Vì sao không dùng được Min–Max

Sau `CountVectorizer`, `X` là **ma trận thưa** 14,271 × ~168,756:

```python
MinMaxScaler().fit_transform(X_sparse)
# TypeError: MinMaxScaler does not support sparse input.
#            Consider using MaxAbsScaler instead.
```

Ép về dense cần **~19 GB RAM** — không khả thi.

> **Câu chữ cho báo cáo:** *"Bài báo mô tả Min–Max Normalization. Tuy nhiên sau bước vector hoá n-gram, ma trận đặc trưng ở dạng thưa với ~168 nghìn chiều, mà `MinMaxScaler` của scikit-learn không hỗ trợ đầu vào thưa. Chúng tôi dùng `StandardScaler(with_mean=False)` — lựa chọn tương thích dữ liệu thưa và trùng với mã nguồn công bố của nhóm tác giả."*

### 2.3 Siêu tham số 4 model — theo bài báo

```python
MODELS = {
    'RF' : RandomForestClassifier(n_estimators=100, max_depth=8,  random_state=42),
    'DT' : DecisionTreeClassifier(max_depth=8, min_samples_split=10, random_state=42),
    'SVM': SVC(kernel='linear', probability=True, random_state=42),
    'GB' : GradientBoostingClassifier(n_estimators=100, max_depth=5,
                                      learning_rate=0.1, random_state=42),
}
```

> ⏱ **Cảnh báo thời gian:** SVM kernel linear trên 10,000 mẫu × 168k chiều mất **~4.5 giờ** (repo ghi `Training Time = 16,181s`). Chạy SVM cuối cùng, hoặc dùng `LinearSVC` + `CalibratedClassifierCV` nếu cần nhanh (ghi rõ là deviation).

---

## 3. Schema CSV của extractor

Extractor sinh **một file CSV, 78 cột đặc trưng + 2 cột phụ**, thứ tự cố định.

### 3.1 Cột phụ

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `Package_Name` | text | khoá; **PHẢI drop trước khi train** |
| `Level` | int | 1 = độc · 0 = lành |

### 3.2 Nhóm đặc trưng (78 cột)

| Nhóm | SL | Cột |
|---|---|---|
| Filetop | 9 | `Total_Reads` `Total_Writes` `Total_Read_Data_Transfer` `Total_Write_Data_Transfer` `Read_Processes` `Write_Processes` `Read_Data_Transfer_Processes` `Write_Data_Transfer_Processes` `File_Access_Processes` |
| Install | 6 | `Total_Dependency_Count` `Total_Dependencies` `Direct_Dependency_Count` `Direct_Dependencies` `Indirect_Dependency_Count` `Indirect_Dependencies` |
| Opensnoop | 12 | `Total_Paths` `Total_Error` `Total_ File_Descriptor` `Python_Related_Keywords` `Install_Package_Keywords` `Root_DIR_Installation` `Temporary_DIR_Installation` `Home_DIR_Installation` `User_Access` `Sys_Access` `Etc_DIR_Installation` `Other_DIR_Installation` |
| TCP | 8 | `Total_Entries` `Unique_C-COMM` `Python_Related_Process` `State_Transition` `Local_IP_Address_Access` `Remote_IP_Address_Access` `Local_Port_Access` `Remote_Port_Access` |
| SysCall | 33 | `Total_System_Calls` `Unique_System_Calls` `Unique_System_Calls_List` + 10 nhóm × (`X_Operations`, `Unique_X_Operations`, `Unique_X_Operations_List`) |
| Pattern | 10 | `Pattern_1` … `Pattern_10` |

> ⚠️ **`Total_ File_Descriptor` có dấu cách sau gạch dưới** — lỗi gõ của tác giả. **Giữ nguyên** để join được với CSV gốc. Không `strip()` tên cột.

### 3.3 Quy ước giá trị

| Loại | Rỗng/thiếu | Định dạng |
|---|---|---|
| Cột số | `0` | int hoặc float |
| Cột text dạng danh sách | `''` | nối bằng `", "` (Filetop, SysCall `_List`) |
| Cột text dạng phụ thuộc | `''` | nối bằng `"; "`, có `;` cuối |
| `Pattern_1..10` | `'Unknown'` | `a -> b -> c` hoặc `a -> b -> c -> <lỗi> -> <fd>` |
| `State_Transition` | `'{}'` | chuỗi biểu diễn dict Python |

---

## 4. Dựng ma trận huấn luyện

### 4.1 Join 6 CSV của tác giả

```python
FILES = ['Filetop','Install','Opensnoop','Pattern','SysCall','TCP']

df = None
for g in FILES:
    d = pd.read_csv(f'QUT-DV25_{g}_Traces/QUT-DV25_{g}_Traces.csv', dtype=str)
    d = d.drop(columns=['Level']) if df is not None else d   # giữ Level từ file đầu
    df = d if df is None else df.merge(d, on='Package_Name', how='inner')

assert len(df) == 14271
assert df['Level'].value_counts().to_dict() == {'1': 7127, '0': 7144}
```

> **`dtype=str` lúc đọc** rồi ép kiểu sau. Nếu để pandas tự suy, cột `Pattern_*` có giá trị `'Unknown'` sẽ làm cả cột thành object còn cột số có ô rỗng thành float với `NaN` — khó kiểm soát.
>
> `how='inner'` + `assert` để phát hiện ngay nếu có gói thiếu ở file nào.

### 4.2 Chọn 36 cột — thứ tự CỐ ĐỊNH

```python
NUM_COLS = [                                             # 22 cột số
    'Total_Read_Data_Transfer','Total_Write_Data_Transfer',           # Filetop  2
    'Total_Dependency_Count','Direct_Dependency_Count',
    'Indirect_Dependency_Count',                                      # Install  3
    'Root_DIR_Installation','Temporary_DIR_Installation',
    'Home_DIR_Installation','User_Access','Sys_Access',
    'Etc_DIR_Installation','Other_DIR_Installation',                  # Opensnoop 7
    'Local_IP_Address_Access','Remote_IP_Address_Access',
    'Local_Port_Access','Remote_Port_Access',                         # TCP      4
    'IO_Operations','File_Operations','Network_Operations',
    'Time_Operations','Security_Operations',
    'Process_Management_Operations',                                  # SysCall  6
]

TEXT_COLS = [                                            # 14 cột text
    'Pattern_1','Pattern_2','Pattern_3','Pattern_4','Pattern_5',
    'Pattern_6','Pattern_7','Pattern_8','Pattern_9','Pattern_10',     # Pattern 10
    'State_Transition',                                               # TCP      1
    'Read_Processes','Write_Processes','File_Access_Processes',       # Filetop  3
]
assert len(NUM_COLS) + len(TEXT_COLS) == 36
```

> 🔴 **Thứ tự `TEXT_COLS` là HỢP ĐỒNG, không được đổi.** Vì các cột được nối bằng dấu cách rồi mới vector hoá, n-gram **vắt qua ranh giới cột** (từ cuối `Pattern_1` ghép với từ đầu `Pattern_2`). Đổi thứ tự ⇒ từ điển khác ⇒ model gãy.
> Lưu `TEXT_COLS` vào artifact (§6) và **khẳng định lại** lúc chấm điểm.

### 4.3 Biến đổi

```python
def build_matrix(df, vectorizer=None, scaler=None, fit=False):
    text = df[TEXT_COLS].fillna('').astype(str).agg(' '.join, axis=1)
    num  = df[NUM_COLS].apply(pd.to_numeric, errors='coerce').fillna(0).astype(float)

    if fit:
        vectorizer = CountVectorizer(ngram_range=(2, 3))
        Xt = vectorizer.fit_transform(text)
    else:
        Xt = vectorizer.transform(text)            # KHÔNG fit lại

    X = hstack([csr_matrix(num.values), Xt]).tocsr()   # SỐ trước, n-gram sau

    if fit:
        scaler = StandardScaler(with_mean=False)
        X = scaler.fit_transform(X)
    else:
        X = scaler.transform(X)

    return X, vectorizer, scaler
```

**Hai điều bắt buộc:**
1. **Thứ tự hstack**: cột số **trước**, n-gram **sau** — giống `hstack([csr_matrix(numerical), categorical_ngrams])` của repo
2. `fit=False` lúc chấm điểm — gọi `fit_transform` sẽ dựng từ điển mới, số chiều khác, model gãy ngay

---

## 5. `fit_pipeline()`

```
[1] Chia 70 / 15 / 15, stratify, random_state=42
      X_train, X_temp = train_test_split(df, test_size=0.3,  random_state=42, stratify=y)
      X_val,   X_test = train_test_split(X_temp, test_size=0.5, random_state=42, stratify=y_temp)

[2] Fit vectorizer + scaler TRÊN PHẦN TRAIN  (xem §8 về rò rỉ)
      X_tr, vec, sca = build_matrix(df_train, fit=True)
      X_va, _, _     = build_matrix(df_val,   vec, sca, fit=False)
      X_te, _, _     = build_matrix(df_test,  vec, sca, fit=False)

[3] 5-fold stratified CV trên phần TRAIN  (theo bài báo)
      cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
      cv_scores = cross_val_score(model, X_tr, y_tr, cv=cv, scoring='accuracy')
      → báo cáo mean ± std   (kiểm tra độ ổn định)

[4] Fit model cuối trên TOÀN BỘ phần train
[5] Đo trên train / val / test
[6] Lưu artifact (§6)
```

**Checksum bắt buộc:** 15% × 14,271 ≈ **2,141** mẫu test. Confusion matrix của RF trong bài cộng lại đúng 2,141 — nếu tập test của mày ra số khác thì split sai.

---

## 6. Artifact lưu lại

```python
joblib.dump({
    'vectorizer'  : vec,            # CountVectorizer đã fit
    'scaler'      : sca,            # StandardScaler đã fit
    'model'       : clf,            # RF / DT / SVM / GB
    'num_cols'    : NUM_COLS,       # 22, đúng thứ tự
    'text_cols'   : TEXT_COLS,      # 14, đúng thứ tự  ← hợp đồng
    'n_features'  : X_tr.shape[1],  # để khẳng định lại lúc chấm
    'config'      : {
        'scaler'     : 'StandardScaler(with_mean=False)',
        'ngram_range': (2, 3),
        'split'      : '70/15/15, random_state=42, stratify',
        'cv'         : '5-fold stratified',
        'model_params': clf.get_params(),
        'fit_scope'  : 'train_only',      # hoặc 'all_data' — xem §8
    },
}, 'pipeline_RF.pkl')
```

> Thiếu `vectorizer` hoặc `scaler` trong artifact ⇒ **không chấm được gói mới**. Đây là lỗi hay gặp nhất khi triển khai.

---

## 7. `score_packages()` — chấm 270 gói

```
[1] Với mỗi gói trong out/:
        extract_one(pkg_dir) → dict 78 feature
    → gom thành DataFrame 270 × 78

[2] Kiểm tra trước khi chấm:
        ✓ đủ 36 cột cần thiết
        ✓ không có NaN ở cột số
        ✓ cột text không phải None  (rỗng thì '' hoặc 'Unknown')

[3] art = joblib.load('pipeline_RF.pkl')
    X, _, _ = build_matrix(df_new, art['vectorizer'], art['scaler'], fit=False)
    assert X.shape[1] == art['n_features']        # ← chốt chặn quan trọng nhất

[4] proba = art['model'].predict_proba(X)[:, 1]
    pred  = (proba >= 0.5).astype(int)

[5] Xuất results.csv:
        Package_Name, Level_true, Level_pred, proba_malicious,
        install_status, attempt, vm, os_release, python, pip
```

### 7.1 Xử lý gói thiếu log

| Tình huống | Xử lý |
|---|---|
| Thiếu 1 trong 5 file log | feature của nhóm đó = `0` / `''`; **vẫn chấm**, đánh dấu `partial=True` |
| Thiếu file strace (không có syscall) | **loại khỏi đánh giá** — mất 16/36 feature, kết quả vô nghĩa |
| `install_status = timeout` | **vẫn chấm**, nhưng báo cáo riêng nhóm này |

### 7.2 🎯 Chốt chặn phải có

```python
assert X.shape[1] == art['n_features'], \
    f"So chieu lech: {X.shape[1]} vs {art['n_features']} — vectorizer bi fit lai?"
assert art['text_cols'] == TEXT_COLS, "Thu tu cot text khac luc train!"
```

Hai dòng này chặn được **hai lỗi nghiêm trọng nhất** của giai đoạn inference.

---

## 8. ⚠️ Rò rỉ dữ liệu trong code gốc

Code train của tác giả (`TML CombinedTraces.ipynb`):

```python
vectorizer = CountVectorizer(ngram_range=(2, 3))
categorical_ngrams = vectorizer.fit_transform(data['Combined_Categorical'])   # TOÀN BỘ
X = hstack([...])
X_scaled = StandardScaler(with_mean=False).fit_transform(X)                   # TOÀN BỘ
X_train, X_temp, y_train, y_temp = train_test_split(X_scaled, y, ...)         # chia SAU
```

**Vectorizer và scaler được fit trên toàn bộ 14,271 dòng TRƯỚC khi chia tập.**

Hệ quả: từ điển n-gram và thống kê chuẩn hoá đã "nhìn thấy" tập test ⇒ **con số test accuracy bị thổi phồng**.

### Ảnh hưởng tới đâu

| Phần | Có bị ảnh hưởng? |
|---|---|
| Con số test accuracy của bài (95.99%) | ✅ **có** — cao hơn thực tế |
| **RQ3 trên 270 gói mới** | ❌ **không** — 270 gói nằm ngoài 14,271 nên không rò rỉ |

### Quyết định

Chạy **cả hai** cho E0 — chi phí gần như bằng không, cho ra một con số đáng viết:

| Biến thể | `fit_scope` | Dùng để |
|---|---|---|
| **E0-leak** | `all_data` — fit trên toàn bộ rồi mới chia | tái lập đúng con số của bài |
| **E0-clean** | `train_only` — fit trên 70% train | con số trung thực |

> 🎯 **Chênh lệch E0-leak − E0-clean = mức thổi phồng do rò rỉ.** Một dòng kết quả, rất dễ bảo vệ trước hội đồng.
>
> Cho **mô hình dùng ở RQ3**, chọn `train_only`.

---

## 9. Bộ thí nghiệm E0–E4

| # | Cấu hình | Feature | Mục đích |
|---|---|---|---|
| **E0-leak** | 36 feature, fit toàn bộ | 36 | Tái lập đúng 95.99% của bài |
| **E0-clean** | 36 feature, fit train-only | 36 | Con số cơ sở trung thực |
| **E1** | E0-clean **bỏ TCP (5) + Install (3)** | 28 | Đo đóng góp của artifact "cài local vs tải PyPI" |
| **E2** | E1 **bỏ thêm 3 cột Filetop text** | 25 | Loại nhiễu từ thiết bị đo (`*-bpfcc`, `pgrep`, GUI) |
| **E3** | **Chỉ** `Package_Name.endswith('.tar.gz')` | **1** | 🎯 **Chứng minh confound** — kết quả đã chạy: test 1,0000 (RF/DT; `src/results/results.csv`) |
| **E4** | E0-clean, siêu tham số **theo repo** (RF 10/10) | 36 | So cấu hình bài báo vs cấu hình đã commit |
| **RQ3** | Mô hình E0-clean chấm 270 gói mới | 36 | Thực nghiệm động |

Mỗi thí nghiệm chạy đủ **4 model** (RF · DT · SVM · GB).

### Bảng kết quả cần điền

| Thí nghiệm | Model | Train Acc | Val Acc | Test Acc | Precision | Recall | F1 | ROC AUC | CV mean ± std | TP | TN | FP | FN |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

**Mốc đối chiếu của bài (RF/CombinedTraces):** Test Acc `0.9599` · F1 `0.9602` · ROC AUC `0.9937` · TP 1038 · TN 1017 · FP 34 · FN 52

---

## 10. Metric & định dạng báo cáo

```python
precision, recall, f1, _ = precision_recall_fscore_support(
    y_true, y_pred, average='weighted')          # ← 'weighted', đã xác minh từ repo
auc   = roc_auc_score(y_true, proba)
kappa = cohen_kappa_score(y_true, y_pred)
cm    = confusion_matrix(y_true, y_pred)          # [[TN, FP], [FN, TP]]
```

> ⚠️ **Quy ước nhãn:** `Level = 1` là **độc**. Trong `confusion_matrix` của sklearn, lớp dương là `1` ⇒ `cm[1][1] = TP` (độc đoán đúng là độc). Bài báo cũng đặt "Malicious" ở vị trí TP — **khớp**.
>
> Với bài toán 2 lớp, `recall` theo weighted average **bằng đúng** accuracy. Nếu hai số này lệch nhau thì code sai (đây chính là lỗi ở dòng GB trong Table IV của bài).

### Kiểm tra tính nhất quán sau khi chạy

| # | Phép kiểm | Kỳ vọng |
|---|---|---|
| 1 | `recall_weighted == accuracy` | bằng nhau |
| 2 | `min(P,R) ≤ F1 ≤ max(P,R)` | luôn đúng |
| 3 | `TP+TN+FP+FN` | = 2,141 (tập test 15%) |
| 4 | `TP+FN` | = số mẫu độc trong tập test |

> Phép kiểm 2 và 3 là hai chỗ bảng kết quả trong bài **tự mâu thuẫn**. Nếu code của mày qua được cả 4, kết quả đáng tin hơn bản gốc.

---

## 11. Thứ tự hiện thực hoá

| # | Việc | Phụ thuộc | Kiểm chứng ngay được? |
|---|---|---|---|
| 1 | Join 6 CSV + chọn 36 cột | — | ✅ `assert` 14,271 dòng, 7,127/7,144 |
| 2 | `build_matrix()` | 1 | ✅ số chiều PatternTraces phải ra **1,473** |
| 3 | `fit_pipeline()` + E0-leak | 2 | ✅ đối chiếu Test Acc với **0.9599** |
| 4 | E0-clean, E1, E2, E4 | 3 | — |
| 5 | **E3** | 1 | ✅ kết quả đã chạy: test 1,0000 (RF/DT; `src/results/results.csv`) |
| 6 | `score_packages()` | 3 | ✅ chạy thử trên vài dòng của chính tập test |
| 7 | Extractor (file 06) | — | ✅ đối chiếu bộ mẫu 200 gói |
| 8 | Thu trace 270 gói (file 05) | 7 | — |
| 9 | RQ3 | 6 + 8 | — |

> 🎯 **Bước 1–5 không cần thu trace, không cần extractor.** Chạy được ngay hôm nay trên CSV có sẵn, và cho ra **toàn bộ phần "tái lập + phê phán"** của đồ án.
> Bước 7–9 là phần thực nghiệm động, làm song song hoặc sau.

---

> 📌 **Trạng thái:** cùng với file 05 và 06, pipeline đã được đặc tả đầy đủ từ đầu đến cuối. Phần duy nhất còn ở mức dàn ý là **chọn và tải 270 gói mới** (file 05 §6) — cần bổ sung nguồn cụ thể và tiêu chí lọc theo ngày trước khi code bước 8.
