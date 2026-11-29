#!/bin/bash
# Chay trace_one.sh cho tung dong trong work_queue.csv, co chinh sach thu lai
# theo 05-THIET-KE-THU-TRACE.md muc 8.
#
# work_queue.csv - header bat buoc:
#   package,archive_path,class,source,sha256
#   - goi DOC : archive_path = duong dan .tar.gz cuc bo tren VM; sha256 khuyen nghi dien san
#   - goi LANH: archive_path = rong; pip se tu tai theo ten "package"
#   class = malicious | benign
#
# Dung:
#   export CLASS=malicious PY=/usr/bin/python3.12 VM_NAME=VM-M    # tren VM-M
#   export CLASS=benign    PY=/usr/bin/python3.12 VM_NAME=VM-B    # tren VM-B
#   bash run_batch.sh work_queue.csv
#   (QD-1 file 10: ca hai VM deu Ubuntu 24.04 + python3.12. Run B tren 20.04 thi
#    doi PY=/usr/bin/python3.8 - xem 10 muc 2.6.)
#
# Che do chay hang loat co cham diem tung goi: KHONG goi script nay truc tiep ma
# chay trace/run_remote.sh tren HOST (no gui tung dong queue sang day).
#
# Luu y: script nay CHI dung cho 1 VM voi 1 CLASS co dinh (khop CLASS cua
# cac dong trong work_queue.csv danh cho VM do). Khong tron goi doc/lanh
# trong cung 1 lan chay.
set -uo pipefail

QUEUE="${1:?Dung: run_batch.sh <work_queue.csv>}"
: "${CLASS:?Phai export CLASS truoc (xem huong dan dau file)}"
: "${PY:?Phai export PY truoc}"

ANALYSIS="$HOME/analysis"
# PROGRESS_FILE: run_remote.sh dat rieng (host giu tien do that, xem run_remote.sh)
PROGRESS="${PROGRESS_FILE:-$ANALYSIS/progress_${CLASS}.txt}"
MAX_ATTEMPTS=3
touch "$PROGRESS"

PACKAGE_ERROR_PATTERNS='subprocess-exited-with-error|FileNotFoundError.*setup\.py|No matching distribution found|ModuleNotFoundError|requires a different Python'

is_done() { grep -qxF "$1" "$PROGRESS" 2>/dev/null; }

# bo qua dong header
tail -n +2 "$QUEUE" | while IFS=',' read -r PKG ARCHIVE ROW_CLASS SRC SHA; do
    [ -z "$PKG" ] && continue
    if [ "$ROW_CLASS" != "$CLASS" ]; then
        echo "[bo qua] $PKG: class trong queue ($ROW_CLASS) khac CLASS cua VM nay ($CLASS)"
        continue
    fi
    if is_done "$PKG"; then
        echo "[da xong truoc] $PKG"
        continue
    fi

    export SOURCE="$SRC"
    export SHA256="$SHA"

    attempt=1
    while [ "$attempt" -le "$MAX_ATTEMPTS" ]; do
        bash "$ANALYSIS/trace_one.sh" "$PKG" "$ARCHIVE" "$attempt"

        LAST_LINE=$(tail -1 "$ANALYSIS/manifest.csv")
        STATUS=$(echo "$LAST_LINE" | awk -F',' '{print $6}')
        INSTALL_LOG="$ANALYSIS/out/$PKG/${PKG}_install_log.txt"

        if [ "$STATUS" = "success" ] || [ "$STATUS" = "timeout" ] || [ "$STATUS" = "bad_input" ]; then
            break   # ket cuc cuoi cung, khong thu lai (05 muc 8)
        fi

        # STATUS=failed: phan biet LOI GOI (khong thu lai) vs HA TANG (thu lai)
        if [ -f "$INSTALL_LOG" ] && grep -qE "$PACKAGE_ERROR_PATTERNS" "$INSTALL_LOG"; then
            echo "  [$PKG] loi cua goi (khong thu lai): $(grep -oE "$PACKAGE_ERROR_PATTERNS" "$INSTALL_LOG" | head -1)"
            break
        fi

        echo "  [$PKG] nghi loi ha tang, thu lai (attempt $((attempt+1))/$MAX_ATTEMPTS)..."
        attempt=$((attempt + 1))
    done

    echo "$PKG" >> "$PROGRESS"

    # Chuyen ket qua ra khoi VM va xoa cho gon (xem README.md phan "Lay ket qua")
    # scp -r "$ANALYSIS/out/$PKG" host:/duong/dan/luu/tru/
    # rm -rf "$ANALYSIS/out/$PKG"
done

echo "Xong batch. Xem $ANALYSIS/manifest.csv va $PROGRESS."
