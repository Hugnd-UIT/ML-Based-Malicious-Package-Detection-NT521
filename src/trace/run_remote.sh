#!/bin/bash
# Vong lap tren HOST: moi goi 1 vong (QD-2, 10 muc 3.3; H5 trong 11-KE-HOACH-CHAY.md)
#   1. kiem netguard (goi doc)
#   2. ssh -> VM: run_batch.sh voi queue 1 dong   (giu nguyen trace_one.sh + chinh sach thu lai)
#   3. ssh -> VM: vm_extract.py  -> in so tho + kiem loi ha tang
#   4. scp log tho + dong manifest ve host
#   5. host: train.score_one (extractor cua host) -> in "pkg -> DOC/LANH xac suat"
#   6. in luy ke; loi ha tang -> DUNG (D5: recall thap thi KHONG dung)
#   7. moi SNAPSHOT_EVERY goi: quay VM ve snapshot sach (neu da cau hinh)
#
# Chay bang Git Bash tren Windows host, tu thu muc SanPhamTaiLap:
#   export VM_SSH=dysec@<ip-vm>  CLASS=malicious  PY_SCORE=/c/duong/dan/venv/Scripts/python
#   bash trace/run_remote.sh work_queue_malicious.csv
#
# Bien moi truong:
#   VM_SSH            (bat buoc) user@ip cua VM, da cai SSH key (khong hoi mat khau)
#   CLASS             (bat buoc) malicious | benign - 1 VM chi 1 lop
#   PY_SCORE          (bat buoc) python cua host co scikit-learn 1.3.2 (xem train/score_one.py)
#   VM_NAME           mac dinh VM-M / VM-B
#   PY_VM             python bi trace trong VM, mac dinh /usr/bin/python3.12 (QD-1)
#   HOST_OUT          noi luu log tho tren host, mac dinh ../runs/runA_<CLASS>
#   FORCE_SDIST       goi doc: mac dinh 0 (archive local, dependency lay wheel).
#                     goi lanh: BAT BUOC dat ro - 0 cho queue wheel, main cho queue sdist
#                     (xem 15-CACH-CAI-DAT.md). 1 = cach cu --no-binary :all:, chi de doi chung
#   RETRY_ISOLATION   1 (mac dinh): lan 1 hong o buoc build -> chay lan 2 co build isolation
#   STOP_ON_HEALTH    1 (mac dinh): dung khi so tho bang 0 (10 muc 3.4)
#   NETGUARD_REQUIRED mac dinh 1 voi goi doc, 0 voi goi lanh
#   SNAPSHOT_EVERY    mac dinh 27 voi goi doc, 0 (tat) voi goi lanh
#   HV_VM, HV_SNAPSHOT  ten VM + checkpoint Hyper-V de quay ve (Git Bash phai chay quyen Admin)
#   SNAPSHOT_CMD      lenh tuy y thay cho Hyper-V (vd VirtualBox), chay bang bash -c
#
# Queue: CSV header package,archive_path,class,source,sha256 (giong run_batch.sh).
# archive_path la duong dan TRONG VM. Queue goi doc do download_selection.sh sinh ra
# trong VM - scp no ve host roi truyen vao day.
set -uo pipefail

QUEUE="${1:?Dung: bash trace/run_remote.sh <queue.csv>}"
: "${VM_SSH:?export VM_SSH=dysec@<ip-vm>}"
: "${CLASS:?export CLASS=malicious|benign}"
: "${PY_SCORE:?export PY_SCORE=<python co sklearn 1.3.2>}"

case "$CLASS" in malicious|benign) ;; *) echo "CLASS sai: $CLASS" >&2; exit 1 ;; esac

ROOT="$(cd "$(dirname "$0")/.." && pwd)"          # SanPhamTaiLap
if [ "$CLASS" = malicious ]; then
    VM_NAME="${VM_NAME:-VM-M}"; NETGUARD_REQUIRED="${NETGUARD_REQUIRED:-1}"; SNAPSHOT_EVERY="${SNAPSHOT_EVERY:-27}"
else
    VM_NAME="${VM_NAME:-VM-B}"; NETGUARD_REQUIRED="${NETGUARD_REQUIRED:-0}"; SNAPSHOT_EVERY="${SNAPSHOT_EVERY:-0}"
fi
PY_VM="${PY_VM:-/usr/bin/python3.12}"
HOST_OUT="${HOST_OUT:-$ROOT/../runs/runA_$CLASS}"
if [ "$CLASS" = malicious ]; then
    FORCE_SDIST="${FORCE_SDIST:-0}"
else
    : "${FORCE_SDIST:?Goi lanh: export FORCE_SDIST=0 (queue wheel) hoac FORCE_SDIST=main (queue sdist) - xem 15-CACH-CAI-DAT.md}"
fi
case "$FORCE_SDIST" in 0|1|main) ;; *) echo "FORCE_SDIST sai: $FORCE_SDIST" >&2; exit 1 ;; esac
RETRY_ISOLATION="${RETRY_ISOLATION:-1}"
STOP_ON_HEALTH="${STOP_ON_HEALTH:-1}"
HV_VM="${HV_VM:-}"; HV_SNAPSHOT="${HV_SNAPSHOT:-clean}"; SNAPSHOT_CMD="${SNAPSHOT_CMD:-}"

mkdir -p "$HOST_OUT/out"
PROGRESS="$HOST_OUT/progress.txt"; touch "$PROGRESS"
MANIFEST="$HOST_OUT/manifest.csv"
LIVE="$HOST_OUT/live_scores.csv"
SESSION_LOG="$HOST_OUT/run_remote_$(date +%Y%m%d_%H%M%S).log"

SSH_OPTS=(-o BatchMode=yes -o ConnectTimeout=10 -o ServerAliveInterval=30)
vm()  { ssh -n "${SSH_OPTS[@]}" "$VM_SSH" "$@"; }       # -n: khong an stdin cua vong while
say() { echo "$*" | tee -a "$SESSION_LOG"; }

check_netguard() {
    [ "$NETGUARD_REQUIRED" = "1" ] || return 0
    if ! vm "sudo -n /usr/sbin/iptables -S DYSEC_OUT" 2>/dev/null | grep -q REJECT; then
        say "[DUNG] netguard CHUA BAT tren $VM_SSH (goi doc bat buoc). Bat bang admin:"
        say "       sudo bash ~/analysis/netguard.sh on <HOST_IP>  - xem trace/README.md muc 1b"
        exit 1
    fi
}

wait_ssh() {
    for _ in $(seq 1 60); do vm true 2>/dev/null && return 0; sleep 5; done
    say "[DUNG] VM khong len lai sau 5 phut: $VM_SSH"; exit 1
}

revert_snapshot() {
    if [ -n "$SNAPSHOT_CMD" ]; then
        say "[snapshot] $SNAPSHOT_CMD"; bash -c "$SNAPSHOT_CMD" || { say "[DUNG] SNAPSHOT_CMD loi"; exit 1; }
    elif [ -n "$HV_VM" ]; then
        say "[snapshot] Hyper-V: quay $HV_VM ve checkpoint '$HV_SNAPSHOT'"
        powershell.exe -NoProfile -Command \
            "Restore-VMCheckpoint -VMName '$HV_VM' -Name '$HV_SNAPSHOT' -Confirm:\$false; Start-VM -Name '$HV_VM'" \
            || { say "[DUNG] quay snapshot loi (Git Bash co chay quyen Admin?)"; exit 1; }
    else
        return 0
    fi
    sleep 10; wait_ssh; check_netguard
}

if [ "$SNAPSHOT_EVERY" -gt 0 ] && [ -z "$HV_VM" ] && [ -z "$SNAPSHOT_CMD" ]; then
    say "[canh bao] SNAPSHOT_EVERY=$SNAPSHOT_EVERY nhung chua dat HV_VM/SNAPSHOT_CMD -> KHONG quay snapshot."
fi

say "=== run_remote: CLASS=$CLASS VM=$VM_SSH ($VM_NAME) PY_VM=$PY_VM FORCE_SDIST=$FORCE_SDIST RETRY_ISOLATION=$RETRY_ISOLATION"
say "    log tho -> $HOST_OUT"
wait_ssh
vm "test -f ~/analysis/vm_extract.py && test -f ~/analysis/extractor/extract_one.py" \
    || { say "[DUNG] VM thieu vm_extract.py hoac extractor/ trong ~/analysis"; exit 1; }
check_netguard

# Chay 1 lan trace cho goi hien tai (dung bien PKG ARCHIVE ROW_CLASS SRC SHA), keo log ve host.
#   $1 = BUILD_ISOLATION cho lan nay (0 = --no-build-isolation nhu tac gia, 1 = isolation mac dinh)
#   Dat lai: HEALTH_RC, LAST_STATUS (status trong manifest), INSTALL_STATUS (tu features.json)
trace_pull() {
    local iso="$1"
    printf 'package,archive_path,class,source,sha256\n%s,%s,%s,%s,%s\n' "$PKG" "$ARCHIVE" "$ROW_CLASS" "$SRC" "$SHA" | ssh "${SSH_OPTS[@]}" "$VM_SSH" "cat > ~/analysis/q_one.csv" || { say "[DUNG] khong gui duoc queue sang VM"; exit 1; }
    MAN_LINES=$(vm "test -f ~/analysis/manifest.csv && wc -l < ~/analysis/manifest.csv || echo 0" | tr -d '\r ')
    vm "cd ~/analysis && rm -f progress_remote_one.txt && CLASS=$CLASS PY=$PY_VM VM_NAME=$VM_NAME FORCE_SDIST=$FORCE_SDIST BUILD_ISOLATION=$iso PROGRESS_FILE=\$HOME/analysis/progress_remote_one.txt bash run_batch.sh q_one.csv" 2>&1 | tee -a "$SESSION_LOG"
    [ "${PIPESTATUS[0]}" -eq 255 ] && { say "[DUNG] mat ket noi SSH khi trace $PKG"; exit 1; }

    # 3. tach feature trong VM
    vm "python3 ~/analysis/vm_extract.py ~/analysis/out/'$PKG' --class $CLASS" 2>&1 | tee -a "$SESSION_LOG"
    HEALTH_RC=${PIPESTATUS[0]}

    # 4. keo log tho + manifest ve host
    rm -rf "$HOST_OUT/out/$PKG"
    scp -r -q "${SSH_OPTS[@]}" "$VM_SSH:analysis/out/$PKG" "$HOST_OUT/out/" || { say "[DUNG] scp log $PKG that bai"; exit 1; }
    NEWROWS=$(vm "tail -n +$((MAN_LINES + 1)) ~/analysis/manifest.csv" | tr -d '\r' | grep -v '^package,class,')
    if [ ! -f "$MANIFEST" ]; then vm "head -1 ~/analysis/manifest.csv" | tr -d '\r' > "$MANIFEST"; fi
    [ -n "$NEWROWS" ] && echo "$NEWROWS" >> "$MANIFEST"
    vm "rm -rf ~/analysis/out/'$PKG'"
    LAST_STATUS=$(echo "$NEWROWS" | tail -1 | awk -F',' '{print $6}')
    INSTALL_STATUS=$(grep -o '"install_status": *"[^"]*"' "$HOST_OUT/out/$PKG/features.json" 2>/dev/null | head -1 | sed 's/.*: *"//; s/"$//')
}

done_this_session=0
while IFS=',' read -r PKG ARCHIVE ROW_CLASS SRC SHA; do
    [ -z "$PKG" ] && continue
    [ "$ROW_CLASS" != "$CLASS" ] && { say "[bo qua] $PKG: class $ROW_CLASS != $CLASS"; continue; }
    grep -qxF "$PKG" "$PROGRESS" && { say "[da xong] $PKG"; continue; }

    say ""
    say "##### [$((done_this_session + 1))] $PKG"

    # 2-4. lan 1: cai nhu tac gia (--no-build-isolation), trace, tach feature, keo log ve
    trace_pull 0

    # Lan 2 CO build isolation khi lan 1 hong o buoc build (thieu hatchling/poetry/..., setuptools
    # qua cu) - giong lan thu 2-3 trong script cua tac gia (02 dong 142). Xem 15-CACH-CAI-DAT.md.
    # Log lan 1 giu lai o out_lan1/, dong manifest cua ca 2 lan deu giu; dataset lay lan 2.
    if [ "$RETRY_ISOLATION" = "1" ] && [ "$HEALTH_RC" -eq 0 ] && [ "$LAST_STATUS" = "failed" ] && { [ "$INSTALL_STATUS" = "build_backend_missing" ] || [ "$INSTALL_STATUS" = "build_failed" ]; }; then
        say "[lan 2] $PKG: lan 1 that bai ($INSTALL_STATUS) -> chay lai CO build isolation"
        mkdir -p "$HOST_OUT/out_lan1"
        rm -rf "$HOST_OUT/out_lan1/$PKG"
        mv "$HOST_OUT/out/$PKG" "$HOST_OUT/out_lan1/$PKG"
        trace_pull 1
        say "[lan 2] $PKG: status=$LAST_STATUS install_status=$INSTALL_STATUS"
    fi

    # 5. cham diem tren host (extractor cua host tinh lai tu log tho)
    (cd "$ROOT" && "$PY_SCORE" -W ignore -m train.score_one \
        --pkg-dir "$HOST_OUT/out/$PKG" --json "$HOST_OUT/out/$PKG/features.json" \
        --label "$CLASS" --log "$LIVE") 2>&1 | tee -a "$SESSION_LOG"
    [ "${PIPESTATUS[0]}" -ne 0 ] && { say "[DUNG] cham diem loi"; exit 1; }

    if [ "$HEALTH_RC" -ne 0 ] && [ "$STOP_ON_HEALTH" = "1" ]; then
        say "[DUNG] loi ha tang o $PKG (xem dong HEALTH o tren). Sua xong chay lai dung lenh cu:"
        say "       goi da xong trong $PROGRESS tu bo qua, $PKG se duoc thu lai."
        exit 3
    fi

    echo "$PKG" >> "$PROGRESS"
    done_this_session=$((done_this_session + 1))

    # 6. luy ke (E0-clean_GB, cot 12 = pred), moi goi lay dong cham CUOI cung
    TALLY=$(awk -F',' 'NR>1{p[$2]=$12} END{for(k in p){n++; if(p[k]==1) m++} printf "%d %d", n, m+0}' "$LIVE")
    N=${TALLY% *}; M=${TALLY#* }
    if [ "$CLASS" = malicious ]; then
        say "LUY KE: $N goi doc, E0-clean_GB bat $M  -> recall tam = $(awk -v m=$M -v n=$N 'BEGIN{printf "%.1f%%", 100*m/n}')"
    else
        say "LUY KE: $N goi lanh, E0-clean_GB bao nham $M -> FPR tam = $(awk -v m=$M -v n=$N 'BEGIN{printf "%.1f%%", 100*m/n}')"
    fi

    # 7. quay snapshot
    if [ "$SNAPSHOT_EVERY" -gt 0 ] && [ $((done_this_session % SNAPSHOT_EVERY)) -eq 0 ]; then
        revert_snapshot
    fi
done < <(tail -n +2 "$QUEUE" | tr -d '\r')

say ""
say "Xong queue. Log tho: $HOST_OUT/out  | diem tung goi: $LIVE  | manifest: $MANIFEST"
say "Gop lai: (cd $ROOT && \"\$PY_SCORE\" -m extractor.build_dataset $HOST_OUT)"
