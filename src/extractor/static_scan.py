#!/usr/bin/env python3
"""Quet TINH 1 archive goi (khong chay, khong giai nen ra dia) - YC_R49: "doi chieu phan
tich dong voi metadata/static baseline" va "benign co install hook".

Chi dung stdlib. Chay duoc nhu script (khong import tuong doi) de dat trong VM-M:
    python3 ~/analysis/extractor/static_scan.py --archives-dir ~/analysis/archives \
        --queue ~/analysis/work_queue_malicious.csv --out ~/analysis/static_malicious.csv
Tren host (chi cho goi LANH, tai sdist tu PyPI roi quet):
    python -m extractor.static_scan --fetch-benign selection/work_queue_benign.csv \
        --out ../runs/static_benign.csv

AN TOAN: chi doc noi dung file trong tar/zip bang tarfile/zipfile (khong extract, khong
exec/import). Bo qua thanh vien khong phai file thuong, lon > 2 MB, qua 3000 thanh vien.
Goi doc KHONG BAO GIO duoc tai ve host: o host chi dung --fetch-benign.

Cot dau ra (package = ten thu muc out/<pkg>, giong manifest):
  s_* la dem/co (0/1), t_* la the (tag) dung cho phan tang va phan tich loi.
"""

import argparse
import csv
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path

MAX_MEMBERS = 3000
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_PY_READ = 400

PATTERNS = {
    "s_net":       r"\b(urllib|urlopen|requests\.|http\.client|socket\.|httpx|aiohttp|ftplib|smtplib|paramiko|telnetlib)",
    "s_exec":      r"\b(exec|eval|compile)\s*\(|__import__\s*\(|importlib\.import_module",
    "s_subproc":   r"\b(os\.system|os\.popen|subprocess\.|pty\.spawn|commands\.getoutput)",
    "s_obfusc":    r"\b(b64decode|base64\.|marshal\.loads|zlib\.decompress|codecs\.decode|bytes\.fromhex|binascii\.)",
    "s_cred":      r"(\.ssh|\.aws|id_rsa|\.npmrc|\.pypirc|credentials|os\.environ|getpass|keyring|Login Data|wallet|discord|telegram)",
    "s_persist":   r"(crontab|systemd|\.bashrc|\.profile|autostart|schtasks|CurrentVersion\\Run|startup)",
}
PATTERNS = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}
URL_RE = re.compile(r"https?://[^\s'\"<>)]+", re.I)
IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
HOOK_CLASS_RE = re.compile(
    r"class\s+\w+\s*\(\s*(?:\w+\.)*(install|develop|egg_info|build_py|build_ext|bdist_wheel|sdist|build)\b")
CMDCLASS_RE = re.compile(r"cmdclass")


def _iter_members(path: Path):
    """Sinh (ten, bytes) cho cac file nho trong archive. Khong ghi gi ra dia."""
    name = path.name.lower()
    if name.endswith((".tar.gz", ".tgz", ".tar.bz2", ".tar")):
        with tarfile.open(path, "r:*") as tf:
            for i, m in enumerate(tf):
                if i >= MAX_MEMBERS:
                    break
                if not m.isfile() or m.size > MAX_FILE_BYTES:
                    yield m.name, None, m.size
                    continue
                f = tf.extractfile(m)
                yield m.name, (f.read() if f else b""), m.size
    elif name.endswith((".zip", ".whl")):
        with zipfile.ZipFile(path) as zf:
            for i, info in enumerate(zf.infolist()):
                if i >= MAX_MEMBERS:
                    break
                if info.is_dir() or info.file_size > MAX_FILE_BYTES:
                    yield info.filename, None, info.file_size
                    continue
                yield info.filename, zf.read(info), info.file_size
    else:
        raise ValueError(f"dinh dang khong ho tro: {path.name}")


def scan_archive(path) -> dict:
    path = Path(path)
    out = {"s_files": 0, "s_bytes": 0, "s_py_files": 0, "s_has_setup_py": 0, "s_has_pyproject": 0,
           "s_has_setup_cfg": 0, "s_cmdclass": 0, "s_hook_class": 0, "s_setup_exec": 0,
           "s_setup_net": 0, "s_setup_subproc": 0, "s_urls": 0, "s_ips": 0, "s_max_line": 0,
           "s_init_exec": 0}
    for k in PATTERNS:
        out[k] = 0
    py_read = 0
    for name, data, size in _iter_members(path):
        out["s_files"] += 1
        out["s_bytes"] += size
        base = name.rsplit("/", 1)[-1]
        is_py = base.endswith(".py")
        if is_py:
            out["s_py_files"] += 1
        if base == "setup.py" and name.count("/") <= 1:
            out["s_has_setup_py"] = 1
        elif base == "pyproject.toml" and name.count("/") <= 1:
            out["s_has_pyproject"] = 1
        elif base == "setup.cfg" and name.count("/") <= 1:
            out["s_has_setup_cfg"] = 1
        if data is None or not (is_py or base in ("pyproject.toml", "setup.cfg")):
            continue
        if is_py:
            py_read += 1
            if py_read > MAX_PY_READ:
                continue
        text = data.decode("utf-8", "ignore")
        for line in text.splitlines():
            if len(line) > out["s_max_line"]:
                out["s_max_line"] = len(line)
        for k, rx in PATTERNS.items():
            out[k] += len(rx.findall(text))
        out["s_urls"] += len(URL_RE.findall(text))
        out["s_ips"] += len(IP_RE.findall(text))
        if base == "setup.py" and name.count("/") <= 1:
            out["s_cmdclass"] = int(bool(CMDCLASS_RE.search(text)))
            out["s_hook_class"] = int(bool(HOOK_CLASS_RE.search(text)))
            out["s_setup_exec"] = len(PATTERNS["s_exec"].findall(text))
            out["s_setup_net"] = len(PATTERNS["s_net"].findall(text))
            out["s_setup_subproc"] = len(PATTERNS["s_subproc"].findall(text))
        if base == "__init__.py" and name.count("/") <= 2:
            out["s_init_exec"] += len(PATTERNS["s_exec"].findall(text)) + len(PATTERNS["s_subproc"].findall(text))
    # the (tag) dung cho phan tang
    out["t_install_hook"] = int(bool(out["s_cmdclass"] or out["s_hook_class"]
                                     or out["s_setup_exec"] or out["s_setup_net"] or out["s_setup_subproc"]))
    out["t_import_time_code"] = int(out["s_init_exec"] > 0)
    return out


def name_features(pkg_name: str) -> dict:
    n = pkg_name
    for ext in (".tar.gz", ".tgz", ".zip", ".whl"):
        if n.endswith(ext):
            n = n[: -len(ext)]
            break
    if "-" in n and n.rsplit("-", 1)[1][:1].isdigit():     # bo hau to phien ban
        n = n.rsplit("-", 1)[0]
    return {"s_name_len": len(n), "s_name_digits": sum(c.isdigit() for c in n),
            "s_name_sep": sum(c in "-_." for c in n)}


def _fetch_sdist(name: str, dest: Path):
    """Chi cho goi LANH: lay sdist moi nhat tu PyPI JSON API."""
    import urllib.request
    url = f"https://pypi.org/pypi/{name}/json"
    with urllib.request.urlopen(url, timeout=30) as r:
        meta = json.load(r)
    for f in meta.get("urls", []):
        if f.get("packagetype") == "sdist":
            target = dest / f["filename"]
            with urllib.request.urlopen(f["url"], timeout=120) as r, open(target, "wb") as o:
                o.write(r.read())
            return target
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", help="quet 1 file")
    ap.add_argument("--archives-dir", help="thu muc archive (goi doc, chay trong VM-M)")
    ap.add_argument("--queue", help="work_queue_*.csv: giu dung ten goi + cot archive_path")
    ap.add_argument("--fetch-benign", help="work_queue_benign.csv: tai sdist tu PyPI roi quet (HOST, chi goi lanh)")
    ap.add_argument("--out", help="CSV dau ra")
    args = ap.parse_args()

    rows = []
    if args.archive:
        r = {"package": Path(args.archive).name, **scan_archive(args.archive), **name_features(args.archive)}
        print(json.dumps(r, ensure_ascii=False))
        return
    if args.queue:
        base = Path(args.archives_dir) if args.archives_dir else None
        with open(args.queue, newline="", encoding="utf-8") as f:
            for q in csv.DictReader(f):
                pkg = q["package"]
                ap_ = Path(q.get("archive_path") or "") if q.get("archive_path") else (base / pkg if base else None)
                if not ap_ or not ap_.exists():
                    print(f"[bo qua] {pkg}: khong thay archive {ap_}", file=sys.stderr)
                    continue
                try:
                    rows.append({"package": pkg, **scan_archive(ap_), **name_features(pkg), "s_error": ""})
                except Exception as e:  # archive hong
                    rows.append({"package": pkg, "s_error": f"{type(e).__name__}: {e}"})
    elif args.fetch_benign:
        import tempfile
        with open(args.fetch_benign, newline="", encoding="utf-8") as f, tempfile.TemporaryDirectory() as td:
            for q in csv.DictReader(f):
                pkg = q["package"]
                try:
                    p = _fetch_sdist(pkg, Path(td))
                    if p is None:
                        rows.append({"package": pkg, "s_error": "khong co sdist"})
                        continue
                    rows.append({"package": pkg, **scan_archive(p), **name_features(pkg), "s_error": ""})
                    p.unlink()
                except Exception as e:
                    rows.append({"package": pkg, "s_error": f"{type(e).__name__}: {e}"})
    else:
        ap.error("can --archive, --queue hoac --fetch-benign")

    if not args.out:
        ap.error("can --out")
    fields = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"Da quet {len(rows)} goi -> {args.out}")


if __name__ == "__main__":
    main()
