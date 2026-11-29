"""Sinh DATA_CARD.md cho 270 goi moi (rubric 3: provenance, schema, nhan, license, an toan).

So lieu dem lay tu selection.csv (va manifest.csv neu co). Phan khong the tu sinh duoc
(license, xac nhan nhan) duoc ghi dung nhu da kiem, khong bia.
Chay:
    python -m selection.make_data_card --selection selection/selection.csv \
        --manifests ../runs/runA_malicious/manifest.csv ../runs/runA_benign/manifest.csv \
        --out ../DATA_CARD.md
"""

import argparse
import csv
from collections import Counter
from datetime import date
from pathlib import Path


def read_rows(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selection", required=True)
    ap.add_argument("--manifests", nargs="*", default=[])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    sel = read_rows(args.selection)
    cnt = Counter((r["label"], r["role"]) for r in sel)
    mal_dates = sorted(r["date"] for r in sel if r["label"] == "malicious" and r["date"])
    man = []
    for p in args.manifests:
        if Path(p).exists():
            last = {}
            for r in read_rows(p):
                last[r["package"]] = r
            man += list(last.values())

    L = [f"# Data card - tap 270 goi moi (R49 DySec tai lap)", "",
         f"Sinh ngay {date.today().isoformat()} bang `selection/make_data_card.py`.", "",
         "## 1. Muc dich", "",
         "Tap TEST ngoai mau (RQ3): goi nao cung KHONG nam trong 14.271 goi cua tac gia DySec. "
         "Khong dung de train. Model chi duoc train tren CSV cua tac gia.", "",
         "## 2. Nguon va nhan", "",
         "| Lop | Nguon | Nhan nghia la gi | License (da kiem) |", "|---|---|---|---|",
         "| doc (malicious) | `github.com/lxyeternal/pypi_malregistry`, cac file them vao tu 2024-12-01 | "
         "Nam trong registry cac goi doc da thu thap cua ASE 2023 (Guo et al.). Chu repo ghi da kiem tay de loai "
         "false positive. Nhom KHONG tu kiem lai tung goi. | GitHub API (2026-11-21) khong khai bao license. "
         "Mau doc KHONG duoc phat hanh lai; chi cong bo ten, phien ban, sha256 va log dang text. |",
         "| lanh (benign) | `hugovk/top-pypi-packages`, top 5.000 theo luot tai | Goi pho bien tren PyPI. "
         "'Lanh' la GIA DINH tu do pho bien, khong quet malware. | GitHub API (2026-11-21) khong khai bao license; "
         "chi dung danh sach ten, goi duoc tai tu PyPI.org. |", ""]
    L += ["## 3. So luong", "", "| Lop | chinh | du phong |", "|---|---|---|",
          f"| doc | {cnt[('malicious','main')]} | {cnt[('malicious','reserve')]} |",
          f"| lanh | {cnt[('benign','main')]} | {cnt[('benign','reserve')]} |", ""]
    if mal_dates:
        L += [f"Ngay them vao registry cua goi doc: {mal_dates[0]} .. {mal_dates[-1]} "
              "(la ngay commit vao registry, KHONG phai ngay goi len PyPI).", ""]
    L += ["## 4. Quy tac chon (xem `selection/selection_report.txt`, seed 42, co cache de chay lai ra dung danh sach)", "",
          "- Loai moi ten (chuan PEP 503) nam trong Combined Dataset.xlsx hoac cot Package_Name cua CSV tac gia: "
          "overlap kiem lai = 0.",
          "- Doc: moi 'cum ten' (cung 5 ky tu dau hoac giong >= 80%) lay 1 goi; bo cum trung ho goi doc trong tap train.",
          "- Lanh: phai co sdist va co wheel `py3-none-any` (thuan Python).", "",
          "## 5. Schema", "",
          "- `selection.csv`: label, role, name, version, source, registry_path_or_rank, date, note.",
          "- `manifest.csv` (moi lan trace): package, class, source, sha256, attempt, status, pip_exit_code, duration_s, "
          "vm, os_release, kernel, python, pip, setuptools, install_mode, bcc, strace, timestamp.",
          "- 36 feature theo `04-BANG-36-FEATURE.md`; feature tinh `s_*`/the `t_*` theo `extractor/static_scan.py`.", "",
          "## 6. Chia tap", "",
          "Khong chia: 270 goi la tap test. Phan tich phu dung CV lap lai trong tap nay (`analysis/baselines_cv.py`), "
          "khong cung giao thuc voi RQ3.", ""]
    if man:
        st = Counter(r.get("status", "") for r in man)
        osr = Counter(r.get("os_release", "") for r in man)
        py = Counter(r.get("python", "") for r in man)
        im = Counter(r.get("install_mode", "") for r in man)
        L += ["## 7. Cau hinh thu thap thuc te (tu manifest)", "",
              f"- So goi da trace: {len(man)}", f"- Ket cuc cai dat: {dict(st)}",
              f"- OS: {dict(osr)}", f"- Python: {dict(py)}",
              f"- install_mode (cach cai - xem giai thich muc 8): {dict(im)}", ""]
    L += ["## 8. Han che da biet", "",
          "- Nhan lanh la gia dinh; nhan doc dua vao registry, chua kiem lai tung goi.",
          "- Cua so quan sat co dinh 120 s: hanh vi tri hoan hoac chi xuat hien sau cai dat co the bi bo sot.",
          "- Goi lanh KHONG ep ca loat cai tu sdist: chia theo ty le thuc do duoc tu 100 log cua tac gia "
          "(~37% sdist). `by_name` = cai binh thuong theo ten (uu tien wheel neu PyPI co); `sdist_main` = "
          "ep build tu sdist CHO GOI CHINH bang `--no-binary <ten-goi>`, phu thuoc van duoc phep tai wheel. "
          "Hau to `_iso` = lan cai dau that bai do thieu build backend, da thu lai voi build isolation "
          "(`RETRY_ISOLATION`, xem `trace/run_remote.sh`); dong trong manifest la lan thu cuoi.",
          "- Goi doc thuoc nhieu ho nhung 'ho' o day chi la cum ten xap xi, khong co nhan ho that.",
          "- 13/135 goi doc (9,6%) mang dau hieu la PoC dependency-confusion/CTF cua nha nghien cuu bao mat, "
          "khong phai ma doc nham vao nan nhan that - van giu nguyen nhan vi hanh vi quan sat duoc giong het "
          "(xem `16-CONCEPT-MAP-VA-NHAN.md` muc 2.3).", "",
          "## 9. An toan va phap ly", "",
          "- Goi doc chi tai va chay TRONG VM-M cach ly (netguard chan LAN/host, giu Internet de tai dependency), "
          "khong bao gio tren may that.",
          "- Archive doc khong roi VM; sha256 duoc kiem truoc khi chay. Ra khoi VM chi co log text.",
          "- Khong dua mau doc len noi cong khai. Repo/bao cao chi chua ten goi, sha256 va log text.", ""]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(L), encoding="utf-8")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
