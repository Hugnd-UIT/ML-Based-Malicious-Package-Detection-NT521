"""Parser 2 - opensnoop (06-THIET-KE-EXTRACTOR.md muc 4). 12 feature.

🔎 PHAT HIEN THUC NGHIEM: cot COMM co the chua KHOANG TRANG (vd tien trinh
Firefox/GUI nhu 'DNS Res~ver #12', 'Cache2 I/O' lay trace chung voi tien
trinh cai goi) - regex tach theo \\S+ (bo trong 06-THIET-KE-EXTRACTOR.md) lam
roi nhung dong nay. Cat theo VI TRI KY TU CO DINH cung KHONG dung vi PID co
do dai thay doi (5 so vs 6 so) lam lech cot sang phai tren tung dong.
Giai phap dung: regex KHONG THAM LAM cho COMM, chi dung lai khi tim thay
DUNG 2 token so (FD, ERR) ngay truoc PATH - PATH luon bat dau bang '/' hoac
duong dan tuong doi, khong bao gio la token so don le."""

import re

ROW_RE = re.compile(r'^(?P<pid>\d+)\s+(?P<comm>.+?)\s+(?P<fd>-?\d+)\s+(?P<err>\d+)\s+(?P<path>.*)$')

PREFIXES = [
    ("Root_DIR_Installation", "/root"),
    ("Temporary_DIR_Installation", "/tmp"),
    ("Home_DIR_Installation", "/home"),
    ("User_Access", "/usr"),
    ("Sys_Access", "/sys"),
    ("Etc_DIR_Installation", "/etc"),
]


def _classify(path: str) -> str:
    for feat_name, prefix in PREFIXES:
        if path.startswith(prefix):
            return feat_name
    return "Other_DIR_Installation"


def parse_opensnoop(path) -> dict:
    counts = {name: 0 for name, _ in PREFIXES}
    counts["Other_DIR_Installation"] = 0
    total_paths = 0
    total_error = 0
    fds = set()
    python_kw = 0
    install_kw = 0

    with open(path, "rt", errors="replace") as f:
        lines = f.read().splitlines()

    for line in lines:
        m = ROW_RE.match(line)
        if not m:
            continue
        fd, err, p = m.group("fd"), m.group("err"), m.group("path")
        # 🔎 PHAT HIEN THUC NGHIEM: header "PID COMM FD ERR PATH" bi dinh vao
        # PATH cua mot vai dong (KHONG CHI dong dau file - da do 3 lan trong 1
        # file mau, khong phai 1 lan nhu 06-THIET-KE-EXTRACTOR.md muc 4.1 gia
        # dinh). Du lieu cua tac gia KHONG loai bo cac dong nay - chung duoc
        # dem binh thuong va roi vao Other_DIR_Installation (khong khop prefix
        # nao). Giu nguyen (khong skip) de khop Total_Paths cua CSV goc.
        total_paths += 1
        if err != "0":
            total_error += 1
        fds.add(fd)
        if "python" in p:
            python_kw += 1
        if "site-packages" in p or "dist-packages" in p:
            install_kw += 1
        counts[_classify(p)] += 1

    feat = dict(counts)
    feat["Total_Paths"] = total_paths
    feat["Total_Error"] = total_error
    feat["Total_ File_Descriptor"] = len(fds)
    feat["Python_Related_Keywords"] = python_kw
    feat["Install_Package_Keywords"] = install_kw
    return feat
