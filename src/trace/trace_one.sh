#!/bin/bash
# Thu trace 1 goi (05-THIET-KE-THU-TRACE.md muc 7.2), kem 3 deviation da
# ghi trong 05 muc 14.3:
#   1. monitor.sh chay strace o background (xem monitor.sh)
#   2. co pip CO DINH moi lan thu + dung ${PIPESTATUS[0]} (khong dung $?)
#   3. pre-install setuptools cho CA HAI LOP (ban goc chi lam cho lop doc)
#   4. doi 3 cong cu bcc gan xong (header) thay vi sleep 2 (xem T1)
#   5. FORCE_SDIST=main + BUILD_ISOLATION (lan 2 co isolation) - xem 15-CACH-CAI-DAT.md
#
# Dung: trace_one.sh <pkg> [archive_path] <attempt>
#   pkg           : ten hien thi, dung lam ten thu muc ket qua
#                   - goi DOC  : "<ten>-<phien_ban>.tar.gz" (giong Package_Name trong CSV)
#                   - goi LANH : ten tran, vd "1337x"
#   archive_path  : duong dan file .tar.gz cuc bo (BAT BUOC cho goi doc,
#                   BO QUA / truyen "" cho goi lanh - pip se tai theo ten)
#   attempt       : so lan thu (1, 2, 3...) - do nguoi goi (run_batch.sh) quan ly
#
# Doc truoc tu bien moi truong (dat 1 lan moi VM, xem README.md):
#   CLASS   : "malicious" hoac "benign"              (BAT BUOC)
#   PY      : duong dan python                        (BAT BUOC, vd /usr/bin/python3.12 -
#             QD-1 file 10: ca hai lop chay Ubuntu 24.04 + python3.12)
#   SOURCE  : nguon goi, vd "pypi_malregistry"/"pypi_index" (tuy chon)
#   SHA256  : sha256 cua archive, tinh luc tai ve (download_selection.sh).
#             Goi DOC: BAT BUOC va phai khop file archive, lech/thieu -> status=bad_input
#             (11-KE-HOACH-CHAY.md H7). Dat REQUIRE_SHA256=0 de tat (chi khi test).
#   FORCE_SDIST: cach chon file cai (xem 15-CACH-CAI-DAT.md):
#             0    = pip tu chon (goi lanh theo ten -> thuong la wheel; goi doc la archive
#                    local, dependency lay wheel) - giong log tho cua tac gia
#             main = CHI goi chinh build tu sdist (--no-binary <ten goi>), dependency van
#                    lay wheel - giong 34/100 goi lanh cai tu sdist trong log tac gia
#             1    = --no-binary :all: (ca dependency) - cach cu, chi de doi chung
#   BUILD_ISOLATION: 0 (mac dinh) = --no-build-isolation (nhu lan thu 1 cua tac gia)
#             1 = build isolation mac dinh cua pip (pip tu tai build backend) - dung cho
#                 lan thu 2 khi lan 1 thieu backend (run_remote.sh tu goi, xem 15)
#   Gia tri duoc ghi vao cot install_mode cua manifest.
#   W, DOS, FILETOP_INTERVAL: xem gia tri mac dinh duoi
#   VM_NAME : ten may, vd "VM-M01"                      (tuy chon, mac dinh = hostname)
set -uo pipefail

PKG="$1"
ARCHIVE="${2:-}"
ATTEMPT="${3:-1}"

: "${CLASS:?Phai export CLASS=malicious|benign truoc khi goi script nay}"
: "${PY:?Phai export PY=/usr/bin/python3.X truoc khi goi script nay}"
SOURCE="${SOURCE:-}"
SHA256="${SHA256:-}"
VM_NAME="${VM_NAME:-$(hostname)}"
W="${W:-120}"
DOS="${DOS:-10}"
FILETOP_INTERVAL="${FILETOP_INTERVAL:-5}"
FORCE_SDIST="${FORCE_SDIST:-1}"
BUILD_ISOLATION="${BUILD_ISOLATION:-0}"
case "$FORCE_SDIST" in 0|1|main) ;; *) echo "FORCE_SDIST sai: $FORCE_SDIST (0|1|main)" >&2; exit 1 ;; esac
case "$BUILD_ISOLATION" in 0|1) ;; *) echo "BUILD_ISOLATION sai: $BUILD_ISOLATION (0|1)" >&2; exit 1 ;; esac
REQUIRE_SHA256="${REQUIRE_SHA256:-1}"

ANALYSIS="$HOME/analysis"
OUT="$ANALYSIS/out/$PKG"
VENV="$ANALYSIS/env/${PKG}_env"
MANIFEST="$ANALYSIS/manifest.csv"
MANIFEST_HEADER="package,class,source,sha256,attempt,status,pip_exit_code,duration_s,vm,os_release,kernel,python,pip,setuptools,bcc,strace,timestamp,install_mode"

if [ ! -f "$MANIFEST" ]; then
    echo "$MANIFEST_HEADER" > "$MANIFEST"
elif ! head -1 "$MANIFEST" | grep -q ',install_mode$'; then
    # manifest cu (truoc khi them cot install_mode) -> doi ten giu lai, mo file moi
    mv "$MANIFEST" "$MANIFEST.old.$(date +%s)"
    echo "$MANIFEST_HEADER" > "$MANIFEST"
fi

# install_mode: sdist_forced (FORCE_SDIST=1) | sdist_main | by_name (lanh, 0) | local_archive (doc, 0)
#               them hau to _iso khi BUILD_ISOLATION=1 (lan thu 2)
case "$FORCE_SDIST" in
    1)    INSTALL_MODE=sdist_forced ;;
    main) if [ "$CLASS" = "benign" ]; then INSTALL_MODE=sdist_main; else INSTALL_MODE=local_archive; fi ;;
    *)    if [ "$CLASS" = "benign" ]; then INSTALL_MODE=by_name;    else INSTALL_MODE=local_archive; fi ;;
esac
[ "$BUILD_ISOLATION" = "1" ] && INSTALL_MODE="${INSTALL_MODE}_iso"

cleanup() {
    # 🔧 deviation #5 (2026-11-21): `kill $(jobs -p)` CHI giet duoc job `timeout`
    # (vo ngoai), KHONG giet duoc filetop-bpfcc/opensnoop-bpfcc/tcpstates-bpfcc
    # ben trong vi chung chay qua `sudo` - `timeout` gui SIGTERM cho `sudo`
    # nhung sudo KHONG chuyen tiep xuong tien trinh con khi khong co pty.
    # Da kiem chung: `timeout 40 sudo ... filetop-bpfcc` van song sau 41 PHUT.
    # Phai giet THANG ten tien trinh bang sudo pkill truoc, roi moi kill job.
    sudo pkill -9 -f 'filetop-bpfcc|opensnoop-bpfcc|tcpstates-bpfcc' 2>/dev/null
    kill $(jobs -p) 2>/dev/null
    wait 2>/dev/null
    rm -rf "$VENV" "${PIP_CACHE_DIR:-}"
}
trap cleanup EXIT INT TERM

echo "=== [$PKG] attempt=$ATTEMPT class=$CLASS ==="

# ── T0: CHUAN BI ─────────────────────────────────────────────────────
rm -rf "$VENV" "$OUT"
mkdir -p "$OUT"
export PIP_CACHE_DIR
PIP_CACHE_DIR=$(mktemp -d)        # cache RIENG moi lan thu -> luon "lanh"

# Kiem sha256 goi doc TRUOC khi bat bo theo doi (de lenh sha256sum khong lot vao trace)
if [ "$CLASS" = "malicious" ] && [ -n "$ARCHIVE" ] && [ -f "$ARCHIVE" ] && [ "$REQUIRE_SHA256" = "1" ]; then
    if [ -z "$SHA256" ]; then
        echo "  [LOI] goi doc thieu SHA256 (dat REQUIRE_SHA256=0 neu chi test)" >&2
        rc=97
    else
        ACTUAL_SHA=$(sha256sum "$ARCHIVE" | awk '{print $1}')
        if [ "$ACTUAL_SHA" != "$SHA256" ]; then
            echo "  [LOI] sha256 lech: queue=$SHA256 file=$ACTUAL_SHA" >&2
            rc=97
        fi
    fi
fi

"$PY" -m venv "$VENV"
# Chu y: pip BEN TRONG venv khong bi PEP 668 (EXTERNALLY-MANAGED) chi phoi -
# marker do chi anh huong pip HE THONG, nen KHONG can --break-system-packages
# o day (khac voi setup_vm.sh, noi pip chay truc tiep tren Python he thong).

# 🔧 deviation #3: pre-install setuptools cho CA HAI LOP (khong chi lop doc)
"$VENV/bin/pip" install pip==24.0 setuptools==75.1.0 wheel==0.44.0 \
    > "$OUT/prewarm.log" 2>&1
if [ $? -ne 0 ]; then
    echo "  [canh bao] prewarm setuptools 75.1.0 that bai, thu lai voi 68.*"
    "$VENV/bin/pip" install pip==24.0 "setuptools<69" wheel==0.44.0 \
        >> "$OUT/prewarm.log" 2>&1
fi

# ── T1: BAT 4 LUONG GHI ─────────────────────────────────────────────
# 🔎 PHAT HIEN THUC NGHIEM (chua co trong 05-THIET-KE-THU-TRACE.md): ca 3 cong
# cu bcc can QUYEN ROOT de mo BPF map (CAP_BPF/CAP_SYS_ADMIN), khong chi la
# van de tuong thich kernel nhu nghi ban dau khi thay loi bien dich. Da kiem
# chung: chay voi sudo thi filetop-bpfcc/opensnoop-bpfcc/tcpstates-bpfcc deu
# chay binh thuong tren cung may, cung kernel 6.8. Can cau hinh sudo
# NOPASSWD rieng cho 3 lenh nay cho user dysec (xem trace/README.md).
# 🔎 PHAT HIEN THUC NGHIEM #2: khi stdout la file (khong phai TTY), Python
# chuyen output sang buffer DAY thay vi tung dong - va `stdbuf` KHONG sua
# duoc vi no chi can thiep buffer glibc (C), khong phai buffer noi bo cua
# Python. `timeout` giet tien trinh bang SIGTERM truoc khi Python kip tu
# flush -> du lieu it (nhu tcpstates-bpfcc, chi vai dong) bi MAT HOAN TOAN.//
# filetop/opensnoop thoat nan vi ra qua nhieu du lieu, tu flush nhieu lan.
# Dung dung: PYTHONUNBUFFERED=1 (qua `env`, vi sudoers co the khong cho set
# bien moi truong truc tiep tren dong lenh).
# 🔧 deviation #4 (2026-11-21): DOI cong cu bcc gan xong thay vi `sleep 2` co dinh.
#   Do tren VM 2 vCPU: ca 3 cong cu bien dich BPF ~20 s moi san sang (filetop 19,5 s,
#   opensnoop 20,7 s, tcpstates 20,7 s). Voi sleep 2, pip chay xong truoc khi cong cu
#   nghe duoc, log opensnoop/filetop/tcpstates rong. Cua so W tinh tu luc cong cu san sang;
#   monitor.sh (strace) bat SAU do, giu nguyen thu tu cu: cong cu -> 2 s -> pip.
READY_MAX="${READY_MAX:-90}"
T_LAUNCH=$(date +%s)
timeout $((W + READY_MAX)) sudo env PYTHONUNBUFFERED=1 filetop-bpfcc "$FILETOP_INTERVAL" > "$OUT/${PKG}_filetop_trace.txt"   2>&1 &
timeout $((W + READY_MAX)) sudo env PYTHONUNBUFFERED=1 opensnoop-bpfcc -d "$DOS"         > "$OUT/${PKG}_opensnoop_trace.txt" 2>&1 &
timeout $((W + READY_MAX)) sudo env PYTHONUNBUFFERED=1 tcpstates-bpfcc                   > "$OUT/${PKG}_tcptraces.txt"       2>&1 &
READY=0
for _ in $(seq 1 $((READY_MAX * 10))); do
    if grep -q 'Tracing' "$OUT/${PKG}_filetop_trace.txt" 2>/dev/null        && grep -q '^PID' "$OUT/${PKG}_opensnoop_trace.txt" 2>/dev/null        && grep -q 'SKADDR' "$OUT/${PKG}_tcptraces.txt" 2>/dev/null; then
        READY=1; break
    fi
    sleep 0.1
done
READY_S=$(( $(date +%s) - T_LAUNCH ))
if [ "$READY" = "1" ]; then
    echo "  [bcc san sang sau ${READY_S}s]"
else
    echo "  [canh bao] bcc CHUA san sang sau ${READY_S}s - van chay tiep, HEALTH se bat neu log rong" >&2
fi
T_START=$(date +%s)                      # cua so W bat dau tu day
"$ANALYSIS/monitor.sh" "$PKG" "$OUT" &
sleep 2

# ── T2: CAI DAT ───────────────────────────────────────────────────────
if [ "$CLASS" = "malicious" ]; then
    if [ -z "$ARCHIVE" ] || [ ! -f "$ARCHIVE" ]; then
        echo "  [LOI] goi doc can archive_path hop le, nhan: '$ARCHIVE'" >&2
        rc=97   # 🔧 sua: 2 trung voi ma thoat THAT cua pip (vd BackendUnavailable),
                # gay nham status=bad_input cho loi build binh thuong. Dung 97
                # (khong trung ma thoat chuan cua pip) de phan biet ro rang.
    else
        TARGET="$ARCHIVE"
    fi
else
    TARGET="$PKG"
fi

if [ -z "${rc:-}" ]; then
    # 🔧 cap nhat 2026-11-21 (15-CACH-CAI-DAT.md): doi chieu 100 log tho goi lanh cua tac gia:
    # 58 goi chinh cai tu wheel, 34 tu sdist; dependency luon de pip tu chon. Ban cu ep
    # --no-binary :all: (ca dependency) -> pilot 5/5 goi lanh that bai. Gio chon theo FORCE_SDIST.
    SDIST_FLAG=()
    case "$FORCE_SDIST" in
        1)    SDIST_FLAG=(--no-binary :all:) ;;
        main) [ "$CLASS" = "benign" ] && SDIST_FLAG=(--no-binary "$PKG") ;;   # goi doc von la sdist
    esac
    # Lan 1 nhu tac gia: --no-build-isolation. Lan 2 (BUILD_ISOLATION=1): bo co, nhu lan
    # thu 2-3 trong script cua tac gia (02 dong 142) - pip tu tai hatchling/poetry/... de build.
    ISO_FLAG=(--no-build-isolation)
    [ "$BUILD_ISOLATION" = "1" ] && ISO_FLAG=()
    echo "  [pip] install $TARGET ${SDIST_FLAG[*]} ${ISO_FLAG[*]} --no-cache-dir  (install_mode=$INSTALL_MODE)"
    timeout $((W - 10)) "$VENV/bin/pip" install "$TARGET" \
        "${SDIST_FLAG[@]}" "${ISO_FLAG[@]}" --no-cache-dir \
        2>&1 | tee "$OUT/${PKG}_install_log.txt"
    rc=${PIPESTATUS[0]}   # 🔧 deviation #2: KHONG dung $? (se lay ma cua tee)
fi

# ── T3: CHO HET CUA SO ROI TAT ─────────────────────────────────────────
while [ $(( $(date +%s) - T_START )) -lt "$W" ]; do sleep 1; done
# deviation #5: xem giai thich o cleanup() - sudo pkill TRUOC kill $(jobs -p)
sudo pkill -9 -f 'filetop-bpfcc|opensnoop-bpfcc|tcpstates-bpfcc' 2>/dev/null
kill $(jobs -p) 2>/dev/null
wait 2>/dev/null

# ── T4: DON & GHI SO ───────────────────────────────────────────────────
gzip -1 "$OUT"/strace_output_* 2>/dev/null

case "$rc" in
    0)   status=success ;;
    124) status=timeout ;;
    97)  status=bad_input ;;
    *)   status=failed ;;
esac
DUR=$(( $(date +%s) - T_START ))

. /etc/os-release
PY_VER=$("$PY" -V 2>&1)
PIP_VER=$("$VENV/bin/pip" -V 2>/dev/null | awk '{print $2}')
SETUPTOOLS_VER=$("$VENV/bin/pip" show setuptools 2>/dev/null | awk -F': ' '/^Version/{print $2}')
BCC_VER=$(dpkg -l 2>/dev/null | grep -i bpfcc | head -1 | awk '{print $3}')
STRACE_VER=$(strace --version 2>&1 | head -1 | awk '{print $NF}')
TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)

echo "$PKG,$CLASS,$SOURCE,$SHA256,$ATTEMPT,$status,$rc,$DUR,$VM_NAME,$PRETTY_NAME,$(uname -r),$PY_VER,$PIP_VER,$SETUPTOOLS_VER,$BCC_VER,$STRACE_VER,$TS,$INSTALL_MODE" \
    >> "$MANIFEST"

echo "=== [$PKG] status=$status rc=$rc duration=${DUR}s ==="
