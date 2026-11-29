# Hình dùng trong slide và báo cáo

Mọi con số trên hình được đọc trực tiếp từ file trong `src/results/` (không gõ tay). Số liệu của từng hình được lưu ở [`so_lieu_cac_bieu_do.json`](so_lieu_cac_bieu_do.json).

| Thư mục | Nội dung |
|---|---|
| `so-do/` | sơ đồ: ranh giới tin cậy (s04), concept map (s05, nguồn `concept-map.mmd`), cách ly 2 OS × 2 VM (s08), quy trình thu trace (s09) |
| `bieu-do/` | biểu đồ c04–c29 (PNG 200 dpi + SVG) |
| `anh-chup-RunA/` | ảnh chụp thật trên VM Run A (danh sách cần chụp: `DANH-SACH-CHUP.md`) |

## Vẽ lại

Chạy trong `src/`. Biểu đồ và sơ đồ chính cần `runs/` (log thô, không có trong repo); bốn biểu đồ bổ sung chỉ cần `src/results/`.

```bash
cd src
python -m analysis.make_slide_charts   --out ../figures/bieu-do   # c04, c12-c19, c21, c22
python -m analysis.make_slide_diagrams --out ../figures/so-do     # s04, s05, s08, s09
python -m analysis.make_extra_charts                              # c14_thien-lech, c20, c24, c29
```
