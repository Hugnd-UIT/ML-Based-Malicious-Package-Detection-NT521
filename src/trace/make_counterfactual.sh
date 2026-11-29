#!/bin/bash
# Thi nghiem phan chung (#7): THEM dependency that vao goi doc dang bi bat dung,
# KHONG doi payload, roi trace lai -> xem model co lat sang "lanh" khong.
# Muc dich: bien phat hien "co dependency => model doan lanh" tu TUONG QUAN thanh NHAN QUA.
#
# CHAY TREN VM-M (user dysec), SAU khi da quay VM ve snapshot `clean`:
#   bash ~/analysis/make_counterfactual.sh ~/analysis/q_cf_pick.txt
# Dau ra:
#   ~/analysis/archives_cf/<ten-goi>.tar.gz   (giu NGUYEN ten file de extractor dem dung Direct_Dependency_Count)
#   ~/analysis/q_cf_malicious.csv             (queue cho run_remote.sh, sha256 cua ban da sua)
#
# Cach sua: chen 1 doan vao DAU setup.py, boc setuptools.setup de cong them DEPS vao
# install_requires. Moi dong code goc (ke ca payload) giu nguyen. Chi nhan goi co setup.py
# va KHONG co pyproject.toml (de pip chac chan di duong setup.py).
# setup.py KHONG bao gio bi chay o day: chi kiem cu phap bang py_compile.
#
# 🔎 DA VA (2026-11-22): ban dau patch CA setuptools.setup LAN distutils.core.setup
# thanh cung 1 ham boc -> de quy vo han (setuptools.setup noi bo goi distutils.core.setup,
# gap lai chinh no). Kiem chung tren 8 goi That: ca 8 deu build_failed, Direct_Dependency_Count=0
# - tuc thi nghiem KHONG chay dung y dinh. Da sua: chi patch setuptools.setup.
set -uo pipefail

PICK="${1:?Dung: make_counterfactual.sh <file danh sach ten archive>}"
DEPS="${DEPS:-requests aiohttp}"     # ~13 artifact tren py3.8, gan trung vi 10 cua nhom FN
PY="${PY:-/usr/bin/python3.8}"
SRC="$HOME/analysis/archives"
DST="$HOME/analysis/archives_cf"
QUEUE="$HOME/analysis/q_cf_malicious.csv"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

mkdir -p "$DST"
echo "package,archive_path,class,source,sha256" > "$QUEUE"

DEPS_PY=$(printf '"%s", ' $DEPS)

while read -r P; do
    P=$(echo "$P" | tr -d '\r')
    [ -z "$P" ] && continue
    [ -f "$SRC/$P" ] || { echo "[bo qua] $P: khong co trong $SRC"; continue; }

    D="$WORK/$P"; mkdir -p "$D"
    tar -xzf "$SRC/$P" -C "$D" --no-same-owner 2>/dev/null || { echo "[bo qua] $P: giai nen loi"; continue; }
    TOP=$(find "$D" -mindepth 1 -maxdepth 1 -type d | head -1)
    SETUP="$TOP/setup.py"
    [ -f "$SETUP" ] || { echo "[bo qua] $P: khong co setup.py"; continue; }
    [ -f "$TOP/pyproject.toml" ] && { echo "[bo qua] $P: co pyproject.toml"; continue; }

    "$PY" - "$SETUP" "$DEPS_PY" <<'EOF'
import sys
path, deps = sys.argv[1], sys.argv[2]
src = open(path, encoding="utf-8", errors="surrogateescape").read().splitlines(keepends=True)
# chen SAU shebang / dong encoding / from __future__ (bat buoc phai dung dau file)
i = 0
while i < len(src) and (src[i].startswith("#") or src[i].startswith("from __future__") or not src[i].strip()):
    i += 1
patch = (
    "# --- DYSEC counterfactual: them phu thuoc that, KHONG doi payload ---\n"
    "# CHI patch setuptools.setup. KHONG duoc patch them distutils.core.setup:\n"
    "# ban than setuptools.setup noi bo goi distutils.core.setup, patch ca hai\n"
    "# thanh CUNG MOT ham boc se de quy vo han (da gap that, xem ghi chu dau file).\n"
    "import setuptools as _dysec_st\n"
    "_dysec_orig = _dysec_st.setup\n"
    "def _dysec_setup(*a, **k):\n"
    "    k['install_requires'] = list(k.get('install_requires') or []) + [" + deps + "]\n"
    "    return _dysec_orig(*a, **k)\n"
    "_dysec_st.setup = _dysec_setup\n"
    "# --- het doan chen ---\n"
)
open(path, "w", encoding="utf-8", errors="surrogateescape").write("".join(src[:i]) + patch + "".join(src[i:]))
EOF
    "$PY" -m py_compile "$SETUP" 2>/dev/null || { echo "[bo qua] $P: setup.py sau khi sua loi cu phap"; continue; }
    find "$TOP" -name '__pycache__' -type d -prune -exec rm -rf {} +

    tar -czf "$DST/$P" -C "$D" "$(basename "$TOP")"
    SHA=$(sha256sum "$DST/$P" | awk '{print $1}')
    echo "$P,$DST/$P,malicious,counterfactual,$SHA" >> "$QUEUE"
    echo "[ok] $P  (+ $DEPS)"
done < "$PICK"

echo
echo "Queue: $QUEUE  ($(($(wc -l < "$QUEUE") - 1)) goi)"
