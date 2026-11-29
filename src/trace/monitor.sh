#!/bin/bash
# Gan strace vao moi tien trinh python/pip moi xuat hien - giu nguyen co che
# cua tac gia (05-THIET-KE-THU-TRACE.md muc 7.3).
#
# 🔧 DEVIATION (ghi ro trong bao cao, xem 05 muc 7.3 va 14.3 #1):
#   Ban goc goi `strace` o FOREGROUND trong vong lap "for pid" nen bi KET
#   o PID dau tien, khong bat duoc tien trinh anh em sinh ra sau do. Ban
#   nay them "&" de chay strace o BACKGROUND -> trace DAY DU HON ban goc.
#
# Chay boi trace_one.sh, KHONG goi truc tiep.
PKG="$1"; OUT="$2"
PIDFILE="$OUT/traced_pids_${PKG}.txt"
: > "$PIDFILE"

while true; do
    for proc in python python3 pip pip3; do
        for pid in $(pgrep -x "$proc" 2>/dev/null); do
            grep -q "^$pid$" "$PIDFILE" 2>/dev/null || {
                strace -f -ff -o "$OUT/strace_output_${pid}" -s 4096 -t -v -p "$pid" &
                echo "$pid" >> "$PIDFILE"
            }
        done
    done
    sleep 1
done
