"""Parser 4 - filetop (06-THIET-KE-EXTRACTOR.md muc 6). 9 feature.

🔎 PHAT HIEN THUC NGHIEM (giong parse_opensnoop.py): cot COMM co the chua
KHOANG TRANG (vd tien trinh Firefox/GUI nhu 'StreamTrans #2', 'sqldb:c~lite
#6' lay trace chung voi tien trinh cai goi tren may desktop). Do tren 100
goi mau cua tac gia: 26.256/307.804 dong (8,5%) bi drop vi tach theo \\S+
lam lech cot READS/WRITES sang gia tri khong phai so. Giai phap dung: regex
KHONG THAM LAM cho COMM, chi dung lai khi tim thay DUNG 4 token so (READS,
WRITES, R_Kb, W_Kb) roi 1 ky tu T (R hoac W) ngay truoc FILE."""

import re
from collections import defaultdict

ANSI_RE = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
ROW_RE = re.compile(
    r'^(?P<tid>\d+)\s+(?P<comm>.+?)\s+(?P<reads>\d+)\s+(?P<writes>\d+)\s+'
    r'(?P<rkb>\d+)\s+(?P<wkb>\d+)\s+(?P<t>[RW])\s+(?P<file>.*)$'
)


def _clean_lines(path):
    with open(path, "rt", errors="replace") as f:
        for raw in f:
            line = ANSI_RE.sub("", raw).rstrip("\n")
            if not line.strip():
                continue
            if line.startswith(("Tracing...", "TID")) or " loadavg: " in line:
                continue
            yield line


def parse_filetop(path) -> dict:
    reads = defaultdict(int)
    writes = defaultdict(int)
    rkb = defaultdict(int)
    wkb = defaultdict(int)
    lines_count = defaultdict(int)

    total_reads = total_writes = total_rkb = total_wkb = 0

    for line in _clean_lines(path):
        m = ROW_RE.match(line)
        if not m:
            continue
        comm = m.group("comm")
        r, w, rk, wk = int(m.group("reads")), int(m.group("writes")), \
            int(m.group("rkb")), int(m.group("wkb"))

        reads[comm] += r
        writes[comm] += w
        rkb[comm] += rk
        wkb[comm] += wk
        lines_count[comm] += 1
        total_reads += r
        total_writes += w
        total_rkb += rk
        total_wkb += wk

    def top5(d):
        return ", ".join(name for name, _ in sorted(d.items(), key=lambda kv: -kv[1])[:5])

    return {
        "Total_Reads": total_reads,
        "Total_Writes": total_writes,
        "Total_Read_Data_Transfer": total_rkb,
        "Total_Write_Data_Transfer": total_wkb,
        "Read_Processes": top5(reads),
        "Write_Processes": top5(writes),
        "Read_Data_Transfer_Processes": top5(rkb),
        "Write_Data_Transfer_Processes": top5(wkb),
        "File_Access_Processes": top5(lines_count),
    }
