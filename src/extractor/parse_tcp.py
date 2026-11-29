"""Parser 3 - tcpstates (06-THIET-KE-EXTRACTOR.md muc 5). 8 feature.

Dung parser DUNG (tach theo token bang regex - xem ghi chu o ROW_RE), KHONG
tai lap loi parse cua tac gia o State_Transition (xem muc 5.3 - ghi ro la
deviation co chu dich).
"""

import re
from collections import Counter

# Dinh dang dong (theo dong header cua tcpstates-bpfcc):
# SKADDR           C-PID C-COMM     LADDR           LPORT RADDR           RPORT OLDSTATE    -> NEWSTATE    MS
#
# GIA CO (khong phai va loi): ban truoc cat theo VI TRI KY TU CO DINH. Da kiem
# chung ban cat co dinh cho ket qua DUNG tren toan bo du lieu hien co - so sanh
# ca 8 feature tren 470 file (270 goi Run B + 200 goi log tho cua tac gia):
# 0 file khac nhau. Doi sang regex theo token vi hai ly do phong xa:
#   1. Cot C-PID chi rong 6 ky tu; neu PID >= 7 chu so thi bcc in tran ra va
#      moi cot phia sau bi day sang phai -> cat co dinh se sai.
#   2. C-COMM co the chua khoang trang (tien trinh GUI/nen) - da gap that o
#      parse_opensnoop.py va parse_filetop.py tren log cua tac gia.
# Mau dung KHONG THAM LAM cho C-COMM, neo vao cac truong so va mui ten "->".
ROW_RE = re.compile(
    r'^(?P<SKADDR>\S+)\s+(?P<CPID>\d+)\s+(?P<CCOMM>.+?)\s+'
    r'(?P<LADDR>\S+)\s+(?P<LPORT>\d+)\s+(?P<RADDR>\S+)\s+(?P<RPORT>\d+)\s+'
    r'(?P<OLDSTATE>\S+)\s+->\s+(?P<NEWSTATE>\S+)\s+(?P<MS>[\d.]+)\s*$'
)

_KEYS = ("SKADDR", "C-PID", "C-COMM", "LADDR", "LPORT", "RADDR", "RPORT",
         "OLDSTATE", "NEWSTATE", "MS")


def _split_row(line):
    """Tra ve dict cac truong, hoac None neu dong khong dung dinh dang."""
    m = ROW_RE.match(line)
    if not m:
        return None
    g = m.groupdict()
    return {
        "SKADDR": g["SKADDR"], "C-PID": g["CPID"], "C-COMM": g["CCOMM"],
        "LADDR": g["LADDR"], "LPORT": g["LPORT"], "RADDR": g["RADDR"],
        "RPORT": g["RPORT"], "OLDSTATE": g["OLDSTATE"],
        "NEWSTATE": g["NEWSTATE"], "MS": g["MS"],
    }


def parse_tcp(path) -> dict:
    with open(path, "rt", errors="replace") as f:
        lines = f.read().splitlines()

    rows = [l for l in lines if l.strip() and not l.startswith("SKADDR")]

    laddr, raddr, lport, rport, ccomm = set(), set(), set(), set(), set()
    python_proc = 0
    transitions = Counter()

    for line in rows:
        r = _split_row(line)
        if r is None:
            continue   # dong khong dung dinh dang, bo qua
        laddr.add(r["LADDR"])
        raddr.add(r["RADDR"])
        lport.add(r["LPORT"])
        rport.add(r["RPORT"])
        ccomm.add(r["C-COMM"])
        comm_lower = r["C-COMM"].lower()
        if "pip" in comm_lower or "python" in comm_lower:
            python_proc += 1
        transitions[f"{r['OLDSTATE']} -> {r['NEWSTATE']}"] += 1

    state_dict = dict(transitions.most_common())

    return {
        "Local_IP_Address_Access": len(laddr),
        "Remote_IP_Address_Access": len(raddr),
        "Local_Port_Access": len(lport),
        "Remote_Port_Access": len(rport),
        "Total_Entries": len(rows),
        "Unique_C-COMM": len(ccomm),
        "Python_Related_Process": python_proc,
        "State_Transition": str(state_dict),
    }
