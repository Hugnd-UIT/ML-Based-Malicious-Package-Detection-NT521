# Phan tich Run A (Ubuntu 24.04 / Python 3.12, E0-clean GB) (N = 270: 135 doc, 135 lanh)

Goi doc = lop duong. CI: Wilson 95% (recall, FPR) va bootstrap 2000 lan, seed 42 (cac so con lai).

## 1. Ket qua chung

| | TP | FN | FP | TN |
|---|---|---|---|---|
| so goi | 90 | 45 | 0 | 135 |

| metric | gia tri | CI 95% |
|---|---|---|
| Recall | 66.7% | 58.4% - 74.1% |
| FPR | 0.0% | 0.0% - 2.8% |
| Precision | 100.0% | 100.0% - 100.0% |
| F1 | 80.0% | 73.7% - 85.6% |
| Accuracy | 83.3% | 78.9% - 87.8% |

## 2. Phan tang (chi doc kem N, tang < 10 goi chua du tin cay)

| tang | gia tri | N doc | recall | N lanh | FPR |
|---|---|---|---|---|---|
| t_typosquat | 0 | 130 | 66.2% (57.7%-73.7%) | 121 | 0.0% (0.0%-3.1%) |
| t_typosquat | 1 | 5 | 80.0% (37.6%-96.4%) | 14 | 0.0% (0.0%-21.5%) |
| t_combosquat | 0 | 128 | 65.6% (57.0%-73.3%) | 89 | 0.0% (0.0%-4.1%) |
| t_combosquat | 1 | 7 | 85.7% (48.7%-97.4%) | 46 | 0.0% (0.0%-7.7%) |
| t_install_hook | 0 | 84 | 61.9% (51.2%-71.6%) | 122 | 0.0% (0.0%-3.1%) |
| t_install_hook | 1 | 51 | 74.5% (61.1%-84.5%) | 12 | 0.0% (0.0%-24.3%) |
| t_import_time_code | 0 | 107 | 61.7% (52.2%-70.3%) | 123 | 0.0% (0.0%-3.0%) |
| t_import_time_code | 1 | 28 | 85.7% (68.5%-94.3%) | 11 | 0.0% (0.0%-25.9%) |
| b_install_outcome | not_success | 19 | 73.7% (51.2%-88.2%) | 14 | 0.0% (0.0%-21.5%) |
| b_install_outcome | success | 116 | 65.5% (56.5%-73.5%) | 121 | 0.0% (0.0%-3.1%) |
| b_install_status | build_failed | 12 | 83.3% (55.2%-95.3%) | 1 | 0.0% (0.0%-79.3%) |
| b_install_status | missing_setup | 3 | 100.0% (43.8%-100.0%) | 0 | - |
| b_install_status | no_distribution | 2 | 0.0% (0.0%-65.8%) | 0 | - |
| b_install_status | success | 116 | 65.5% (56.5%-73.5%) | 121 | 0.0% (0.0%-3.1%) |
| b_install_status | unknown | 2 | 50.0% (9.5%-90.5%) | 13 | 0.0% (0.0%-22.8%) |
| b_net | 0 | 44 | 100.0% (92.0%-100.0%) | 0 | - |
| b_net | 1 | 91 | 50.5% (40.5%-60.6%) | 135 | 0.0% (0.0%-2.8%) |
| b_deps | 0 | 90 | 100.0% (95.9%-100.0%) | 0 | - |
| b_deps | 1 | 45 | 0.0% (0.0%-7.9%) | 135 | 0.0% (0.0%-2.8%) |
| b_file_access | cao | 58 | 81.0% (69.1%-89.1%) | 32 | 0.0% (0.0%-10.7%) |
| b_file_access | thap | 41 | 53.7% (38.7%-67.9%) | 49 | 0.0% (0.0%-7.3%) |
| b_file_access | vua | 36 | 58.3% (42.2%-72.9%) | 54 | 0.0% (0.0%-6.6%) |

## 3. Phan loai loi (tu dong, can doc tay xac nhan)

- FN-E co dependency that -> duong tat 'co dependency => lanh' cua model: 40
- FN-A cai dat khong thanh cong -> trace khong co hanh vi cai dat: 5

Chi tiet tung goi: `errors.csv`. Day la phan loai tu dong. Neu co goi roi vao FN-B/C/D (theo install hook tinh) thi phai doc tay log truoc khi dien giai: do khong phai bang chung rang payload khong kich hoat luc cai.

## 4. Latency va chi phi

```
{
  "t_extract_ms": {
    "n": 274,
    "mean": 696.0281021897811,
    "median": 220.75,
    "p95": 2850.8699999999917,
    "max": 14342.1
  },
  "t_predict_ms": {
    "n": 274,
    "mean": 10.37846715328467,
    "median": 8.350000000000001,
    "p95": 19.234999999999996,
    "max": 46.3
  },
  "thu_trace": {
    "goi": 270,
    "tong_gio_VM": 9.080277777777777,
    "trung_binh_giay_moi_goi": 121.07037037037037,
    "so_lan_thu_lai": 1
  }
}
```
