# Threat model

> **Phục vụ:** `YC_R49.txt` rubric 1 (minh chứng bắt buộc: threat model) và rubric 5 (an toàn mẫu mã độc).
> Gồm **hai phần tách bạch**: (A) mô hình mối đe doạ của **đối tượng được nghiên cứu**, và
> (B) mô hình mối đe doạ của **chính phòng thí nghiệm** khi chạy mã độc thật.
> Sơ đồ khái niệm và định nghĩa nhãn: [16-CONCEPT-MAP-VA-NHAN.md](16-CONCEPT-MAP-VA-NHAN.md).
> **Ngày lập:** 2026-11-22

---

# PHẦN A — Mối đe doạ được nghiên cứu: gói PyPI độc hại

## 1. Tài sản cần bảo vệ

| # | Tài sản | Vì sao hấp dẫn kẻ tấn công |
|---|---|---|
| A1 | **Bí mật trên máy lập trình viên / CI** | token PyPI, khoá SSH, biến môi trường CI, thông tin ví tiền mã hoá |
| A2 | **Mã nguồn và artifact build** | chèn backdoor vào sản phẩm → lan xuống toàn bộ người dùng cuối |
| A3 | **Quyền thực thi trên máy CI** | CI thường chạy với quyền cao, có mạng nội bộ, là bàn đạp đi sâu |
| A4 | **Chuỗi cung ứng phía sau** | một gói bị nhiễm kéo theo mọi dự án phụ thuộc vào nó |

## 2. Mô hình kẻ tấn công

| Khía cạnh | Giả định |
|---|---|
| **Năng lực** | Đăng ký tài khoản PyPI và publish gói tuỳ ý. **Không cần** chiếm quyền sẵn, không cần lỗ hổng phần mềm, không cần tương tác với nạn nhân ngoài việc nạn nhân gõ `pip install`. |
| **Mục tiêu** | Thực thi mã tuỳ ý trên máy nạn nhân, càng sớm càng tốt trong vòng đời sử dụng gói. |
| **Vị trí** | Ngoài hệ thống nạn nhân; chỉ dựa vào việc nạn nhân chủ động cài gói. |
| **Hạn chế** | Không kiểm soát được PyPI, không sửa được gói của người khác, không chặn/sửa được traffic của nạn nhân. |

**Điểm mấu chốt:** PyPI **không kiểm duyệt nội dung** gói trước khi phát hành. Rào cản duy nhất là nạn nhân phải *chọn nhầm tên* hoặc *trình phân giải phụ thuộc chọn nhầm gói*. Đó là lý do mọi TTP quan sát được đều xoay quanh **đánh lừa việc chọn tên** (xem file 16 mục 3).

## 3. Ranh giới tin cậy và điểm xâm nhập

```
    [ PyPI index ]  ← kẻ tấn công publish tự do, KHÔNG kiểm duyệt
           │
    ═══════╪═══════════  ⚠ RANH GIỚI TIN CẬY  ⚠
           │              (nạn nhân ngầm tin index là sạch)
           ▼
    [ pip install ]  ─── tải archive ──► giải nén ──► CHẠY CODE CỦA GÓI
                                                         │
                                  setup.py  /  build backend của pyproject.toml
                                                         │
                                                         ▼
                                      quyền của người chạy pip
                                   (thường là user; trong CI thường cao hơn)
```

**Điểm xâm nhập quyết định:** `pip` phải **thực thi code của gói** để lấy metadata và build. Nghĩa là mã độc chạy **trước khi người dùng `import` bất kỳ dòng nào**, trước mọi khâu review code. Trên 135 gói độc: 68 gói chỉ có `setup.py`, 54 gói chỉ có `pyproject.toml` + build backend, 9 gói có cả hai, 4 gói lỗi ngay ở bước cài build dependencies nên log không nêu tệp cấu hình.

## 4. Phạm vi phát hiện: trong và ngoài tầm

| | Nội dung |
|---|---|
| ✅ **Trong tầm** | Mọi hành vi xảy ra **trong cửa sổ 120 giây của `pip install`**: lời gọi hệ thống, mở/đọc/ghi file, kết nối TCP ra ngoài, tiến trình con sinh ra, phụ thuộc được tải về. |
| ❌ **Ngoài tầm** | Payload chỉ kích hoạt lúc **`import`** (sau khi cài xong). Hành vi **trì hoãn** theo thời gian/điều kiện. Persistence sau cài. Hành vi cần tương tác người dùng. Nội dung dữ liệu bị đánh cắp (chỉ thấy *có kết nối*, không thấy *gửi gì*). |

## 5. Giả định mà cơ chế phát hiện dựa vào — và chỗ chúng gãy

| # | Giả định | Thực tế đo được |
|---|---|---|
| G1 | Mã độc **chạy** trong lúc cài | ❌ gãy với **37/135 gói (27,4%)** không cài được — trace gần như rỗng, nhưng mô hình vẫn đoán "độc" 67,6% → **đúng vì lý do sai** |
| G2 | Telemetry kernel phản ánh trung thực hành vi | ✅ giữ được — nhưng đặc trưng là **số đếm tuyệt đối**, nên lẫn cả hoạt động nền của HĐH, không tách được riêng gói |
| G3 | Mã độc **không** phát hiện được môi trường phân tích | ⚠️ chưa kiểm chứng — không đo được "mã độc im lặng vì biết đang bị theo dõi"; đây là **điểm mù không thể loại trừ** |
| G4 | Phân phối dữ liệu huấn luyện giống phân phối thực tế | ❌ **gãy nặng nhất** — xem mục 6 |
| G5 | Nhãn trong tập đánh giá là chính xác | ⚠️ 13/135 gói độc thực chất là PoC của nhà nghiên cứu, không phải mã độc nhắm nạn nhân (file 16 mục 2.3) |

## 6. Mối đe doạ đối với chính cơ chế phát hiện (attack on the detector)

Phát hiện quan trọng nhất của đồ án, và nó là một **lỗ hổng thiết kế**, không phải lỗi kỹ thuật:

> Trong tập huấn luyện, **chỉ 1/7.127 gói độc** khai phụ thuộc trực tiếp, so với **3.597/7.144 gói lành (50,4%)**.
> Mô hình vì thế học quy tắc *"có phụ thuộc ⇒ lành"* — đúng 99,986% trên tập huấn luyện.

**Hệ quả an ninh trực tiếp:** kẻ tấn công né được hệ thống **chỉ bằng cách thêm vài dòng `install_requires` hợp lệ** vào gói độc — không cần sửa payload, không cần làm rối mã, không cần kỹ thuật kháng phân tích nào. Chi phí tấn công gần bằng không.

Bằng chứng trên dữ liệu mới: trong 98 gói độc cài thành công của Run B, **29 gói khai phụ thuộc thật và toàn bộ 29 gói đều bị bỏ sót**; 69 gói còn lại bị bắt gần như tuyệt đối.

**Khai thác thử nghiệm (proof-of-concept né tránh, kiểm soát được, không phát tán):** lấy 8 gói độc đang bị bắt đúng (0,96–0,99 độ tin cậy), thêm `install_requires=["requests", "aiohttp"]` vào `setup.py` — không đổi bất kỳ dòng payload nào — rồi chạy lại trên cùng hạ tầng thu trace. Kết quả: **8/8 gói lật từ "độc" sang "lành"** (proba trung vị 0,987 → 0,006), trên cả ba biến thể mô hình (E0-clean/E1/E2). Đối chiếu với đường nền nhiễu đo riêng (chạy lại 20 gói không đổi gì: 0/20 lật nhãn, lệch proba tối đa 2,68%), mức lật này **lớn hơn nhiễu nền hơn 35 lần** — không thể là ngẫu nhiên của phép đo.

→ Đây là **bằng chứng nhân quả, không chỉ tương quan**: kẻ tấn công né được hệ thống phát hiện chỉ bằng cách khai thêm vài dòng dependency hợp lệ vào gói độc, chi phí gần như bằng không, không cần kỹ năng né tránh chuyên sâu. Khi triển khai thật, đây là **điều kiện thất bại có thể bị khai thác chủ động**, phải nêu ở mục threats-to-validity.

---

# PHẦN B — Mối đe doạ của phòng thí nghiệm: chạy mã độc thật

> Yêu cầu đề bài: *"Không chạy package độc hại trên máy thật"*.

## 1. Kiến trúc cách ly

```
┌─────────────────── MÁY THẬT (host, Windows) ───────────────────┐
│  • KHÔNG bao giờ chạy gói độc                                  │
│  • KHÔNG lưu archive gói độc (tải thẳng vào VM)                │
│  • Chỉ nhận về: log trace + CSV đặc trưng (dữ liệu văn bản)    │
│                                                                 │
│   ssh/scp ──────────────┐                                      │
└─────────────────────────┼──────────────────────────────────────┘
                          │  chỉ cổng SSH, chỉ từ IP của host
        ┌─────────────────▼──────────────────┐
        │   VM-M (Ubuntu 20.04, VMware)      │
        │   chạy gói ĐỘC, user `dysec`       │
        │   ┌──────────────────────────────┐ │
        │   │ netguard (iptables)          │ │
        │   │  ✗ chặn 10/8, 172.16/12,     │ │
        │   │    192.168/16, link-local,   │ │
        │   │    CGNAT, multicast          │ │
        │   │  ✓ cho ra Internet           │ │
        │   │  ✓ cho SSH vào từ host       │ │
        │   └──────────────────────────────┘ │
        │   snapshot `clean` ─ quay về sau   │
        │   mỗi lô gói                       │
        └────────────────────────────────────┘
        ┌────────────────────────────────────┐
        │   VM-B — gói LÀNH, cấu hình y hệt  │
        └────────────────────────────────────┘
```

## 2. Các biện pháp kiểm soát và lý do

| # | Biện pháp | Chống lại mối đe doạ nào |
|---|---|---|
| K1 | Gói độc **chỉ chạy trong VM**, không bao giờ trên host | Nhiễm máy thật |
| K2 | `netguard` chặn toàn bộ **dải mạng riêng** (LAN, host, link-local, CGNAT, multicast) | Mã độc lây ngang sang máy khác trong mạng — đúng định nghĩa "cô lập" đã thống nhất với giảng viên |
| K3 | **Giữ** đường ra Internet | Nếu cắt hẳn, gói khai phụ thuộc thật sẽ cài lỗi → trace lệch hẳn so với tập huấn luyện, phá hỏng phép đo. **Đây là đánh đổi có chủ đích**, xem mục 4 |
| K4 | ⚠️ **Thiết kế ban đầu** là `dysec` chỉ được sudo đúng một lệnh đọc `iptables -S DYSEC_OUT`. **Thực tế đã triển khai khác**: `14-HUONG-DAN-DUNG-VM.md` cấp `dysec ALL=(ALL) NOPASSWD: ALL` (cần để chạy công cụ bcc và `pkill`), và `pip install` chạy dưới user `dysec`. Tức mã độc có **toàn quyền root không cần mật khẩu** trong VM và **có thể tự gỡ luật tường lửa**. Xem mục 3 | Mã độc chạy dưới quyền `dysec` tự gỡ luật tường lửa (**không được chống**) |
| K5 | Luật lưu bằng `netfilter-persistent` | Luật biến mất sau reboot / quay snapshot |
| K6 | **Snapshot `clean`** + quay lại sau mỗi lô | Mã độc để lại persistence, làm bẩn các lần đo sau |
| K7 | Archive gói độc **tải thẳng vào VM**, không đi qua host | Host quét/thực thi nhầm; cũng tránh Defender cách ly file giữa chừng |
| K8 | Chỉ copy ra host **log văn bản** | Mang payload ra ngoài vùng cách ly |
| K9 | **Không** publish lại mẫu độc ở bất kỳ đâu | Phát tán payload (vi phạm đạo đức, rubric 5) |
| K10 | Tắt clipboard chia sẻ (`open-vm-tools-desktop`) trước khi chạy mẫu thật | Kênh rò rỉ dữ liệu host↔VM |

## 3. Rủi ro còn lại — chấp nhận có ý thức

| Rủi ro | Mức | Lý do chấp nhận |
|---|---|---|
| **Mã độc gọi được ra Internet** | 🟡 trung bình | Bắt buộc để trace không bị lệch (K3). **Đã xảy ra thật: 12/135 gói kết nối tới 16 địa chỉ mà gói lành không hề chạm tới** — tức một phần mẫu đã thực sự liên lạc với hạ tầng của kẻ tấn công trong lúc đo |
| **Thoát VM (VM escape)** | 🟢 thấp | Cần lỗ hổng 0-day của hypervisor; mẫu PyPI độc phổ thông không nhắm tới |
| **Rò rỉ dữ liệu của chính VM** | 🟢 thấp | VM chỉ chứa OS sạch + archive gói, không có dữ liệu cá nhân |
| **Mã độc leo lên root, gỡ `netguard`, đi sang mạng nội bộ** | 🟠 trung bình–cao | Lỗ hổng cấu hình thật (K4): `dysec` có sudo không mật khẩu. **Hậu kiểm:** quét toàn bộ 5.650 file strace của 5 lượt chạy (Run A, Run B, phản chứng; cả gói độc lẫn lành) tìm `execve` tới `sudo`, `iptables`, `ip6tables`, `nft`, `ufw`: **0 file**. Kết quả chỉ nói không thấy bằng chứng trong phạm vi strace bắt được (cây tiến trình của `pip`), không loại trừ được tiến trình tách khỏi cây hoặc cách khác. Mọi VM đã quay về snapshot `clean`. **Cách sửa cho lần chạy sau:** tách user chạy `pip` (không sudo) khỏi user chạy công cụ đo, hoặc giới hạn sudoers đúng các lệnh bcc/`pkill` cần dùng |
| **Mẫu độc tấn công chính hạ tầng đo** | 🟡 trung bình | Vì `dysec` có sudo không mật khẩu (K4), về nguyên tắc mã độc **sửa được** log và luật; hậu kiểm không thấy dấu hiệu (mục trên); nhưng **không loại trừ** mã độc nhận ra `strace` đang attach và đổi hành vi (G3) |

## 4. Giới hạn đã biết của mô hình cách ly — phải ghi trong báo cáo

1. **Không có mạng giả lập.** Nhóm **không** dựng INetSim/FakeNet; đã quyết định bỏ thí nghiệm sandbox. Hệ quả: không so sánh được "hành vi khi có Internet thật" với "hành vi khi mạng bị giả lập" — tức **không trả lời được phần "tác động của sandbox tới quan sát"** mà `YC_R49.txt` nêu. Đây là giới hạn tự nguyện, phải nêu thẳng chứ không che.
2. **Cho ra Internet nghĩa là có đóng góp traffic thật tới hạ tầng của kẻ tấn công** (12 gói đã làm). Chấp nhận vì khối lượng rất nhỏ và một lần, nhưng về mặt đạo đức phải nêu.
3. **Cách ly ở mức mạng, không ở mức kernel.** Không dùng gVisor/Firecracker/seccomp profile riêng; nếu mẫu có khả năng thoát VMware thì mọi kiểm soát trên đều vô hiệu.
4. **Không đo được hành vi sau khi cài.** Thiết kế chỉ quan sát cửa sổ 120 giây lúc cài; mọi thứ xảy ra sau đó nằm ngoài tầm (Phần A mục 4).
