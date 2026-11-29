#!/bin/bash
# Chuan bi 1 VM de thu trace - chay 1 LAN duy nhat sau khi tao VM.
# Dac ta: ../../05-THIET-KE-THU-TRACE.md muc 5.
#
# Dung CHUNG cho ca VM-M (goi doc) va VM-B (goi lanh). Theo QD-1 (file 10)
# CA HAI deu la Ubuntu 24.04 + python3.12. Ubuntu 20.04 + python3.8 chi dung
# khi phai lam Run B (10 muc 2.6). Script TU PHAT HIEN ban Ubuntu qua
# /etc/os-release de chon dung co --break-system-packages.
#
# Chay: sudo bash setup_vm.sh
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "Can chay bang sudo/root" >&2
    exit 1
fi

. /etc/os-release
echo "He dieu hanh: $PRETTY_NAME"

apt-get update
apt-get install -y bpfcc-tools "linux-headers-$(uname -r)" "linux-tools-$(uname -r)" strace python3-venv \
    iptables wget

# Python3.12/Ubuntu 24.04 (PEP 668) can --break-system-packages cho pip o
# muc he thong; Ubuntu 20.04 khong co co nay.
BREAK_FLAG=""
if dpkg --compare-versions "$VERSION_ID" ge 23.04 2>/dev/null; then
    BREAK_FLAG="--break-system-packages"
fi

python3 -m pip install --upgrade pip virtualenv $BREAK_FLAG || true

# Tai khoan DUY NHAT, cung ten tren moi VM (05 muc 5.1)
if ! id dysec &>/dev/null; then
    useradd -m -s /bin/bash dysec
fi
mkdir -p /home/dysec/analysis/{archives,wheelhouse,env,out}
chown -R dysec:dysec /home/dysec/analysis

echo
echo "=== Ghi lai vao manifest (dan tay vao version.txt) ==="
{
    echo "os_release=$PRETTY_NAME"
    echo "kernel=$(uname -r)"
    echo "python3=$(python3 -V 2>&1)"
    echo "pip3=$(python3 -m pip -V 2>&1)"
    echo "strace=$(strace --version 2>&1 | head -1)"
    echo "bcc=$(dpkg -l | grep -i bpfcc | awk '{print $2, $3}')"
} | tee /home/dysec/analysis/version.txt

echo
echo "Xong. Kiem tra them (lam tay):"
echo "  Ca hai VM (QD-1) : /usr/bin/python3.12 -V  -> ky vong Python 3.12.x"
echo "  (chi Run B tren 20.04: /usr/bin/python3.8 -V -> Python 3.8.10)"
echo "Sau do copy trace_one.sh, monitor.sh, run_batch.sh, vm_extract.py, netguard.sh"
echo "va thu muc extractor/ vao /home/dysec/analysis/ (xem trace/README.md muc 1)."
