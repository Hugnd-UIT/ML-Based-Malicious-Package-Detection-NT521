# Demo: cùng một gói độc, hai bản

Gói `pyrogrom-0.3.tar.gz` (gói độc, đã bị gỡ khỏi PyPI). Bản gốc không có dependency. Bản phản chứng chỉ thêm `install_requires=["requests","aiohttp"]`, payload giữ nguyên.

| Bản | Direct_Dependency_Count | Total_System_Calls | Xác suất độc (DySec, GB) | Nhãn |
|---|---|---|---|---|
| gốc | 0 | 825 | 0,9864 | ĐỘC |
| thêm 2 dependency | 2 | 28.285 | 0,0038 | LÀNH |

Kết quả chạy mẫu đầy đủ: [`demo-output.txt`](demo-output.txt).

## Chạy lại

Demo **chỉ đọc log văn bản** (strace, opensnoop, filetop, tcpstates, log pip) rồi trích 36 đặc trưng và chấm điểm. Nó không chạy mã của gói.

```bash
pip install -r demo/requirements-demo.txt      # scikit-learn PHAI la 1.3.2 de tai duoc mo hinh
cd src
python demo.py --orig <thu-muc-log-ban-goc> --cf <thu-muc-log-ban-phan-chung>
```

Mặc định `demo.py` tìm log ở `demo/log-demo/` hoặc `runs/runB_malicious/out` và `runs/runB_cf_malicious/out`.

**Log thô không có trong repo.** Đây là log thu được khi cài một gói độc thật trong VM cách ly. Theo yêu cầu an toàn của đề (không phát tán mẫu nguy hiểm), nhóm không đưa log này lên nơi công khai. Muốn chạy lại thì liên hệ nhóm, hoặc tự thu trace theo [`docs/4-van-hanh/14-HUONG-DAN-DUNG-VM.md`](../docs/4-van-hanh/14-HUONG-DAN-DUNG-VM.md) và [`src/trace/README.md`](../src/trace/README.md).
