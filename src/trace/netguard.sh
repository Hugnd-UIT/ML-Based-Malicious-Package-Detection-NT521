#!/bin/bash
# Chan goi doc di vao mang LAN / host, VAN GIU Internet (11-KE-HOACH-CHAY.md muc 3.3).
# Ly do khong dung Host-only: goi khai dependency that (vd aiotoolsbox) can tai tu
# PyPI; cat Internet thi trace doi han (install fail) so voi du lieu train.
#
# Dung (chay bang ADMIN cua VM, KHONG phai user dysec):
#   sudo bash netguard.sh on <HOST_IP>    bat luat, chi cho SSH tu HOST_IP
#   sudo bash netguard.sh status          in luat + tu kiem
#   sudo bash netguard.sh off             go luat
#
# Bat TRUOC khi tao snapshot sach, va luu bang netfilter-persistent (neu co) de
# luat con sau khi reboot / quay snapshot loai "production" (khong luu RAM).
# KHONG cho dysec quyen sudo chay script nay (goi doc chay bang dysec se tu go
# luat duoc). run_remote.sh chi kiem luat qua 1 lenh doc-chi trong sudoers:
#   dysec ALL=(root) NOPASSWD: /usr/sbin/iptables -S DYSEC_OUT
# (luu y: sudoers so khop CA tham so, nen dysec chi chay dung lenh doc do.)
set -euo pipefail

ACTION="${1:-status}"
HOST_IP="${2:-}"

PRIVATE_NETS="10.0.0.0/8 172.16.0.0/12 192.168.0.0/16 169.254.0.0/16 100.64.0.0/10 224.0.0.0/4 240.0.0.0/4"

if [ "$(id -u)" -ne 0 ]; then echo "Can sudo/root" >&2; exit 1; fi

upstream_dns() {
    # DNS that ma systemd-resolved hoi (resolv.conf thuong chi tro 127.0.0.53)
    { resolvectl dns 2>/dev/null | grep -oE '([0-9]{1,3}\.){3}[0-9]{1,3}'
      grep -E '^nameserver' /etc/resolv.conf | awk '{print $2}' | grep -vE '^127\.'; } | sort -u
}

remove_rules() {
    iptables  -D OUTPUT -j DYSEC_OUT 2>/dev/null || true
    iptables  -D INPUT  -j DYSEC_IN  2>/dev/null || true
    ip6tables -D OUTPUT -j DYSEC_OUT6 2>/dev/null || true
    ip6tables -D INPUT  -j DYSEC_IN6  2>/dev/null || true
    for c in DYSEC_OUT DYSEC_IN; do iptables -F $c 2>/dev/null || true; iptables -X $c 2>/dev/null || true; done
    for c in DYSEC_OUT6 DYSEC_IN6; do ip6tables -F $c 2>/dev/null || true; ip6tables -X $c 2>/dev/null || true; done
}

case "$ACTION" in
on)
    [ -n "$HOST_IP" ] || { echo "Dung: sudo bash netguard.sh on <HOST_IP>" >&2; exit 1; }
    remove_rules

    # ---- IPv4 ra ngoai ----
    iptables -N DYSEC_OUT
    iptables -A DYSEC_OUT -o lo -j ACCEPT
    iptables -A DYSEC_OUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT   # tra loi SSH tu host
    iptables -A DYSEC_OUT -p udp --sport 68 --dport 67 -j ACCEPT                  # DHCP gia han IP
    for ns in $(upstream_dns); do
        iptables -A DYSEC_OUT -d "$ns" -p udp --dport 53 -j ACCEPT
        iptables -A DYSEC_OUT -d "$ns" -p tcp --dport 53 -j ACCEPT
    done
    for net in $PRIVATE_NETS; do
        iptables -A DYSEC_OUT -d "$net" -j REJECT
    done
    iptables -A DYSEC_OUT -j ACCEPT          # con lai = Internet cong khai: cho qua
    iptables -I OUTPUT 1 -j DYSEC_OUT

    # ---- IPv4 vao trong: chi SSH tu host ----
    iptables -N DYSEC_IN
    iptables -A DYSEC_IN -i lo -j ACCEPT
    iptables -A DYSEC_IN -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
    iptables -A DYSEC_IN -s "$HOST_IP" -p tcp --dport 22 -j ACCEPT
    iptables -A DYSEC_IN -p udp --sport 67 --dport 68 -j ACCEPT
    iptables -A DYSEC_IN -m conntrack --ctstate NEW -j DROP
    iptables -I INPUT 1 -j DYSEC_IN

    # ---- IPv6: chan het tru loopback ----
    ip6tables -N DYSEC_OUT6
    ip6tables -A DYSEC_OUT6 -o lo -j ACCEPT
    ip6tables -A DYSEC_OUT6 -j REJECT
    ip6tables -I OUTPUT 1 -j DYSEC_OUT6
    ip6tables -N DYSEC_IN6
    ip6tables -A DYSEC_IN6 -i lo -j ACCEPT
    ip6tables -A DYSEC_IN6 -j DROP
    ip6tables -I INPUT 1 -j DYSEC_IN6

    if command -v netfilter-persistent >/dev/null; then
        netfilter-persistent save
        echo "Da luu luat (netfilter-persistent)."
    else
        echo "[canh bao] chua co netfilter-persistent: luat MAT sau reboot."
        echo "           apt-get install -y iptables-persistent  roi chay lai 'on'."
    fi
    echo "Da bat. DNS cho phep: $(upstream_dns | tr '\n' ' ')"
    echo "Kiem tiep: sudo bash netguard.sh status   (va thu ssh tu host lai)"
    ;;
off)
    remove_rules
    command -v netfilter-persistent >/dev/null && netfilter-persistent save || true
    echo "Da go luat."
    ;;
status)
    if ! iptables -S DYSEC_OUT >/dev/null 2>&1; then
        echo "NETGUARD OFF"; exit 2
    fi
    iptables -S DYSEC_OUT; iptables -S DYSEC_IN; ip6tables -S DYSEC_OUT6
    echo "--- tu kiem ---"
    GW=$(ip route | awk '/^default/{print $3; exit}')
    if [ -n "$GW" ] && timeout 3 bash -c "</dev/tcp/$GW/80" 2>/dev/null; then
        echo "LOI: van ket noi duoc gateway $GW:80"; exit 1
    else
        echo "ok: khong mo duoc ket noi moi toi gateway $GW (LAN)"
    fi
    if timeout 5 bash -c "</dev/tcp/pypi.org/443" 2>/dev/null; then
        echo "ok: van ra Internet (pypi.org:443)"
    else
        echo "CANH BAO: khong ra duoc pypi.org:443 - kiem DNS/route"
    fi
    echo "NETGUARD ON"
    ;;
*)
    echo "Dung: sudo bash netguard.sh on <HOST_IP> | off | status" >&2; exit 1 ;;
esac
