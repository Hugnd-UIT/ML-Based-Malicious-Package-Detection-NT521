# Kế hoạch chạy mẻ 270 gói (bám 09 + 10 bản mới)

> Dựa trên QĐ-1 (chạy cả hai lớp trên Ubuntu 24.04 / Python 3.12) và QĐ-2 (chấm điểm ngay sau mỗi gói) trong
> [10-QUYET-DINH-CHAY-THU-THAP.md](10-QUYET-DINH-CHAY-THU-THAP.md). Chỉ dùng tài liệu và code trong repo này.
> Ngày lập: 2026-11-21.

> ⚠️ **Trạng thái tài liệu: kế hoạch viết TRƯỚC khi chạy.** Các câu kiểu "chưa chạy trên VM thật", "chưa chạy trên dữ liệu Run A thật", "đồ án chưa có con số nào" là trạng thái lúc viết. Sau đó nhóm đã chạy **hai run thật** (Run A: Ubuntu 24.04, Run B: Ubuntu 20.04, 270 gói mỗi run); kết quả ở [19](19-KET-QUA-DANH-GIA.md) và [18](18-KET-QUA-SO-SANH-A-B.md). Nhóm dùng VMware nên quay snapshot bằng `SNAPSHOT_CMD` (vmrun), không dùng biến Hyper-V. R5 được chạy trên Run B (`runB2_*`). Thí nghiệm mạng giả lập đã bỏ có chủ đích. File 09 (danh sách việc nội bộ lúc đó) đã gỡ khỏi repo; các chỗ ghi "09 §…" chỉ để đối chiếu lịch sử.

## 0. Hai điều phải sửa trong file 10 trước khi làm theo

**0.1 Căn cứ của QĐ-1 (10 §2.3) đang bị nhiễm.** File 10 nói "gói độc chạy sai môi trường mà vẫn bắt đúng 9/10"
nên chạy 24.04 là ổn. Tao đối chiếu tên 10 gói độc test với `QUT-DV25_SysCall_Traces.csv`: **cả 10 đều nằm trong
dữ liệu train của tác giả** (`aaiohttp-0.1.tar.gz`, `aihottp-0.1.tar.gz`, `aiotoolsbox-1.4.5.tar.gz`, ...).
09 §1.1 cũng tự nói "trùng tên với gói của tác giả, không dùng cho RQ3". Vậy 9/10 là model chấm lại gói nó đã
học (mỗi gói rơi vào train với xác suất ~70%, vào train+val ~85%), và 8/10 là một họ `aiohttp`. Số này **không chứng
minh** gì về chuyện môi trường lệch. Quyết định QĐ-1 vẫn hợp lý vì lý do khác (hạ tầng đã debug sẵn, đo được thí
nghiệm 1 môi trường), nhưng đừng dẫn 9/10 làm bằng chứng trong báo cáo.

**0.2 Cách cài gói lành.** `trace_one.sh` dòng ~116-120 ép `--no-binary :all:` cho mọi gói, nên gói lành phải
build sdist (chạy `setup.py`) còn gói lành của tác giả cài theo tên (thường ra wheel, không chạy `setup.py`).
Hai kiểu cài cho dấu vết khác nhau, và gói lành build sdist sẽ giống gói độc hơn. Cần chốt và ghi báo cáo (mục D2 bên dưới).

## 1. Quyết định cần nhóm chốt (trước khi chạy, không đổi sau khi thấy số)

| # | Chốt cái gì | Đề xuất | Lý do |
|---|---|---|---|
| D1 | Model chính để báo số | `pipeline_E0-clean_GB.pkl`. E1, E2 báo kèm | 10 và README đã nghiêng về nó; TCP IP/Port không tái lập (README extractor) nên E1/E2 là đối chứng |
| D2 | Cách cài gói lành | Lượt chính: ép sdist như hiện tại (đồng nhất với gói độc, chỉ có archive). Ghi rõ tỉ lệ build fail như Table II. Nếu còn giờ: chạy lại 20-30 gói lành cài theo tên để so | Giữ code đã kiểm chứng; ghi nhận chiều lệch (FP có thể tăng) |
| D3 | Số lần chạy | Run A (QĐ-1): 270 gói trên 24.04/3.12. Run B (20.04/3.8) chỉ khi điều kiện ở 10 §2.6 xảy ra | Theo file 10 |
| D4 | Chiều lệch kỳ vọng | Ghi trước: gói độc trên 3.12 mang chữ ký môi trường của lớp lành, kỳ vọng FN tăng | 10 §2.5(b) |
| D5 | Ngưỡng dừng giữa chừng | Sau 20 gói mỗi lớp: nếu có gói log rỗng (xem §5) thì dừng sửa; nếu recall độc <50% **không dừng**, chạy hết rồi mới diễn giải (recall sập ở Run A chưa kết luận được, 10 §2.5) | Tránh dừng vì số xấu |

## 2. Việc trên host (không cần VM), làm trước

Thứ tự theo 09 §5, kèm việc nào chặn việc nào.

| # | Việc | File | Ghi chú |
|---|---|---|---|
| H1 | Vá `_detect_status()` nhận `ModuleNotFoundError`/`BackendUnavailable` | `extractor/parse_install.py` | 09 §3 #1. Chỉ ảnh hưởng thống kê Table II |
| H2 | `select_new_packages.py`: đọc `Combined Dataset.xlsx`, chuẩn hoá PEP 503, loại 14.271 tên của tác giả, chọn 135 độc mới (`pypi_malregistry`, mục thêm sau mốc dữ liệu tác giả) + 135 lành mới (top tải `pypistats.org/top`) | mới | **Chặn lớn nhất.** Phải chọn đa dạng họ mã độc, không lặp biến thể tên như `aiohttp` |
| H3 | `trace/vm_extract.py`: stdlib thuần, gọi `extract_one()`, ghi `out/<pkg>/features.json`, in số thô (10 §3.4) | mới | Chạy trong VM, không cài thêm gì |
| H4 | `train/score_one.py` hoặc cờ `--input-json` cho `train/score.py` | mới | Chấm 1 gói từ `features.json` bằng stack 3.8 trên host |
| H5 | `trace/run_remote.sh` / `.ps1`: vòng host (ssh trace → ssh extract → scp → score → in dòng kết quả) | mới | Dùng lại `trace_one.sh` nguyên vẹn (10 §3.3) |
| H6 | `extractor/build_dataset.py`: gộp `out/*` thành 1 CSV | mới | 09 §3 #4, dùng cho báo cáo cuối |
| H7 | Kiểm 270 tên chọn xong: không trùng tên tác giả, sha256 của gói độc khớp nguồn | trong H2 | In ra số trùng = 0 |

Kiểm H3 + H4 + H5 trước khi chạy thật: chạy 3 gói lành (`work_queue_sample.csv`) qua vòng host, thấy dòng kết quả
in ra từng gói. Lưu ý: lần test cũ ở 09/08 chưa có vòng này, nên đây là code chưa chạy lần nào.

## 3. Chuẩn bị VM

Dùng lại VM 24.04 đã test (08, manifest ghi: Ubuntu 24.04.1, kernel 6.8.0-53, Python 3.12.3, pip 24.0, setuptools 75.1.0, bcc 0.29.1, strace 6.8).

1. Hai VM cùng cấu hình, **tách theo lớp**: VM-M chỉ chạy gói độc, VM-B chỉ chạy gói lành. Không để gói lành chạy trên máy đã dính gói độc. Chạy song song được, ~5 giờ thay vì ~10 giờ (270 × ~127 s ≈ 9,5 giờ trên 1 VM, tính từ timestamp mẻ test).
2. Snapshot sạch trên cả hai. VM-M: quay về snapshot sau mỗi 27 gói (10 đợt) để mã độc để lại (cron, file, tiến trình) không nhiễm gói sau. Đây là đề xuất của tao, không có trong 05, ghi vào báo cáo nếu làm.
3. Cách ly mạng cho VM-M (09 §4.1 đã nói phải làm trước khi mở rộng). Host-only cắt hẳn Internet thì gói khai dependency thật (như `aiotoolsbox`) không tải được và trace đổi hẳn. Nên giữ Internet nhưng chặn LAN bằng iptables trên VM-M:
   - REJECT tới `10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 169.254.0.0/16, 100.64.0.0/10, 224.0.0.0/4, 240.0.0.0/4`
   - Chỉ cho DNS tới resolver đang dùng, ip6tables REJECT hết.
   - Chừa lại đúng IP host cho SSH (kiểm SSH còn sống sau khi bật luật, trước khi chạy).
4. Không shared folder, không giải nén archive độc trên host, thêm exclusion Defender cho thư mục đích nếu phải copy log về (09 §4.2).
5. Hai bước tay cũ: `ptrace_scope`, sudoers (08).

## 4. Pilot (10 gói) và điều kiện qua

Mỗi lớp 5 gói **mới** (lấy từ danh sách H2, không dùng 10 gói test cũ). Qua pilot khi đủ:

1. Mỗi gói in 1 dòng `pkg → nhãn (xác suất)` ngay khi xong.
2. `Total_System_Calls`, `Total_Paths`, `Total_Entries`, `Total_Reads` đều >0 với mọi gói cài thành công.
3. `manifest.csv` ghi đủ OS, kernel, python, pip, setuptools, bcc, strace.
4. `features.json` trong VM trùng tay với kết quả `extract_one()` chạy trên host cho cùng gói (kiểm 2 gói).
5. Sau khi quay snapshot, VM-M chạy lại bình thường.
6. SSH vẫn còn sau khi bật iptables.

## 5. Chạy chính (Run A)

```bash
# VM-M
export CLASS=malicious PY=/usr/bin/python3.12 VM_NAME=VM-M
nohup bash run_batch.sh work_queue_malicious.csv &
# VM-B
export CLASS=benign PY=/usr/bin/python3.12 VM_NAME=VM-B
nohup bash run_batch.sh work_queue_benign.csv &
```

Trong lúc chạy, vòng host (H5) in từng gói. Số thô nào = 0 thì dừng sửa (bảng 10 §3.4):

| Số = 0 / bất thường | Hỏng gì |
|---|---|
| `Total_System_Calls` | strace không gắn được (ptrace_scope) |
| `Total_Paths` | opensnoop chết (quyền root) |
| `Total_Entries` | tcpstates rỗng (`PYTHONUNBUFFERED`) |
| `Total_Reads` | filetop chết |
| `install_status` fail hàng loạt | sai cờ / môi trường |

Gói cài fail tự nhiên (build backend như `hatchling`) vẫn giữ trong manifest, báo tỉ lệ riêng, không tính vào recall/FPR (cần chốt khi đọc kết quả: tính cả hay không; ghi cả hai con số).

## 6. Sau khi chạy xong

1. `build_dataset.py` gộp thành 1 CSV 270 dòng.
2. Chấm bằng E0-clean GB (số chính), E1, E2 cho từng gói. Báo: recall lớp độc, FPR lớp lành, độ lệch giữa E0 và E1 (câu hỏi 09 §2.1).
3. Đếm gói độc khai dependency thật và tỉ lệ bị chấm sai so với nhóm còn lại (09 §2.2).
4. Báo kết quả theo bảng diễn giải 10 §2.5: recall cao = bằng chứng mạnh; recall sập = chưa kết luận, cần Run B.
5. Báo luôn phân bố họ mã độc trong 135 gói để người đọc biết mẫu có đa dạng không.
6. **Phân tích theo YC_R49** (§10): chạy `analysis/analyze_run.py` để có CI, phân tầng, phân loại lỗi, latency; rồi các phép đối chiếu phụ.

## 7. Run B — **BẮT BUỘC** (cập nhật 2026-11-21)

> 🔄 **Đổi so với bản trước và so với 10 §2.6.** Trước đây Run B là "có điều kiện" (chỉ chạy khi recall
> Run A thấp). Sau khi đối chiếu [../YC_R49.txt](../yeu-cau/YC_R49.txt) — phần *"Tập trung phân tích tác động của
> **OS**, thời gian chạy, dependency và sandbox tới quan sát"* — Run B trở thành **bắt buộc**: không có
> nó thì không có dữ liệu nào trả lời phần OS, và 05 §15 (cặp Run A/B) chính là thí nghiệm YC đòi.
>
> Cũng theo quyết định của nhóm: **bỏ hẳn thí nghiệm sandbox / mạng giả lập.** Giữ `netguard` như hiện
> tại (chặn LAN/host, giữ Internet). Phần "sandbox" trong YC được đáp ứng ở mức mô tả cấu hình + threat
> model, không chạy thí nghiệm riêng — **phải nói thẳng giới hạn này trong báo cáo**.

Hướng dẫn thao tác đầy đủ: [src/trace/README.md §4](../../src/trace/README.md).

Bốn yếu tố YC đòi, sau thay đổi này:

| Yếu tố | Đo bằng | Trạng thái |
|---|---|---|
| **OS** | Run A (24.04/3.12) vs Run B (20.04/3.8) | ✅ bắt buộc, có hướng dẫn |
| **Thời gian chạy** | `analysis/window_experiment.py` | ✅ (giới hạn: chỉ cắt strace, 16/36 cột) |
| **Dependency** | D2 (§1 bảng, `FORCE_SDIST=0`) + đếm gói độc khai dep thật (09 §2.2) | ✅ |
| **Sandbox** | mô tả cấu hình + threat model, **không có thí nghiệm** | ⚠️ giới hạn đã biết, ghi báo cáo |

**Rủi ro của Run B** (chưa ai kiểm trong đồ án này): bcc **0.12** cũ hơn bản đã test 5 năm, kernel 5.4.
Ba lệnh kiểm bắt buộc trước khi chạy (có ở README §4.1): `tcpstates-bpfcc` có tồn tại không, cờ
`opensnoop-bpfcc -d` có không, `setuptools` rơi về bản nào. Thiếu `tcpstates` ⇒ nhóm TCP (8/36 feature)
trống ⇒ chỉ so được ở E1/E2.

**Ràng buộc để A↔B so được:** dùng lại **đúng** queue + đúng archive (sha256) của Run A (README §4.3).
Nếu phải sửa `trace_one.sh` để chạy được trên 20.04 thì **sửa cho cả hai lượt và chạy lại Run A**.

### 7.1 R5 — lượt lặp lại (mẫu chứng nhiễu), ~40 phút

**Ai làm:** người chạy Run A, ngay sau khi Run A xong, trên đúng VM đó.
**Thao tác:** [src/trace/README.md §5](../../src/trace/README.md).

Chạy lại **10 gói độc + 10 gói lành** đã `status=success` ở Run A, trên **đúng VM của Run A**, giữ
nguyên mọi biến, **chỉ đổi `HOST_OUT=../runs/runA2_*`** — tức chỉ khác Run A đúng một thứ: thời điểm chạy.

**Phục vụ gì:** đo **nhiễu giữa hai lần chạy**. Không có số này thì khi so A↔B không tách được
"khác do OS" với "khác do chạy lại". Đã biết chắc nhiễu là có thật: `Remote_IP_Address_Access` /
`Remote_Port_Access` khớp **0%** với dữ liệu tác giả do CDN xoay vòng (06 §12) — đổi kể cả khi không
đổi gì; còn 34 cột kia thì chưa ai biết. R5 cũng hiệu chỉnh luôn flip-rate: nếu A↔A2 đã flip 5% thì
A↔B flip 7% gần như vô nghĩa.

Lợi ích kèm theo: đây là **số liệu tái lập cho rubric 5** (*"chạy lại cùng gói cho kết quả giống X%"*),
hiện đồ án chưa có con số nào.

Bỏ R5 thì script so sánh vẫn chạy, nhưng phần so feature phải in cảnh báo *"không có mẫu chứng —
không quy được cho OS"*, và khi bảo vệ bị hỏi *"sao biết do OS?"* thì không có câu trả lời.

## 8. Phải ghi vào báo cáo

1. Môi trường thu thống nhất 24.04/3.12, khác môi trường bất đối xứng của tập train; số là của mình, không phải "tái lập X% của bài báo" (10 §2.5a).
2. Chấm điểm inline chỉ để giám sát, extractor chạy sau khi cửa sổ 120 s đã đóng nên không đổi 36 feature (10 §3.5).
3. Cách cài gói lành (D2) và tỉ lệ build fail.
4. 10 gói test cũ nằm trong train của tác giả nên không dùng làm bằng chứng.
5. Việc quay snapshot và cách ly mạng. Theo Hoàng, thầy xác nhận "cô lập" nghĩa là không ảnh hưởng máy khác, mạng vẫn dùng được; nên `netguard` chặn LAN/host và giữ Internet là đúng ý. Vẫn ghi cách làm vào threat model.
6. Các giới hạn ở §10 (nhãn lành là giả định, "họ" chỉ là cụm tên, cắt cửa sổ chỉ áp dụng cho strace, CV trong 270 gói không cùng giao thức với RQ3).

## 9. Chưa kiểm chứng

> Cập nhật 2026-11-21: H1-H7 đã code xong, chi tiết và kết quả thử ở [12-BAO-CAO-SUA-CODE.md](../2-tai-lap/12-BAO-CAO-SUA-CODE.md).

- Vòng host (H3-H5) mới thử trên **VM giả lập** (ssh/scp giả, log lấy từ mẻ test 08), chưa chạy với VM thật.
- `netguard.sh` chưa chạy trên VM thật, chưa thử cùng SSH.
- Danh sách 270 gói đã có (`src/selection/`); tỉ lệ build fail của gói lành mới chưa biết, phải đo ở pilot.
- Ước tính giờ chạy lấy từ 14 gói test, chưa phải mẻ lớn.
- Sửa 10 §3.2: stack chấm điểm **dựng lại được** mà không cần Python 3.8. Python 3.12 + scikit-learn 1.3.2 +
  numpy 1.26.4 cho self-test 2141 dòng = 0.9809, khớp lúc train. Chỉ scikit-learn phải đúng 1.3.2.

## 10. Đối chiếu YC_R49 và phần bổ sung

Nguồn: [../YC_R49.txt](../yeu-cau/YC_R49.txt). Đã code, đã thử trên log test cũ (13 gói), **chưa chạy trên dữ liệu Run A thật**.

| YC / rubric đòi | Làm bằng | Chạy lúc nào | Lệnh (host, venv-score, thư mục `src`) |
|---|---|---|---|
| Sandbox, trace, schema, model baseline | phần H1-H7 ở trên | Run A | như §5 |
| Metric Precision/Recall/F1/FPR + CI (rubric 4) | `analysis/analyze_run.py`: Wilson 95% cho recall/FPR, bootstrap 2000 lần cho F1/precision/accuracy | sau Run A | xem dưới |
| Static/metadata baseline (YC) | `extractor/static_scan.py` quét tĩnh archive (không chạy); `analysis/baselines_cv.py` so static / dynamic / kết hợp, 10 seed × CV 5 fold trong 270 gói | trước/sau Run A | xem dưới |
| Phân tầng: typosquat, hành vi cài đặt, truy cập file/mạng, lành có install hook, family | `analysis/tags.py` gắn thẻ tự động, `analyze_run.py` xuất `strata.csv` | sau Run A | cùng lệnh analyze |
| Error taxonomy, FN/FP, hành vi trì hoãn | `analyze_run.py` xuất `errors.csv` + phân loại FN-A..D / FP-A..D | sau Run A | cùng lệnh analyze |
| Latency sau trích xuất, chi phí thu thập | `score_one.py` ghi `t_extract_ms`, `t_predict_ms`; manifest có `duration_s`; analyze tổng hợp | tự có khi chạy Run A | cùng lệnh analyze |
| Thời gian chạy ảnh hưởng quan sát | `analysis/window_experiment.py` cắt strace ở 30/60/90/120 s | sau Run A | xem dưới |
| Seed / phiên bản (rubric 2 khá/giỏi) | `train/seed_check.py` train lại E0-clean GB với 6 seed; `score_one.py` chặn sklearn khác 1.3.2 | bất kỳ lúc nào (~2,5 phút/seed) | xem dưới |
| Data card, provenance, license, checksum (rubric 3, 5) | `selection/make_data_card.py`; sha256 ở manifest | sau Run A | xem dưới |
| Snapshot/rollback, README, VM (rubric 5) | `netguard.sh`, snapshot `clean`, `trace/README.md` | Run A | như §3 |

```bash
# 1) Quét tĩnh (trước hoặc sau Run A, không cần chạy gói)
#    gói độc: tự chạy cuối download_selection.sh trong VM-M -> static_malicious.csv, kéo về host
#    gói lành: host tải sdist từ PyPI rồi quét (an toàn, đây là gói lành)
$PY_SCORE -m extractor.static_scan --fetch-benign selection/work_queue_benign.csv --out ../runs/static_benign.csv

# 2) Phân tích chính
$PY_SCORE -m analysis.analyze_run --dataset results/runA_dataset.csv --scores results/runA_E0.csv     --static ../runs/static_malicious.csv ../runs/static_benign.csv     --live-scores ../runs/runA_malicious/live_scores.csv ../runs/runA_benign/live_scores.csv     --out-dir results/runA_analysis

# 3) Static vs dynamic trong 270 gói
$PY_SCORE -m analysis.baselines_cv --dataset results/runA_dataset.csv     --static ../runs/static_malicious.csv ../runs/static_benign.csv --scores results/runA_E0.csv --out results/baselines_cv.csv

# 4) Thời gian chạy
$PY_SCORE -m analysis.window_experiment ../runs/runA_malicious ../runs/runA_benign     --artifact artifacts/pipeline_E0-clean_GB.pkl --windows 30 60 90 120 --out results/window_exp.csv

# 5) Seed (chạy nền được, ~15 phút cho 6 seed)
$PY_SCORE -m train.seed_check --out results/seed_check.csv

# 6) Data card
$PY_SCORE -m selection.make_data_card --selection selection/selection.csv     --manifests ../runs/runA_malicious/manifest.csv ../runs/runA_benign/manifest.csv --out ../DATA_CARD.md
```

**Giới hạn phải nói thẳng trong báo cáo:**
- Thẻ typosquat/combosquat/hook/"họ" là heuristic tự động (khoảng cách sửa ≤ 2 so với top 5.000; regex trong `setup.py`; cụm 5 ký tự đầu), không phải nhãn tay. Registry không công bố họ mã độc thật.
- Nhãn lành là giả định từ độ phổ biến, không quét malware. Nhãn độc dựa vào registry, nhóm không kiểm lại từng gói.
- `window_experiment` chỉ cắt được strace (16 trong 36 cột). opensnoop không có mốc thời gian, tcpstates chỉ có cột `MS` tương đối, filetop gộp khối 5 s nên giữ nguyên. Trong log 13 gói test cũ, thời gian strace thực tế trung vị khoảng 2 s, lớn nhất 12 s, nên cắt ở 30/60/90 s không đổi gì ở mẫu đó; số này mới là 13 gói, chưa phải mẻ lớn.
- Static baseline huấn luyện lại trong 270 gói bằng CV, không cùng giao thức với RQ3 (train CSV tác giả → test 270). Báo cáo phải đặt hai con số cạnh nhau và nói rõ.
- Với 270 gói CI rất rộng; tầng dưới 10 gói không đủ để kết luận.
- Hành vi "chỉ xuất hiện sau cài đặt" không đo được bằng install-time trace; `FN-B/FN-C` chỉ là dấu hiệu gián tiếp (không có install hook tĩnh, cài ok, vẫn bị bỏ sót).

## 11. So sánh Run A ↔ Run B

> Thiết kế đầy đủ đã tách ra file riêng: **[13-THIET-KE-SCRIPT-SO-SANH.md](13-THIET-KE-SCRIPT-SO-SANH.md)**
> (`analysis/compare_runs.py` — thiết kế, chưa code).

Tóm tắt để khỏi mở file: ghép cặp theo tên và tách **tập lõi** (cùng `install_status`) khỏi tập lệch
trạng thái → đồng thuận dự đoán + **chiều flip** + McNemar → dịch chuyển xác suất + Wilcoxon →
Δ metric với **CI ghép cặp (paired bootstrap)** → Δ feature **so với nhiễu nền** → thử phẫu thuật
(thay nhóm feature đường dẫn của B bằng của A rồi chấm lại). Làm trên cả E0-clean / E1 / E2.

⚠️ **Cần lượt R5 (lặp lại 15-20 gói trên đúng VM của Run A, ~40 phút)** để biết nhiễu nền giữa hai lần
chạy; thiếu nó thì phần so feature không quy được cho OS. Chi tiết: file 13 §2.
