# Kết quả đánh giá: metric, phân tầng, lỗi, baseline

> **Phục vụ:** `YC_R49.txt` rubric 4 — bảng kết quả, confusion matrix, error taxonomy, threats to validity; và yêu cầu "đối chiếu phân tích động với static baseline, phân tầng theo typosquatting / hành vi cài đặt / truy cập file".
> Mô hình: E0-clean + GradientBoosting, huấn luyện trên CSV tác giả (14.271 gói), đánh giá trên 270 gói mới.
> Nguồn chi tiết: `results/runA_analysis/`, `results/runB_analysis/` (REPORT.md, errors.csv, strata.csv), `results/baselines_cv_runB.csv`.
> **Ngày lập:** 2026-11-23

---

## 0. Đối chiếu với bài gốc trên tập test QUT-DV25 (rubric 2)

Cùng dữ liệu của tác giả, chia 70/15/15 seed 42, siêu tham số đúng theo bài. Số của bài lấy từ Bảng IV (cột Combined). Nguồn: `src/results/results.csv`.

| Mô hình | Bài báo | Nhóm, E0-leak | Nhóm, E0-clean | Kết luận |
|---|---|---|---|---|
| RF | 0,9599 | 0,8996 | 0,9038 | **không tái lập** (−6 điểm), đã tìm ra nguyên nhân, xem dưới |
| DT | 0,9402 | 0,9524 | 0,9510 | tái lập được (+1,2) |
| SVM | 0,9528 | 0,9248 | 0,9253 | không tái lập (−2,8) |
| GB | 0,9411 | 0,9813 | 0,9809 | vượt bài (+4,0) |

Thứ hạng cũng khác: bài kết luận RF tốt nhất, nhóm thu được GB tốt nhất. Một bản tái lập **độc lập** khác (code khác, có cả bước chọn đặc trưng Pearson/IMS của bài) cũng ra RF 0,885–0,925 và GB ~0,98, nên lệch này không phải lỗi riêng của hiện thực này.

**Chẩn đoán RF** (`analysis/diag_rf.py`, giữ nguyên dữ liệu và cách chia, chỉ đổi siêu tham số RF; nguồn `results/diag_rf.csv`):

| Cấu hình RF | Test Acc |
|---|---|
| theo bài: 100 cây, `max_depth=8`, `max_features` mặc định (`sqrt`) | 0,9038 |
| `max_depth=16` | 0,9295 |
| không giới hạn độ sâu | 0,9491 |
| `max_depth=8`, **`max_features=0.3`** | **0,9673** |

Nguyên nhân: vector hoá n-gram cho các cột văn bản sinh ra **52.910 cột**, phần lớn là n-gram hiếm. Với mặc định `max_features='sqrt'` của scikit-learn, mỗi lần tách chỉ xét ~230 cột ngẫu nhiên nên gần như không gặp cột có ích, cộng thêm `max_depth=8` nông. Bài không công bố `max_features`; chỉ cần đặt giá trị này là RF vượt mốc của bài (0,9673 > 0,9599). Kết luận: con số của bài tái lập được, nhưng **phụ thuộc vào một siêu tham số không được công bố**. Đây là kết quả kiểm tra độ nhạy (rubric 2, mức khá/giỏi).

**Kiểm tra seed** (`train/seed_check.py`, 6 seed đổi cả cách chia lẫn mô hình, nguồn `results/seed_check.csv`): E0-clean GB đạt Test Acc 0,9867 ± 0,0029 (0,9809–0,9902), recall 0,9877 ± 0,0045, FPR 0,0143 ± 0,0023.

Thông số tái lập: Python 3.8.10, scikit-learn 1.3.2, numpy 1.24.4, pandas 2.0.3 (đầy đủ ở `requirements-lock.txt`). Huấn luyện lại cho ra cùng metric tới 3 chữ số; file `.pkl` khác hash do pickle không tất định theo byte.

## 1. Metric chính (độc = lớp dương; khoảng tin cậy Wilson 95%)

| | Run A (24.04 / Py3.12) | Run B (20.04 / Py3.8) |
|---|---|---|
| TP / FN / FP / TN | 90 / 45 / 0 / 135 | 94 / 41 / 1 / 134 |
| Recall | 66,7% (58,4–74,1) | 69,6% (61,4–76,8) |
| FPR | 0,0% (0,0–2,8) | 0,7% (0,1–4,1) |
| Precision | 100,0% | 98,9% (96,6–100,0) |
| F1 | 80,0% (73,7–85,6) | 81,7% (75,9–86,8) |
| Accuracy | 83,3% | 84,4% |
| Recall chỉ gói cài thành công | 65,5% (n=116) | 70,4% (n=98) |

Hai khoảng tin cậy recall chồng lên nhau nhiều: không đủ cơ sở nói OS làm đổi recall của E0-clean. Không báo accuracy riêng lẻ vì lớp cân bằng 135/135 nhưng lỗi lệch hẳn về FN.

## 2. Phân tầng

**Theo số dependency (tầng quyết định):**

| Tầng | Run A recall | Run B recall |
|---|---|---|
| gói độc **không** dependency | 100,0% (95,9–100,0), n=90 | 97,9% (92,7–99,4), n=96 |
| gói độc **có** dependency | **0,0% (0,0–7,9), n=45** | **0,0% (0,0–9,0), n=39** |

Tái hiện trên hai môi trường độc lập, hai máy, hai người chạy. Đây là bằng chứng mạnh nhất của đồ án; cơ chế và thí nghiệm nhân quả ở [16-CONCEPT-MAP-VA-NHAN.md](../1-doi-tuong/16-CONCEPT-MAP-VA-NHAN.md) mục 4.3.

**Theo kết cục cài đặt:** gói cài thành công và không thành công cho recall gần nhau (65,5% / 73,7% ở A; 70,4% / 67,6% ở B). Gói không cài được vẫn bị đoán "độc" phần lớn: mô hình không phân biệt "không có hành vi độc" với "chưa chạy được dòng nào".

**Theo typosquatting / combosquatting (Run B):** typosquat recall 80,0% (n=5, CI 37,6–96,4), combosquat 85,7% (n=7, CI 48,7–97,4); các gói không thuộc nhóm này 69%. **Cỡ mẫu 5 và 7 quá nhỏ để kết luận**, khoảng tin cậy phủ gần cả đoạn 40–97%. Chỉ nên nêu là "không thấy tín hiệu bất lợi", không nêu như phát hiện.

**Theo kiểu tấn công** (thay cho "họ mã độc"; `analysis/strata_ttp.py`, nguồn `results/strata_ttp.csv`; nhóm tự gán bằng heuristic từ tên/log, một gói có thể thuộc nhiều nhóm):

| Nhóm gói độc | n | Run A recall (CI) | Run B recall (CI) |
|---|---|---|---|
| typosquat | 5 | 80,0% (37,6–96,4) | 80,0% (37,6–96,4) |
| combosquat | 7 | 85,7% (48,7–97,4) | 85,7% (48,7–97,4) |
| dependency confusion (version ≥ 99) | 8 | 87,5% (52,9–97,8) | 87,5% (52,9–97,8) |
| PoC/CTF (theo tên) | 13 | 92,3% (66,7–98,6) | 92,3% (66,7–98,6) |
| gọi về máy chủ ngoài (IP lạ) | 13 / 12 | 69,2% (42,4–87,3) | 75,0% (46,8–91,1) |
| tất cả | 135 | 66,7% | 69,6% |

Mọi nhóm đều có n ≤ 13 nên khoảng tin cậy rất rộng (gần cả đoạn 40–98%); **không kết luận nhóm nào dễ hay khó hơn**. Điều rút ra được: các nhóm nhỏ này đều cao hơn mức chung (66,7–69,6%) vì chúng gồm nhiều gói không có dependency, còn phần kéo recall tổng xuống là nhóm có dependency (mục 2). Nhóm gọi về máy chủ ngoài (tín hiệu hành vi độc rõ nhất) lại **thấp nhất** (69–75%): mô hình bỏ sót một phần gói thực sự liên lạc với hạ tầng của kẻ tấn công.

**Theo mức truy cập file (Run B):** cao 60,9% (n=46), vừa 75,0% (n=60), thấp 72,4% (n=29); chênh lệch nằm trong khoảng tin cậy chồng lấn.

## 3. Phân loại lỗi

| Nhóm lỗi âm giả (FN) | Run A | Run B | Ý nghĩa |
|---|---|---|---|
| FN-E: cài thành công, có dependency thật | **40** | **29** | mô hình đi đường tắt "có dependency ⇒ lành"; nguyên nhân đã chứng minh bằng thí nghiệm phản chứng ([16](../1-doi-tuong/16-CONCEPT-MAP-VA-NHAN.md) mục 4.3) |
| FN-A: cài không thành công | 5 | 12 | trace không có hành vi cài đặt |
| Còn lại (cài thành công, không dependency) | 0 | 0 | — |

**Bản phân loại cũ đã bị bỏ vì diễn giải sai.** Bản trước chia FN theo "có install hook tĩnh hay không" (FN-B/C/D) và gợi ý nhóm không có hook là do "payload không kích hoạt lúc cài". Kiểm tra chéo cho thấy **100% FN cài thành công đều có dependency** ở cả hai run, nên việc chia theo hook không giải thích được lỗi nào. Quy tắc hiện tại xét dependency trước (`analysis/analyze_run.py`, hàm `classify_error`).

**Đọc tay xác nhận** (Run B, 6 gói): 3 gói FN-E (`abhamzufu`, `aiosendletter`, `auclean`) đều có dòng `Collecting <dependency> (from <gói>)` và `Successfully installed`, tức đã cài thật cả dependency. 3 gói FN-A đều lỗi cài thật: `cffi_curl` yêu cầu Python ≥ 3.9, `ctf-q21-empire-tmp` thiếu `requests` lúc build, `dmclc` có dependency không tồn tại trên PyPI. 6/6 khớp với nhãn tự động.

**Hệ quả cho yêu cầu "install-time monitoring có thể bỏ sót hành vi trì hoãn":** dữ liệu này **không** cung cấp bằng chứng trực tiếp cho giới hạn đó, vì không còn FN nào ngoài hai nhóm trên. Giới hạn vẫn đúng về mặt thiết kế (cửa sổ chỉ quan sát lúc cài, xem [17-THREAT-MODEL.md](../1-doi-tuong/17-THREAT-MODEL.md) Phần A mục 4) nhưng phải nêu như giới hạn cấu trúc, không như kết quả đo được.

Dương giả (FP): Run A 0, Run B 1 (gói lành cài thất bại, log bất thường). Các thẻ tự động (`t_*`) là heuristic, không phải nhãn tay. **Không phân tầng theo "family"**: registry không công bố họ mã độc, và đại diện xấp xỉ theo cụm tên cho ra 134 cụm trên 135 gói độc (gần như mỗi gói một cụm), nên vô nghĩa.

## 4. Baseline tĩnh so với động (Run B, 269 gói, CV 10 seed × 5 fold)

| Bộ đặc trưng | Mô hình | Recall | FPR | F1 |
|---|---|---|---|---|
| Tĩnh (`s_*` từ quét `setup.py`/metadata) | GB | 91,3% ±1,0 | 7,0% ±1,1 | 92,1% |
| Động (22 cột số) | GB | 93,9% ±0,8 | 2,8% ±0,9 | 95,5% |
| Tĩnh + động | GB | 95,4% ±1,0 | 2,8% ±0,8 | 96,3% |
| *Mô hình tác giả, train CSV gốc → test 270* | GB | *69,6%* | *0,7%* | *81,7%* |

**Cảnh báo bắt buộc khi trích bảng này:**
1. Ba dòng đầu là CV **bên trong 270 gói mới** (huấn luyện lại trên chính tập này), không cùng giao thức với dòng cuối. Không so trực tiếp.
2. **Nhãn trùng hoàn toàn với cách cài đặt.** Cả 135 gói độc cài từ archive cục bộ (`local_archive*`), cả 135 gói lành cài theo tên từ PyPI (`by_name`/`sdist_main*`), và chạy trên hai VM khác nhau. Một phần của 93,9% có thể là dấu vết quy trình thu thập chứ không phải hành vi. Đây cũng là confound của tập gốc tác giả (đã nêu ở `05-THIET-KE-THU-TRACE.md`). Vì vậy **không kết luận "động tốt hơn tĩnh"**; chỉ kết luận được: cả hai đều phân biệt tốt nhãn trong tập này, và đặc trưng động tự nó có sức phân biệt, nên mức 69,6% của mô hình tác giả là do **phân phối tập huấn luyện**, không phải do bộ đặc trưng vô dụng.
3. 270 gói là ít; độ lệch giữa seed chỉ đo độ ổn định của cách chia, không phải sai số lấy mẫu.

**Run A (24.04) cho kết quả tương tự** (`results/baselines_cv_runA.csv`, 269 gói): tĩnh GB recall 91,3% / FPR 7,0% / F1 92,1%; động GB 93,1% / 5,2% / 93,9%; tĩnh + động GB 93,5% / 4,2% / 94,6%.

**Phép kiểm confound** (`analysis/baseline_confound.py`, GB, 10 seed × 5 fold, F1): bỏ dần các nhóm đặc trưng dính trực tiếp tới việc tải mạng và khai báo dependency khỏi bộ đặc trưng động.

| Bộ đặc trưng động | Run A | Run B |
|---|---|---|
| đủ 22 cột số | 0,935 | 0,960 |
| bỏ TCP (4 cột) | 0,935 | 0,958 |
| bỏ Install (3 cột) | 0,935 | 0,940 |
| bỏ TCP + Install | 0,938 | 0,939 |
| bỏ thêm `Network_Operations` và 2 cột khối lượng Filetop (còn 12 cột) | **0,866** | **0,871** |

Bỏ 10 cột dính mạng/dependency thì F1 giảm khoảng 0,07–0,09 nhưng vẫn ở mức 0,87. Confound giải thích **một phần**; 12 cột còn lại (đếm syscall, đường dẫn truy cập) vẫn phân biệt được hai lớp. Chưa loại trừ được việc các cột này cũng mã hoá khác biệt "cài từ archive cục bộ" với "cài theo tên", nên kết luận vẫn không đi quá "đặc trưng động tự nó có sức phân biệt".

## 5. Latency và chi phí thu thập

| | Giá trị |
|---|---|
| Trích đặc trưng (host, trung vị / p95 / tối đa) | 75 ms / 2,26 s / 14,2 s |
| Chấm điểm (trung vị / p95) | 8,3 ms / 27,9 ms |
| Thu trace | ~136 giây mỗi gói (cửa sổ 120 s cố định) |
| Tổng thời gian VM, 270 gói | ~10,2 giờ (Run B) |

Chi phí chủ yếu là thời gian chờ cửa sổ quan sát (>95%), không phải tính toán. Số liệu lấy từ `results/runB_analysis/REPORT.md` mục 4.

## 5.1 Thí nghiệm cửa sổ quan sát (tác động của thời gian chạy, Run B)

Cắt log strace tại 30 / 60 / 90 / 120 giây kể từ dòng đầu, trích lại đặc trưng, chấm lại bằng E0-clean (`analysis/window_experiment.py`, 270 gói):

| Cửa sổ | Recall | FPR | Số gói đổi nhãn so với 120 s | Số gói có đặc trưng giống bản đầy đủ |
|---|---|---|---|---|
| 30 s | 69,6% | 0,7% | 0 | 238/270 |
| 60 s | 69,6% | 0,7% | 0 | 251/270 |
| 90 s | 69,6% | 0,7% | 0 | 255/270 |
| 120 s | 69,6% | 0,7% | 0 | 270/270 (kiểm tự động) |

Lý do: thời gian strace thực tế của mỗi gói rất ngắn (trung vị **4 giây**, p95 97 giây, tối đa 110 giây), vì strace bám theo tiến trình `pip` và dừng khi `pip` thoát. Chỉ 32/270 gói có strace dài hơn 30 giây, 19/270 dài hơn 60 giây. Phần lớn cửa sổ 120 giây là thời gian chờ.

**Giới hạn phải nêu cùng với kết quả này:**
1. Chỉ cắt được strace, tức 16/36 đặc trưng (SysCall 6 + Pattern 10). `opensnoop`, `tcpstates`, `filetop` không có mốc thời gian dùng được nên giữ nguyên đầy đủ ở mọi mốc. Vì vậy kết quả đo tác động của việc cắt strace, **chưa phải** của một cửa sổ ngắn thật sự; không kết luận được "cửa sổ 30 giây là đủ cho toàn hệ thống".
2. Strace chỉ phủ vòng đời của `pip`, nên thí nghiệm này không nói gì về hành vi **sau khi** `pip` thoát (tiến trình con chạy nền, hành vi trì hoãn). Đó là giới hạn thiết kế đã nêu ở [17-THREAT-MODEL.md](../1-doi-tuong/17-THREAT-MODEL.md) Phần A mục 4.
3. Chưa đo Run A.

Hệ quả về chi phí: 136 giây mỗi gói gần như toàn bộ là thời gian chờ cố định của cửa sổ, không phải thời gian làm việc của `pip`.

## 6. Threats to validity (tổng hợp)

| Loại | Mối đe doạ | Mức |
|---|---|---|
| Nội tại | Nhãn trùng với cách cài và VM (mục 4); nhãn độc kế thừa từ registry, 9,6% là PoC/CTF | Cao |
| Nội tại | 27% gói độc không cài được, mô hình vẫn đoán "độc" (đúng vì lý do sai) | Cao |
| Ngoại suy | Tập huấn luyện 2023–2024, kiểm thử 2025–2026: domain shift ở dependency | Cao (là phát hiện chính) |
| Ngoại suy | Chỉ hai môi trường, hai máy; OS/Python/kernel đổi đồng thời | Trung bình |
| Thống kê | Mẫu nhỏ ở nhiều tầng (typosquat n=5,7; phản chứng n=8; R5 n=20) | Trung bình |
| Cấu trúc | Cửa sổ 120 s: hành vi trì hoãn hoặc sau cài đặt không quan sát được | Giới hạn thiết kế |
| Cấu trúc | Không có thí nghiệm sandbox/mạng giả lập (bỏ có chủ đích) | Giới hạn đã chọn |
