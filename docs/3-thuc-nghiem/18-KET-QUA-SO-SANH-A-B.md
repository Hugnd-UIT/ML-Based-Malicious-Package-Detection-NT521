# Kết quả so sánh Run A (Ubuntu 24.04 / Python 3.12) và Run B (Ubuntu 20.04 / Python 3.8)

> **Phục vụ:** `YC_R49.txt` — "tập trung phân tích tác động của OS, thời gian chạy, dependency và sandbox tới quan sát" (RQ4), và RQ2 (vai trò nhóm TCP).
> Cùng 270 gói (135 độc / 135 lành), cùng mô hình huấn luyện trên CSV tác giả, chỉ khác môi trường thu thập.
> Dữ liệu: `results/runA_dataset.csv`, `results/runB_dataset.csv` (trích lại từ log thô, không dùng điểm inline). Phép so cặp chỉ lấy gói **cài thành công ở cả hai run**.
> **Ngày lập:** 2026-11-23

---

## 1. Kết quả chung

Recall / FPR trên gói cài thành công (độc n=116 ở A, 98 ở B; lành n=121 ở A, 116 ở B):

| Biến thể | Run A (24.04) recall / FPR | Run B (20.04) recall / FPR |
|---|---|---|
| E0-clean (36 đặc trưng) | 65,5% / **0,0%** | 70,4% / **0,0%** |
| E1 (bỏ TCP + Install) | 85,3% / **76,0%** | 66,3% / 3,4% |
| E2 (bỏ thêm Filetop text) | 84,5% / **66,9%** | 57,1% / 7,8% |

## 2. So cặp trên cùng gói (McNemar, kèm Δproba)

| Biến thể | Lớp | n | chỉ A đoán "độc" | chỉ B đoán "độc" | McNemar p | \|Δp\| trung vị |
|---|---|---|---|---|---|---|
| E0-clean | độc | 98 | 0 | 0 | 1 | 0,030 |
| E0-clean | lành | 111 | 0 | 0 | 1 | 0,038 |
| E1 | độc | 98 | 22 | 0 | 4,8×10⁻⁷ | 0,257 |
| E1 | lành | 111 | **85** | 0 | 5,2×10⁻²⁶ | **0,540** |
| E2 | độc | 98 | 30 | 0 | 1,9×10⁻⁹ | 0,280 |
| E2 | lành | 111 | **71** | 1 | 3,1×10⁻²⁰ | 0,481 |

Đường nền nhiễu (R5, chạy lại cùng máy): **0/20 lật nhãn**, lệch proba tối đa 0,027.

## 3. Diễn giải

**E0-clean ổn định tuyệt đối qua hai hệ điều hành.** Không gói nào đổi nhãn ở cả hai lớp, `|Δp|` ~0,03–0,04, cùng bậc với nhiễu nền. Phần chênh recall 65,5% (A) và 70,4% (B) đến từ tập gói cài thành công khác nhau chứ không phải từ đổi nhãn trên cùng gói.

**E1/E2 bị OS đẩy lệch một chiều về phía "độc".** Trên 111 gói lành cài thành công ở cả hai run, E1 đoán nhầm 88 gói ở Run A so với 3 gói ở Run B; mọi chuyển nhãn đều theo một hướng (85 gói chỉ A đoán độc, 0 gói chỉ B đoán độc). `|Δp|` trung vị 0,54, lớn hơn mức nhiễu nền khoảng 20 lần. Hiệu ứng này là thật, không phải nhiễu đo.

**Nhóm Install (đếm dependency) là cái neo giữ E0-clean ổn định, còn nhóm TCP thì không.** Đây là câu trả lời cho RQ2. Trên 111 gói lành của Run A, đặt riêng từng nhóm về 0 rồi chấm lại bằng E0-clean:

| Nhóm bị đặt về 0 | Gói lành bị đoán nhầm "độc" (/111) |
|---|---|
| không đổi | 0 |
| TCP (5 cột) | **0** |
| Install (3 cột dependency) | **94** |
| Install + TCP | 94 |

Nhóm Install ổn định theo OS hơn hẳn các nhóm còn lại: trên 111 gói chung, trung vị `Total_Dependency_Count` = 3 và `Direct_Dependency_Count` = 2 ở cả hai run, và 80/111 gói có `Direct_Dependency_Count` giống hệt giữa A và B (57/111 với `Total_Dependency_Count`; phần lệch do phiên bản gói phụ thuộc pip chọn khác nhau theo Python). Vì vậy kỳ vọng ban đầu ở file 09 mục 2.1 (danh sách việc nội bộ, đã gỡ khỏi repo) (bỏ nhóm TCP để loại nhiễu) là **sai về đối tượng**: bỏ TCP không làm gì, bỏ Install mới là thứ làm E1/E2 mất ổn định. (E1/E2 bỏ cả hai nhóm cùng lúc nên riêng phép so A↔B không tự tách được; phép đặt-về-0 ở bảng trên mới tách được.)

**Hệ quả quan trọng: tính ổn định của E0-clean không phải bằng chứng mô hình học được hành vi bền vững.** Cái neo giữ nó ổn định qua OS chính là đường tắt `Direct_Dependency_Count` đã tách ở `16-CONCEPT-MAP-VA-NHAN.md` mục 4.3 ("có dependency ⇒ lành"). Cùng một đường tắt vừa che chắn E0-clean khỏi lệch môi trường, vừa khiến nó mù với gói độc có dependency thật. Hai kết quả này là hai mặt của một cơ chế, không phải hai phát hiện độc lập. Lưu ý điều này mâu thuẫn với kỳ vọng ban đầu ở file 09 mục 2.1 (danh sách việc nội bộ, đã gỡ khỏi repo) rằng bỏ nhóm TCP là cách loại nhiễu.

**Cơ chế lệch trải trên nhiều nhóm đặc trưng.** Trên nền Run A, hoán đổi riêng từng nhóm sang giá trị Run B chỉ giảm một phần số gói lành bị đoán nhầm (E1, /111):

| Nhóm đổi sang giá trị Run B | E1 |
|---|---|
| không đổi (Run A) | 88 |
| SysCall (6 cột đếm) | 50 |
| Opensnoop (7 cột đường dẫn) | 45 |
| Pattern (10 cột văn bản) | 75 |
| Filetop / TCP / Install | 88 |
| đổi hết (= Run B) | 3 |

Không có "một đặc trưng thủ phạm" như ở thí nghiệm dependency (nơi một cột duy nhất `Direct_Dependency_Count` là đủ). Môi trường 24.04/3.12 dịch chuyển đồng thời nhiều nhóm; điển hình trung vị `Other_DIR_Installation` gấp 5,1 lần, `Sys_Access` gấp 4,9 lần, `Total_Read_Data_Transfer` gấp 55 lần so với Run B.

## 4. Giới hạn phải nêu khi dùng kết quả này

1. **OS, Python, kernel, glibc, bcc, strace đổi cùng lúc.** Phép so A↔B chỉ nói "môi trường thu thập" có ảnh hưởng, không tách được yếu tố nào trong số đó chịu trách nhiệm. Muốn tách phải đổi từng biến một (ví dụ cùng 24.04 nhưng cài Python 3.8), việc này chưa làm.
2. **Hai run do hai người, hai máy chủ chạy** (phần cứng, mạng khác nhau), nên một phần chênh có thể do máy chứ không do OS. Đường nền nhiễu R5 chỉ đo ở một máy (Run B).
3. **Phép so cặp chỉ trên gói cài thành công ở cả hai run** (98 độc, 111 lành), nên không nói gì về gói cài lỗi.
4. **Run A chưa có bản R5 riêng**, đường nền nhiễu dùng chung của Run B là xấp xỉ.
5. Chưa kiểm chứng E0-clean còn ổn định không với gói độc có dependency thật; hai kết quả (ổn định qua OS, nhưng mù với dependency) cùng đúng và không mâu thuẫn nhau.
