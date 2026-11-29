#!/bin/bash
# Tai 10 mau goi doc THAT tu kho nghien cuu cong khai lxyeternal/pypi_malregistry
# (ASE 2023 "An Empirical Study of Malicious Code In PyPI Ecosystem").
# CHAY TRONG VM, khong chay tren host.
set -euo pipefail

BASE="https://raw.githubusercontent.com/lxyeternal/pypi_malregistry/main"
DEST="$HOME/mal_samples"
mkdir -p "$DEST"

# name:version
PACKAGES=(
    "aaiohttp:0.1"
    "aihottp:0.1"
    "aiohhttp:0.1"
    "aiohtpt:0.1"
    "aiohtt:0.1"
    "aiohttpp:0.1"
    "aioohttp:0.1"
    "aiothtp:0.1"
    "aiotoolsbox:1.4.5"
    "amtplotlib:0.1"
)

: > "$DEST/sha256sums.txt"
: > "$HOME/work_queue_malicious10.csv"
echo "package,archive_path,class,source,sha256" > "$HOME/work_queue_malicious10.csv"

for entry in "${PACKAGES[@]}"; do
    name="${entry%%:*}"
    ver="${entry##*:}"
    fname="${name}-${ver}.tar.gz"
    url="$BASE/$name/$ver/$fname"
    out="$DEST/$fname"

    echo "== Tai $fname =="
    if wget -q "$url" -O "$out"; then
        sha=$(sha256sum "$out" | awk '{print $1}')
        echo "$sha  $fname" >> "$DEST/sha256sums.txt"
        echo "$fname,$DEST/$fname,malicious,pypi_malregistry,$sha" >> "$HOME/work_queue_malicious10.csv"
        echo "  OK - $sha"
    else
        echo "  LOI tai $fname (bo qua, kiem tra ten/phien ban)"
    fi
done

echo
echo "=== Xong. Danh sach file ==="
ls -la "$DEST"
echo
echo "=== work_queue_malicious10.csv ==="
cat "$HOME/work_queue_malicious10.csv"
