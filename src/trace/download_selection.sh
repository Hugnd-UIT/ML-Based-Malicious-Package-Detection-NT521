#!/bin/bash
# Tai archive goi doc theo selection/malicious_download_list.csv - CHAY TRONG VM-M,
# khong chay tren host (05 muc 6 buoc S2, muc 12). Thay cho download_10_malicious.sh.
#
# Dung (user dysec, trong VM-M, TRUOC khi tao snapshot sach):
#   bash download_selection.sh malicious_download_list.csv
#
# Ket qua:
#   ~/analysis/archives/<ten-file>.tar.gz
#   ~/analysis/archives/sha256sums.txt
#   ~/analysis/work_queue_malicious.csv          (goi main)
#   ~/analysis/work_queue_malicious_reserve.csv  (goi reserve)
#   -> scp 2 file queue ve host de dua vao run_remote.sh
#
# sha256 tinh luc tai. Registry khong cong bo hash, nen phep kiem o trace_one.sh
# chi bao dam file luc trace la DUNG file da tai (khong bi doi/hong/nham), khong
# chung minh file giong ban goc tren PyPI.
set -uo pipefail

LIST="${1:?Dung: download_selection.sh <malicious_download_list.csv>}"
BASE="https://raw.githubusercontent.com/lxyeternal/pypi_malregistry/main"
ANALYSIS="$HOME/analysis"
DEST="$ANALYSIS/archives"
mkdir -p "$DEST"

Q_MAIN="$ANALYSIS/work_queue_malicious.csv"
Q_RES="$ANALYSIS/work_queue_malicious_reserve.csv"
for q in "$Q_MAIN" "$Q_RES"; do echo "package,archive_path,class,source,sha256" > "$q"; done
: > "$DEST/sha256sums.txt"

ok=0; fail=0
while IFS=',' read -r ROLE NAME VER RPATH; do
    [ -z "$RPATH" ] && continue
    fname="$(basename "$RPATH")"
    out="$DEST/$fname"
    # PKG = ten file archive (giong Package_Name cua tac gia, vd "aaiohttp-0.1.tar.gz")
    if wget -q --tries=3 "$BASE/$RPATH" -O "$out" && [ -s "$out" ] && tar -tzf "$out" >/dev/null 2>&1; then
        sha=$(sha256sum "$out" | awk '{print $1}')
        echo "$sha  $fname" >> "$DEST/sha256sums.txt"
        q="$Q_MAIN"; [ "$ROLE" = "reserve" ] && q="$Q_RES"
        echo "$fname,$out,malicious,pypi_malregistry,$sha" >> "$q"
        ok=$((ok + 1))
    else
        echo "[loi] khong tai/khong mo duoc: $RPATH"
        rm -f "$out"; fail=$((fail + 1))
    fi
done < <(tail -n +2 "$LIST" | tr -d '\r')

echo "Tai xong: $ok ok, $fail loi."
echo "main: $(($(wc -l < "$Q_MAIN") - 1)) goi  -> $Q_MAIN"
echo "reserve: $(($(wc -l < "$Q_RES") - 1)) goi -> $Q_RES"
echo "Goi main nao loi tai thi lay goi reserve thay (giu tong 135)."

# Quet TINH cac archive vua tai (chi doc noi dung, khong chay) -> static_malicious.csv
# (YC_R49: doi chieu static baseline + the "install hook"). File nay chi la so/the, an toan keo ve host.
STATIC="$ANALYSIS/static_malicious.csv"
if [ -f "$ANALYSIS/extractor/static_scan.py" ]; then
    cat "$Q_MAIN" > "$ANALYSIS/.q_all.csv"; tail -n +2 "$Q_RES" >> "$ANALYSIS/.q_all.csv"
    python3 "$ANALYSIS/extractor/static_scan.py" --queue "$ANALYSIS/.q_all.csv" --out "$STATIC" \
        && echo "static: $STATIC (keo ve host cung work_queue_malicious.csv)"
else
    echo "[canh bao] khong thay extractor/static_scan.py -> bo qua quet tinh (copy thu muc extractor/ vao $ANALYSIS roi chay lai buoc nay)"
fi
