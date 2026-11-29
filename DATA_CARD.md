# Data card - tap 270 goi moi (R49 DySec tai lap)

Sinh ngay 2026-11-22 bang `selection/make_data_card.py`.

## 1. Muc dich

Tap TEST ngoai mau (RQ3): goi nao cung KHONG nam trong 14.271 goi cua tac gia DySec. Khong dung de train. Model chi duoc train tren CSV cua tac gia.

## 2. Nguon va nhan

| Lop | Nguon | Nhan nghia la gi | License (da kiem) |
|---|---|---|---|
| doc (malicious) | `github.com/lxyeternal/pypi_malregistry`, cac file them vao tu 2024-12-01 | Nam trong registry cac goi doc da thu thap cua ASE 2023 (Guo et al.). Chu repo ghi da kiem tay de loai false positive. Nhom KHONG tu kiem lai tung goi. | GitHub API (2026-11-21) khong khai bao license. Mau doc KHONG duoc phat hanh lai; chi cong bo ten, phien ban, sha256 va log dang text. |
| lanh (benign) | `hugovk/top-pypi-packages`, top 5.000 theo luot tai | Goi pho bien tren PyPI. 'Lanh' la GIA DINH tu do pho bien, khong quet malware. | GitHub API (2026-11-21) khong khai bao license; chi dung danh sach ten, goi duoc tai tu PyPI.org. |

## 3. So luong

| Lop | chinh | du phong |
|---|---|---|
| doc | 135 | 30 |
| lanh | 135 | 30 |

Ngay them vao registry cua goi doc: 2025-05-04 .. 2026-11-11 (la ngay commit vao registry, KHONG phai ngay goi len PyPI).

## 4. Quy tac chon (xem `selection/selection_report.txt`, seed 42, co cache de chay lai ra dung danh sach)

- Loai moi ten (chuan PEP 503) nam trong Combined Dataset.xlsx hoac cot Package_Name cua CSV tac gia: overlap kiem lai = 0.
- Doc: moi 'cum ten' (cung 5 ky tu dau hoac giong >= 80%) lay 1 goi; bo cum trung ho goi doc trong tap train.
- Lanh: phai co sdist va co wheel `py3-none-any` (thuan Python).

## 5. Schema

- `selection.csv`: label, role, name, version, source, registry_path_or_rank, date, note.
- `manifest.csv` (moi lan trace): package, class, source, sha256, attempt, status, pip_exit_code, duration_s, vm, os_release, kernel, python, pip, setuptools, install_mode, bcc, strace, timestamp.
- 36 feature theo `04-BANG-36-FEATURE.md`; feature tinh `s_*`/the `t_*` theo `extractor/static_scan.py`.

## 6. Chia tap

Khong chia: 270 goi la tap test. Phan tich phu dung CV lap lai trong tap nay (`analysis/baselines_cv.py`), khong cung giao thuc voi RQ3.

## 7. Cau hinh thu thap thuc te (tu manifest)

- So goi da trace: 270
- Ket cuc cai dat: {'failed': 45, 'success': 214, 'timeout': 11}
- OS: {'Ubuntu 20.04.6 LTS': 270}
- Python: {'Python 3.8.10': 270}
- install_mode (cach cai - xem giai thich muc 8): {'local_archive': 110, 'local_archive_iso': 25, 'by_name': 85, 'sdist_main_iso': 21, 'sdist_main': 29}

## 8. Han che da biet

- Nhan lanh la gia dinh; nhan doc dua vao registry, chua kiem lai tung goi.
- Cua so quan sat co dinh 120 s: hanh vi tri hoan hoac chi xuat hien sau cai dat co the bi bo sot.
- Goi lanh KHONG ep ca loat cai tu sdist: chia theo ty le thuc do duoc tu 100 log cua tac gia (~37% sdist). `by_name` = cai binh thuong theo ten (uu tien wheel neu PyPI co); `sdist_main` = ep build tu sdist CHO GOI CHINH bang `--no-binary <ten-goi>`, phu thuoc van duoc phep tai wheel. Hau to `_iso` = lan cai dau that bai do thieu build backend, da thu lai voi build isolation (`RETRY_ISOLATION`, xem `trace/run_remote.sh`); dong trong manifest la lan thu cuoi.
- Goi doc thuoc nhieu ho nhung 'ho' o day chi la cum ten xap xi, khong co nhan ho that.
- 13/135 goi doc (9,6%) mang dau hieu la PoC dependency-confusion/CTF cua nha nghien cuu bao mat, khong phai ma doc nham vao nan nhan that - van giu nguyen nhan vi hanh vi quan sat duoc giong het (xem `16-CONCEPT-MAP-VA-NHAN.md` muc 2.3).

## 9. An toan va phap ly

- Goi doc chi tai va chay TRONG VM-M cach ly (netguard chan LAN/host, giu Internet de tai dependency), khong bao gio tren may that.
- Archive doc khong roi VM; sha256 duoc kiem truoc khi chay. Ra khoi VM chi co log text.
- Khong dua mau doc len noi cong khai. Repo/bao cao chi chua ten goi, sha256 va log text.

## 10. Tai lap (R5 - them tay, khong tu sinh tu manifest)

Chay lai NGUYEN TRANG (khong doi gi) 10 goi doc + 10 goi lanh da `success` cua Run B, tren CUNG VM,
cung snapshot sach, chi doi thu muc luu (`runs/runB2_malicious`, `runs/runB2_benign`). Ket qua:

- So du doan LAT nhan giua 2 lan chay: 0/20
- Lech `proba_malicious` giua 2 lan: trung vi 0,24%, toi da 2,68%
- `Direct_Dependency_Count` on dinh tuyet doi (0% lech); `Local_Port_Access` lech nhieu nhat (17,1%,
  da biet truoc - cong noi bo do OS cap phat, khong on dinh giua cac lan chay)

Day la duong nen nhieu dung de doi chieu moi so sanh khac (Run A vs Run B, thi nghiem phan chung o
`17-THREAT-MODEL.md` Phan A muc 6): chenh lech nao vuot xa muc nay moi duoc coi la hieu ung that.
