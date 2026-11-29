# Phan tich Run B (Ubuntu 20.04 / Python 3.8, E0-clean GB) (N = 270: 135 doc, 135 lanh)

Goi doc = lop duong. CI: Wilson 95% (recall, FPR) va bootstrap 2000 lan, seed 42 (cac so con lai).

## 1. Ket qua chung

| | TP | FN | FP | TN |
|---|---|---|---|---|
| so goi | 94 | 41 | 1 | 134 |

| metric | gia tri | CI 95% |
|---|---|---|
| Recall | 69.6% | 61.4% - 76.8% |
| FPR | 0.7% | 0.1% - 4.1% |
| Precision | 98.9% | 96.6% - 100.0% |
| F1 | 81.7% | 75.9% - 86.8% |
| Accuracy | 84.4% | 80.0% - 88.5% |

## 2. Phan tang (chi doc kem N, tang < 10 goi chua du tin cay)

| tang | gia tri | N doc | recall | N lanh | FPR |
|---|---|---|---|---|---|
| t_typosquat | 0 | 130 | 69.2% (60.8%-76.5%) | 121 | 0.8% (0.1%-4.5%) |
| t_typosquat | 1 | 5 | 80.0% (37.6%-96.4%) | 14 | 0.0% (0.0%-21.5%) |
| t_combosquat | 0 | 128 | 68.8% (60.3%-76.1%) | 89 | 0.0% (0.0%-4.1%) |
| t_combosquat | 1 | 7 | 85.7% (48.7%-97.4%) | 46 | 2.2% (0.4%-11.3%) |
| t_install_hook | 0 | 84 | 66.7% (56.1%-75.8%) | 122 | 0.8% (0.1%-4.5%) |
| t_install_hook | 1 | 51 | 74.5% (61.1%-84.5%) | 12 | 0.0% (0.0%-24.3%) |
| t_import_time_code | 0 | 107 | 65.4% (56.0%-73.8%) | 123 | 0.8% (0.1%-4.5%) |
| t_import_time_code | 1 | 28 | 85.7% (68.5%-94.3%) | 11 | 0.0% (0.0%-25.9%) |
| b_install_outcome | not_success | 37 | 67.6% (51.5%-80.4%) | 19 | 5.3% (0.9%-24.6%) |
| b_install_outcome | success | 98 | 70.4% (60.7%-78.5%) | 116 | 0.0% (0.0%-3.2%) |
| b_install_status | build_failed | 19 | 84.2% (62.4%-94.5%) | 3 | 0.0% (0.0%-56.2%) |
| b_install_status | missing_setup | 3 | 100.0% (43.8%-100.0%) | 0 | - |
| b_install_status | no_distribution | 4 | 0.0% (0.0%-49.0%) | 7 | 14.3% (2.6%-51.3%) |
| b_install_status | success | 98 | 70.4% (60.7%-78.5%) | 116 | 0.0% (0.0%-3.2%) |
| b_install_status | unknown | 11 | 54.5% (28.0%-78.7%) | 9 | 0.0% (0.0%-29.9%) |
| b_net | 1 | 135 | 69.6% (61.4%-76.8%) | 135 | 0.7% (0.1%-4.1%) |
| b_deps | 0 | 96 | 97.9% (92.7%-99.4%) | 7 | 14.3% (2.6%-51.3%) |
| b_deps | 1 | 39 | 0.0% (0.0%-9.0%) | 128 | 0.0% (0.0%-2.9%) |
| b_file_access | cao | 46 | 60.9% (46.5%-73.6%) | 44 | 0.0% (0.0%-8.0%) |
| b_file_access | thap | 29 | 72.4% (54.3%-85.3%) | 61 | 1.6% (0.3%-8.7%) |
| b_file_access | vua | 60 | 75.0% (62.8%-84.2%) | 30 | 0.0% (0.0%-11.4%) |

## 3. Phan loai loi (tu dong, can doc tay xac nhan)

- FN-E co dependency that -> duong tat 'co dependency => lanh' cua model: 29
- FN-A cai dat khong thanh cong -> trace khong co hanh vi cai dat: 12
- FP-B cai that bai/timeout, log bat thuong: 1

Chi tiet tung goi: `errors.csv`. Day la phan loai tu dong. Neu co goi roi vao FN-B/C/D (theo install hook tinh) thi phai doc tay log truoc khi dien giai: do khong phai bang chung rang payload khong kich hoat luc cai.

## 4. Latency va chi phi

```
{
  "t_extract_ms": {
    "n": 270,
    "mean": 513.9729629629629,
    "median": 74.6,
    "p95": 2260.0499999999965,
    "max": 14248.3
  },
  "t_predict_ms": {
    "n": 270,
    "mean": 11.235555555555557,
    "median": 8.3,
    "p95": 27.854999999999997,
    "max": 38.3
  },
  "thu_trace": {
    "goi": 270,
    "tong_gio_VM": 10.176944444444445,
    "trung_binh_giay_moi_goi": 135.6925925925926,
    "so_lan_thu_lai": 1
  }
}
```
