"""Chon 270 goi MOI cho RQ3 (05 muc 6 buoc S0/S1; 09 muc 1.1; H2/H7 trong 11-KE-HOACH-CHAY.md).

Chay tren HOST, chi tai DANH SACH (ten, duong dan, metadata). KHONG tai archive doc ve
host - archive doc duoc tai trong VM-M bang trace/download_selection.sh.

S0  Danh sach loai tru = ten goi cua tac gia, chuan hoa PEP 503:
      - Combined Dataset.xlsx (cot Malicious/Benign Package Name)
      - Package_Name trong QUT-DV25_SysCall_Traces.csv (bo hau to -<ver>.tar.gz)
S1  DOC : file .tar.gz THEM VAO lxyeternal/pypi_malregistry tu --since (mac dinh
          2024-12-01, moc du lieu tac gia theo 05 muc 6), ten khong nam trong S0.
          Da dang ho: moi "cum ten" lay toi da 1 goi (cum = cung 5 ky tu dau, hoac
          SequenceMatcher >= 0.8), va bo goi cung cum voi goi doc trong tap train.
    LANH: top tai nhieu tren PyPI (hugovk/top-pypi-packages, du lieu pypistats/BigQuery),
          ten khong nam trong S0 va khong nam trong registry doc, ban moi nhat CO sdist.
Moi lop chon --n chinh + --reserve du phong (dung khi goi chinh fail ha tang).

Dung:
    python selection/select_new_packages.py            # mac dinh 135 + 30 moi lop
    GITHUB_TOKEN=... python selection/select_new_packages.py   # neu bi gioi han 60 lan/gio

Ket qua (thu muc selection/):
    selection.csv                 tat ca goi da chon (ca reserve) + nguon + ngay
    malicious_download_list.csv   dua vao VM-M cho download_selection.sh
    work_queue_benign.csv         queue cho run_remote.sh (goi chinh)
    work_queue_benign_reserve.csv
    selection_report.txt          so lieu + kiem giao voi S0 = 0
"""

import argparse
import csv
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent.parent                       # TaiLapDySec
XLSX = PROJECT / "DySec" / "DySec_Phase (i) Data Collection and Validation" / \
    "4. DySec_Combined Dataset" / "Combined Dataset.xlsx"
SYSCALL_CSV = PROJECT / "QUT-DV25_Processed_Datasets" / "QUT-DV25_SysCall_Traces" / \
    "QUT-DV25_SysCall_Traces.csv"

REPO = "lxyeternal/pypi_malregistry"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO}/main"
TOP_URL = "https://hugovk.github.io/top-pypi-packages/top-pypi-packages.min.json"
UA = "dysec-reproduction-selector"


def norm(name: str) -> str:
    """PEP 503."""
    return re.sub(r"[-_.]+", "-", str(name)).lower().strip()


def strip_archive(pkg: str) -> str:
    """'aiohttpp-0.1.tar.gz' -> 'aiohttpp'; ten khong co phien ban giu nguyen."""
    s = re.sub(r"\.(tar\.gz|zip|whl|tgz)$", "", str(pkg))
    m = re.match(r"^(.*?)-\d[^-]*$", s)
    return m.group(1) if m else s


def stem(n: str) -> str:
    return re.sub(r"[^a-z0-9]", "", n)[:5]


# ---------------------------------------------------------------- tai co cache
class Fetcher:
    def __init__(self, cache: Path, offline: bool):
        self.cache, self.offline = cache, offline
        cache.mkdir(parents=True, exist_ok=True)
        self.calls = 0

    def json(self, url: str, key: str, github: bool = False):
        f = self.cache / f"{key}.json"
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))
        if self.offline:
            raise SystemExit(f"[offline] thieu cache {f.name}")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        if github and os.environ.get("GITHUB_TOKEN"):
            req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.loads(r.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    data = None
                    break
                if e.code in (403, 429) and github:
                    raise SystemExit("[DUNG] GitHub gioi han luot goi. Dat GITHUB_TOKEN hoac doi 1 gio "
                                     "(cache da luu, chay lai se tiep tuc).")
                if attempt == 2:
                    raise
                time.sleep(3)
        self.calls += 1
        f.write_text(json.dumps(data), encoding="utf-8")
        return data


# ---------------------------------------------------------------- S0
def load_exclusion():
    import pandas as pd          # chi can o host
    x = pd.read_excel(XLSX)
    mal = {norm(v) for v in x["Malicious Package Name"].dropna()}
    ben = {norm(v) for v in x["Benign Package Name"].dropna()}
    csv_names = pd.read_csv(SYSCALL_CSV, usecols=["Package_Name"])["Package_Name"].dropna()
    for v in csv_names:
        s = str(v)
        (mal if s.endswith(".tar.gz") else ben).add(norm(strip_archive(s)))
    return mal, ben


# ---------------------------------------------------------------- S1 doc
def registry_added_since(fx: Fetcher, since: str):
    commits, page = [], 1
    while True:
        c = fx.json(f"https://api.github.com/repos/{REPO}/commits?since={since}T00:00:00Z"
                    f"&per_page=100&page={page}", f"commits_{since}_p{page}", github=True)
        commits += c or []
        if not c or len(c) < 100:
            break
        page += 1
    added = {}                                   # path -> ngay
    for cm in commits:
        sha, date = cm["sha"], cm["commit"]["author"]["date"][:10]
        page = 1
        while True:
            d = fx.json(f"https://api.github.com/repos/{REPO}/commits/{sha}?per_page=300&page={page}",
                        f"commit_{sha}_p{page}", github=True)
            files = (d or {}).get("files", [])
            for fobj in files:
                p = fobj["filename"]
                if fobj["status"] == "added" and p.endswith(".tar.gz") and p.count("/") == 2:
                    added[p] = min(date, added.get(p, date))
            if len(files) < 300:
                break
            page += 1
    return added, len(commits)


def registry_all(fx: Fetcher):
    t = fx.json(f"https://api.github.com/repos/{REPO}/git/trees/main?recursive=1", "registry_tree", github=True)
    if t.get("truncated"):
        print("[canh bao] cay registry bi cat, danh sach co the thieu")
    return [e["path"] for e in t["tree"]
            if e["type"] == "blob" and e["path"].count("/") == 2 and e["path"].endswith(".tar.gz")]


def pick_diverse(cands, k, rng, train_stems, train_names_sample):
    """cands: list (name, path, date). Moi cum ten 1 goi; bo cum trung tap train."""
    rng.shuffle(cands)
    chosen, skipped_train, skipped_family = [], 0, 0
    for name, path, date in cands:
        n = norm(name)
        if len(stem(n)) >= 5 and stem(n) in train_stems:
            skipped_train += 1
            continue
        if any(stem(n) == stem(norm(c[0])) or SequenceMatcher(None, n, norm(c[0])).ratio() >= 0.8
               for c in chosen):
            skipped_family += 1
            continue
        chosen.append((name, path, date))
        if len(chosen) >= k:
            break
    return chosen, skipped_train, skipped_family


# ---------------------------------------------------------------- S1 lanh
def pick_benign(fx: Fetcher, exclude: set, k: int, top_n: int, rng, pure_only: bool):
    top = fx.json(TOP_URL, "top_pypi_packages")
    rows = top["rows"][:top_n]
    order = list(range(len(rows)))
    rng.shuffle(order)
    chosen, no_sdist, excluded, not_pure = [], 0, 0, 0
    for i in order:
        name = rows[i]["project"]
        if norm(name) in exclude:
            excluded += 1
            continue
        meta = fx.json(f"https://pypi.org/pypi/{name}/json", f"pypi_{norm(name)}")
        if not meta:
            continue
        sd = [u for u in meta.get("urls", []) if u.get("packagetype") == "sdist"]
        if not sd:
            no_sdist += 1
            continue
        # Thuan Python = ban moi nhat co wheel py3-none-any (hoac py2.py3-none-any).
        # Goi co extension C/Rust build tu sdist duoi --no-binary :all: gan nhu chac
        # fail/qua 110 s (vd polars can Rust) - loi do moi truong build, khong phai hanh vi goi.
        pure = any(u.get("packagetype") == "bdist_wheel" and u.get("filename", "").endswith("-none-any.whl")
                   for u in meta.get("urls", []))
        if pure_only and not pure:
            not_pure += 1
            continue
        chosen.append({"name": name, "version": meta["info"]["version"], "rank": i + 1,
                       "upload": sd[0].get("upload_time", "")[:10],
                       "requires_python": meta["info"].get("requires_python") or "",
                       "pure": pure})
        if len(chosen) >= k:
            break
    return chosen, no_sdist, excluded, not_pure, top.get("last_update", "")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=135)
    ap.add_argument("--reserve", type=int, default=30)
    ap.add_argument("--since", default="2024-12-01")
    ap.add_argument("--top-n", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--offline", action="store_true", help="chi dung cache, khong goi mang")
    ap.add_argument("--allow-train-family", action="store_true",
                    help="khong bo goi doc cung cum ten voi goi doc trong tap train")
    ap.add_argument("--allow-compiled", action="store_true",
                    help="nhan ca goi lanh co extension C/Rust (mac dinh chi lay goi thuan Python)")
    args = ap.parse_args()

    fx = Fetcher(HERE / "cache", args.offline)
    rng = random.Random(args.seed)
    k = args.n + args.reserve
    report = []
    log = lambda s: (print(s), report.append(s))   # noqa: E731

    mal_ex, ben_ex = load_exclusion()
    exclude = mal_ex | ben_ex
    log(f"S0 loai tru: {len(mal_ex)} ten doc + {len(ben_ex)} ten lanh cua tac gia (PEP 503) = {len(exclude)}")

    added, n_commits = registry_added_since(fx, args.since)
    all_paths = registry_all(fx)
    registry_names = {norm(p.split("/")[0]) for p in all_paths}
    log(f"Registry: {len(all_paths)} file .tar.gz, {len(registry_names)} ten; "
        f"{n_commits} commit tu {args.since}, them {len(added)} file .tar.gz")

    by_name = {}
    for p, date in sorted(added.items()):
        name = p.split("/")[0]
        if norm(name) in exclude:
            continue
        by_name.setdefault(norm(name), (name, p, date))   # 1 phien ban / ten (path nho nhat)
    cands = list(by_name.values())
    log(f"DOC ung vien moi (them tu {args.since}, khong trung S0): {len(cands)} ten")

    train_stems = set() if args.allow_train_family else {stem(n) for n in mal_ex if len(stem(n)) >= 5}
    mal, sk_train, sk_fam = pick_diverse(cands, k, rng, train_stems, None)
    log(f"DOC chon {len(mal)} (bo {sk_train} cung cum voi tap train, {sk_fam} trung cum da chon)")
    if len(mal) < k:
        log(f"[canh bao] chi du {len(mal)}/{k} goi doc moi da dang - can noi --since hoac --allow-train-family")

    ben, no_sdist, ben_excl, not_pure, top_date = pick_benign(
        fx, exclude | registry_names, k, args.top_n, rng, not args.allow_compiled)
    log(f"LANH chon {len(ben)} tu top {args.top_n} (cap nhat {top_date}); "
        f"bo {ben_excl} ten trung S0/registry, {no_sdist} goi khong co sdist, "
        f"{not_pure} goi khong thuan Python" + (" (da tat loc)" if args.allow_compiled else ""))
    log("  Luu y: dependency cua goi lanh van co the can build C (vd goi phu thuoc numpy) - "
        "ty le fail/timeout phai do o pilot va ghi bao cao (09 muc 2.3).")

    # H7: kiem giao voi S0
    inter_mal = [m[0] for m in mal if norm(m[0]) in exclude]
    inter_ben = [b["name"] for b in ben if norm(b["name"]) in exclude]
    inter_cross = {norm(m[0]) for m in mal} & {norm(b["name"]) for b in ben}
    log(f"KIEM GIAO: doc^S0={len(inter_mal)}  lanh^S0={len(inter_ben)}  doc^lanh={len(inter_cross)}")
    if inter_mal or inter_ben or inter_cross:
        sys.exit("[DUNG] co giao voi danh sach loai tru")

    # ---- ghi file
    with open(HERE / "selection.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label", "role", "name", "version", "source", "registry_path_or_rank", "date", "note"])
        for i, (name, path, date) in enumerate(mal):
            w.writerow(["malicious", "main" if i < args.n else "reserve", name, path.split("/")[1],
                        "pypi_malregistry", path, date, "ngay = ngay commit them vao registry"])
        for i, b in enumerate(ben):
            w.writerow(["benign", "main" if i < args.n else "reserve", b["name"], b["version"],
                        "pypi_top", b["rank"], b["upload"],
                        f"requires_python={b['requires_python']};pure_python={b['pure']}"])

    with open(HERE / "malicious_download_list.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["role", "name", "version", "registry_path"])
        for i, (name, path, _) in enumerate(mal):
            w.writerow(["main" if i < args.n else "reserve", name, path.split("/")[1], path])

    for fname, part in (("work_queue_benign.csv", ben[:args.n]), ("work_queue_benign_reserve.csv", ben[args.n:])):
        with open(HERE / fname, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["package", "archive_path", "class", "source", "sha256"])
            for b in part:
                w.writerow([b["name"], "", "benign", "pypi_top", ""])

    log(f"Goi mang moi trong lan chay nay: {fx.calls} (con lai lay tu cache {HERE / 'cache'})")
    (HERE / "selection_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Da ghi: {HERE}")


if __name__ == "__main__":
    main()
