# Thiết kế `analysis/compare_runs.py` — so sánh Run A ↔ Run B

> **Trạng thái: bản thiết kế, `compare_runs.py` KHÔNG được viết.** Phép so A↔B được làm bằng `src/analysis/analyze_run.py`, `ablate_dependency.py` và `evidence_numbers.py` (sinh `src/results/os_effect.csv`, `os_zero_out.csv`); kết quả ở [18](18-KET-QUA-SO-SANH-A-B.md). Giữ file này để biết ý định ban đầu. File 09 (danh sách việc nội bộ lúc đó) đã gỡ khỏi repo; các chỗ ghi "09 §…" chỉ để đối chiếu lịch sử.
> Trả lời phần "**OS**" của [YC_R49](../yeu-cau/YC_R49.txt) và là kết luận chính của 05 §15.
> Cách chạy hai lượt: [src/trace/README.md §4](../../src/trace/README.md).
> Ngày lập: 2026-11-21.

---

## 1. Câu hỏi script này trả lời

| Câu hỏi | Bước trả lời |
|---|---|
| Đổi OS có làm model đổi **kết luận** không? | §5 — đồng thuận dự đoán |
| Đổi OS có làm model **lung lay** không, dù chưa đổi kết luận? | §6 — dịch chuyển xác suất |
| Chênh lệch metric có **đáng kể** không? | §7 — Δ metric + CI ghép cặp |
| **Feature nào** đổi, và đổi có vượt nhiễu không? | §8 — Δ feature so với nhiễu nền |
| Nhóm feature đường dẫn có **thực sự điều khiển** quyết định không? | §9 — thử phẫu thuật |

---

## 2. ⚠️ Điều kiện tiên quyết: lượt lặp R5

**Không có R5 thì §8 và §9 chỉ là mô tả, không phải bằng chứng.**

Một số feature đổi giữa **hai lần chạy bất kỳ**, không cần đổi OS — đã biết chắc
`Remote_IP_Address_Access` và `Remote_Port_Access` không tái lập được do CDN xoay vòng (06 §12).
Nếu chỉ có A và B, câu phản biện *"sao biết là do OS chứ không phải do chạy lại?"* không trả lời được.

**R5** = chạy lại **15-20 gói** (cả hai lớp) trên **đúng VM của Run A**, **queue y hệt**:

```bash
export VM_SSH=dysec@<ip-VM-M> CLASS=malicious PY_VM=/usr/bin/python3.12 \
       VM_NAME=VM-M HOST_OUT=../runs/runA2_malicious
bash trace/run_remote.sh work_queue_malicious_20goi.csv
```

Chi phí ~40 phút. Script so **ba** cặp:

| Cặp | Đo cái gì |
|---|---|
| A ↔ A2 | **nhiễu nền** (cùng OS, cùng tất cả) |
| A ↔ B | nhiễu nền **+** hiệu ứng OS |
| chênh hai cái trên | phần quy được cho OS |

Feature chỉ được gọi *"đổi do OS"* khi `|Δ(A,B)|` **vượt hẳn** `|Δ(A,A2)|`.

> R5 là **tuỳ chọn về mặt chạy được**: thiếu nó script vẫn chạy, nhưng §8/§9 phải in cảnh báo
> "KHONG CO MAU CHUNG — khong quy duoc cho OS" và báo cáo phải nói đúng như vậy.

---

## 3. Giao diện dòng lệnh

```bash
$PY_SCORE -m analysis.compare_runs \
    --run-a   results/runA_dataset.csv  --scores-a results/runA_E0.csv \
    --run-b   results/runB_dataset.csv  --scores-b results/runB_E0.csv \
    --manifest-a ../runs/runA_malicious/manifest.csv ../runs/runA_benign/manifest.csv \
    --manifest-b ../runs/runB_malicious/manifest.csv ../runs/runB_benign/manifest.csv \
    --repeat  results/runA2_dataset.csv  --scores-repeat results/runA2_E0.csv   # tuỳ chọn (R5)
    --artifact artifacts/pipeline_E0-clean_GB.pkl \
    --labels  selection/selection.csv \
    --out-dir results/ab_E0
```

- `--artifact` lặp lại được để chạy cả `E0-clean_GB`, `E1_GB`, `E2_GB` (xem §10); mỗi artifact 1 `--out-dir`.
- `--labels`: nguồn nhãn thật. Nếu `dataset.csv` đã có cột nhãn thì bỏ qua.
- Dùng lại `load_artifact()` / `score()` của `train/score.py`, **không viết lại logic chấm**.
- Chặn `sklearn.__version__ != "1.3.2"` giống `train/score_one.py`.

---

## 4. Ghép cặp và lọc

Join theo `Package_Name`. In ngay đầu output:

```
GHEP CAP: n_paired=... chi_co_A=... chi_co_B=...
  tap loi (cung install_status)   = ...
  tap lech trang thai             = ...   <- bao rieng, KHONG dung ket luan OS
  loai bo (bad_input / thieu log) = ...
```

Quy tắc:

| Trường hợp | Xử lý |
|---|---|
| Có ở cả A và B, `install_status` **giống nhau** | ✅ **tập lõi** — dùng cho mọi kết luận về OS |
| Có ở cả hai nhưng `install_status` **khác nhau** | ⚠️ tách ra, báo riêng. Gói build được trên 3.12 mà fail trên 3.8 có trace khác vì lý do **không phải** OS-đang-đo. Số lượng tập này **tự nó là một kết quả đáng báo** |
| `status=bad_input` (sha256 lệch) ở lượt nào | ❌ loại hẳn |
| Chỉ có ở một lượt | ❌ loại khỏi so sánh, nhưng **đếm và báo** |

---

## 5. Đồng thuận dự đoán (phần chính)

Trên **tập lõi**:

1. **Bảng 2×2** `pred_A × pred_B`.
2. `flip_rate = số cặp bất đồng / n_loi`, tách theo **nhãn thật** (độc / lành).
3. **Chiều flip** — quan trọng hơn tỉ lệ. Đếm riêng:
   - `A=lành → B=độc`
   - `A=độc → B=lành`

   Giả thuyết confound dự đoán: gói độc chạy ở Run A (3.12) mang chữ ký môi trường của **lớp lành**
   trong tập train ⇒ kỳ vọng **nhiều ca `A=lành → B=độc` trong nhóm gói độc**.
   Thấy đúng chiều này mới là bằng chứng; chỉ "có flip" thì chưa nói lên gì.
4. **Kiểm định McNemar exact** (binomial hai phía trên các cặp bất đồng) → p-value.
   Đây là phép kiểm đúng cho dữ liệu **nhị phân ghép cặp**. Không dùng chi-square thường.
   Báo cả `n_discordant`; nếu `n_discordant < 10` thì ghi rõ p-value không đáng tin.

---

## 6. Dịch chuyển xác suất

`Δp = p_B(độc) − p_A(độc)` cho từng gói trong tập lõi.

- Trung vị + IQR, tách theo nhãn thật.
- **Wilcoxon signed-rank** (ghép cặp, không giả định phân phối chuẩn).
- Vẽ/ghi phân phối `Δp` (histogram dạng text hoặc xuất cột để vẽ sau).

**Vì sao cần dù đã có §5:** model có thể **không đổi nhãn** mà vẫn dịch chuyển hệ thống theo một
chiều — đó vẫn là rò rỉ môi trường, và `flip_rate = 0` sẽ che mất hoàn toàn.

---

## 7. Δ metric có CI ghép cặp

Tính `recall` (lớp độc), `FPR` (lớp lành), `F1`, `accuracy` cho A và B, rồi **CI 95% của hiệu số**
bằng **paired bootstrap**: resample **theo gói** (giữ nguyên cặp A-B của cùng gói), 2000 lần,
mỗi lần tính lại cả hai metric rồi lấy hiệu.

> ❌ **Không** tính hai CI độc lập rồi xem chúng có chồng nhau không. Đó là lỗi thống kê phổ biến và
> cho kết luận sai chiều với dữ liệu ghép cặp.

---

## 8. Feature nào thật sự đổi

Trên tập lõi, với từng feature:

| Loại feature | Cách đo Δ |
|---|---|
| Số (`Total_System_Calls`, `Total_Paths`, …) | Δ tương đối theo gói: `|b − a| / max(|a|, |b|, 1)` → lấy **trung vị** |
| Text (`Pattern_*`, `State_Transition`, `*_Processes`) | tỉ lệ gói có giá trị **khác nhau** |

Xuất bảng xếp hạng giảm dần, **luôn kèm cột nhiễu nền** từ A↔A2:

```
feature                      d_AB      d_AA2    vuot_nhieu
User_Access                  0.41      0.02     CO
Sys_Access                   0.38      0.03     CO
Remote_IP_Address_Access     0.95      0.93     KHONG   <- nhieu nen, khong phai OS
```

Kỳ vọng nhóm đường dẫn (`User_Access`, `Sys_Access`, `Python_Related_Keywords`,
`Other_DIR_Installation`) đứng đầu, vì stdlib đổi `python3.12` → `python3.8`.

Không có R5 ⇒ cột `d_AA2` để trống và in cảnh báo.

---

## 9. Phép thử phẫu thuật (bằng chứng mạnh nhất, rẻ nhất)

Lấy các hàng của **Run B**, **chỉ thay nhóm feature đường dẫn** bằng giá trị của Run A cho cùng gói
(giữ nguyên mọi feature khác), rồi **chấm lại**.

| Kết quả | Kết luận |
|---|---|
| Dự đoán quay về giống Run A | 🎯 Chứng minh **trực tiếp** nhóm feature đường dẫn điều khiển quyết định — không chỉ là tương quan |
| Dự đoán không đổi | Nhóm đường dẫn **không** phải nguyên nhân; phải tìm nhóm khác |

Chỉ cần transform + predict, **không cần chạy VM**. Nhóm feature cần thay định nghĩa trong một hằng số
ở đầu file (`PATH_FEATURES = [...]`) để báo cáo ghi rõ đã thay những cột nào.

> Đây là phần **ngoài bài báo gốc** — mạnh về học thuật nhưng phải giải thích thêm khi bảo vệ.

---

## 10. Chạy cho cả ba biến thể

Làm toàn bộ §4-§9 trên `E0-clean_GB`, `E1_GB`, `E2_GB`.

Nếu flip tập trung ở **E0** còn **E1/E2 ổn định** ⇒ confound nằm ở **nhóm TCP** — nối thẳng với câu hỏi
09 §2.1 (*"E0 có bị nhiễu TCP đánh lừa không"*).

> Nếu VM 20.04 thiếu `tcpstates-bpfcc` (README §4.1) thì **E0 không so được**, chỉ còn E1/E2.
> Script phải tự phát hiện (nhóm TCP toàn 0 ở Run B) và in cảnh báo thay vì âm thầm so.

---

## 11. File xuất ra

| File | Mỗi dòng là | Cột chính |
|---|---|---|
| `ab_pairs.csv` | 1 gói | `package, label, status_A, status_B, tap, pred_A, pred_B, p_A, p_B, delta_p, flip, flip_direction` |
| `ab_summary.txt` | — | bảng 2×2, flip rate theo chiều, McNemar p + n_discordant, Wilcoxon p, Δ metric + CI, cảnh báo |
| `ab_feature_delta.csv` | 1 feature | `feature, loai, d_AB, d_AA2, vuot_nhieu` |
| `ab_metrics.csv` | 1 metric | `metric, gia_tri_A, gia_tri_B, hieu, ci_low, ci_high` |
| `ab_surgical.csv` | 1 gói | kết quả §9: `package, pred_B, pred_B_thay_path, pred_A, quay_ve_A` |

---

## 12. Bảng diễn giải (nối 05 §15 và 10 §2.5)

| Quan sát | Kết luận được phép rút ra |
|---|---|
| flip ít, Δp nhỏ, Δ feature ≈ nhiễu nền | 🎯 Model học **hành vi** — bài báo được củng cố. Kết luận mạnh nhất có thể có |
| flip nhiều **và đúng chiều** (gói độc: A=lành → B=độc) | 🎯 Model học **môi trường thu thập**. Confound từ "nghi ngờ" thành "đo được" |
| flip ít nhưng Δp lệch hệ thống một chiều | Rò rỉ môi trường có thật nhưng chưa đủ lật nhãn — vẫn là phát hiện đáng báo |
| Δ lớn nhưng ≈ nhiễu nền, hoặc tập lệch trạng thái quá đông | **Không kết luận được** về OS; báo cáo phải nói đúng như vậy |

---

## 13. Bẫy khi code

1. **Không join nhầm tên.** Gói độc dùng tên file `<ten>-<ver>.tar.gz`, gói lành dùng tên trần.
   Join trên `Package_Name` nguyên văn, **không** chuẩn hoá PEP 503 ở bước này (sẽ làm lệch cặp).
2. **Tập lõi mới được vào kết luận.** Mọi hàm thống kê nhận tập lõi; tập lệch trạng thái chỉ để báo số.
3. **Δp phải cùng hướng nhãn.** Luôn lấy xác suất của **lớp độc** ở cả hai lượt, đừng lấy
   `predict_proba[:, 1]` mà không kiểm `classes_`.
4. **Bootstrap phải resample theo gói**, không resample riêng từng lượt — mất tính ghép cặp.
5. **Feature text so bằng chuỗi nguyên văn**, không parse — `State_Transition` là dict dạng chuỗi.
6. **n nhỏ.** 270 gói, tập lõi có thể còn ~200. Mọi p-value và CI đều phải in kèm `n`, và báo cáo
   phải nói CI rộng (11 §10 đã ghi là giới hạn).
