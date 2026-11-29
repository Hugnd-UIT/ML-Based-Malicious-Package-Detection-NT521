"""Parser 1 - strace (06-THIET-KE-EXTRACTOR.md muc 3). 33 SysCall + 10 Pattern = 43 feature.

Pattern_1..5: da kiem chung khop 5/5 dung thu tu tren goi 1337x (xem muc 3.4).
Pattern_6..10: quy tac TU DINH NGHIA (muc 3.5) - ghi ro la deviation, khong co
moc doi chieu.
"""

import gzip
import re
from collections import Counter

from .syscall_categories import CATEGORIES, CALL_TO_CATEGORY

LINE_RE = re.compile(
    r'^(?P<ts>\d{2}:\d{2}:\d{2})(?:\.\d+)?\s+'
    r'(?P<call>[a-z_][a-z_0-9]*)\('
    r'(?P<args>.*)\)\s*=\s*'
    r'(?P<ret>-?\d+|\?|0x[0-9a-f]+)'
    r'(?:\s+(?P<err>E[A-Z0-9_]+))?'
)
RESUMED_RE = re.compile(
    r'^(?P<ts>\d{2}:\d{2}:\d{2})(?:\.\d+)?\s+<\.\.\.\s+(?P<call>[a-z_][a-z_0-9]*)\s+resumed>'
    r'.*\)\s*=\s*(?P<ret>-?\d+|\?|0x[0-9a-f]+)(?:\s+(?P<err>E[A-Z0-9_]+))?'
)
UNFINISHED_MARK = '<unfinished ...>'
SIG_RE = re.compile(r'^\d{2}:\d{2}:\d{2}(?:\.\d+)?\s+---')
EXIT_RE = re.compile(r'^\d{2}:\d{2}:\d{2}(?:\.\d+)?\s+\+\+\+')

FILE_ERRORS = {"ENOENT", "EACCES", "EPERM", "EISDIR", "ENOTDIR"}
FD_OPENERS = {"openat": "file", "open": "file", "pipe2": "pipe", "pipe": "pipe",
              "socket": "sock", "dup": "fd", "dup2": "fd", "dup3": "fd",
              "accept": "sock", "accept4": "sock"}

FIRST_INT_RE = re.compile(r'-?\d+')


FILENAME_RE = re.compile(r'strace_output_(\d+)\.(\d+)(?:\.gz)?$')


def select_main_file(file_paths):
    """🔎 PHAT HIEN THUC NGHIEM (khong co trong 06-THIET-KE-EXTRACTOR.md ban dau):
    ten file la `strace_output_<basepid>.<tid>`. Khi mot goi sinh NHIEU file
    (tien trinh con do `-f -ff`), gia tri Total_System_Calls/Unique_System_Calls/
    Pattern_1..5 trong CSV cua tac gia CHI tinh tren file "chinh" - noi
    basepid == tid (tien trinh duoc strace -p <pid> truc tiep), KHONG cong don
    voi cac file con.

    Da xac minh tren 3 goi mau co nhieu file (1337x: 17 file, screenshotter:
    nhieu file) - lay dung file nay cho Total_System_Calls/Unique_System_Calls
    khop CHINH XAC voi CSV; cong don tat ca file cho ra so sai lech hang chuc
    lan (vd screenshotter: 846,896 thay vi 179,679).

    Tra ve list 1 phan tu (file chinh) neu tim duoc, nguoc lai tra ve nguyen
    file_paths (fallback, kem canh bao) - vd ten file khong theo dung quy uoc.
    """
    file_paths = list(file_paths)
    if len(file_paths) <= 1:
        return file_paths

    candidates = []
    for p in file_paths:
        m = FILENAME_RE.search(str(p))
        if m and m.group(1) == m.group(2):
            candidates.append(p)

    if len(candidates) == 1:
        return candidates
    if len(candidates) > 1:
        # 🔎 nhieu tien trinh top-level tu-tham-chieu (basepid==tid) trong cung
        # 1 goi (vd retry/subprocess build-isolation cua pip). Da kiem tren 4
        # goi mau co tinh huong nay: 3/4 lan CSV cua tac gia khop voi file co
        # PID LON HON (vd bitcooinlib: 19 dong vs 17787 dong, ground truth =
        # 17787 = pid lon hon); 1/4 lan (aihottp) khop file pid NHO hon. Day la
        # heuristic da so, KHONG phai quy tac tim thay tuyet doi - ghi ro la
        # deviation, sai o mot thieu so truong hop nhu da do.
        candidates.sort(key=lambda p: int(FILENAME_RE.search(str(p)).group(1)), reverse=True)
        return [candidates[0]]
    print(f"[canh bao] khong tim duoc file 'chinh' theo quy uoc trong {file_paths!r}, "
          f"dung toan bo (co the sai lech Total_System_Calls)")
    return file_paths


def _open_text(path):
    path = str(path)
    if path.endswith(".gz"):
        return gzip.open(path, "rt", errors="replace")
    return open(path, "rt", errors="replace")


def parse_one_file(path):
    """Tra ve list dict {'call','ret','err','args'} dung THU TU xuat hien trong file."""
    calls = []
    with _open_text(path) as f:
        for line in f:
            if UNFINISHED_MARK in line:
                continue   # bo unfinished, chi dem resumed (muc 3.2)
            if SIG_RE.match(line) or EXIT_RE.match(line):
                continue
            m = RESUMED_RE.match(line)
            if not m:
                m = LINE_RE.match(line)
            if not m:
                continue
            calls.append({
                "call": m.group("call"),
                "ret": m.group("ret"),
                "err": m.group("err"),
                "args": m.group("args") or "",
            })
    return calls


def _first_int_arg(args: str):
    first_tok = args.split(",", 1)[0].strip()
    m = FIRST_INT_RE.match(first_tok)
    return int(m.group()) if m else None


def _ngrams_per_file(calls, n):
    names = [c["call"] for c in calls]
    return [tuple(names[i:i + n]) for i in range(len(names) - n + 1)]


def _error_state(window):
    err = window[-1]["err"]
    return f"error={err}" if err in FILE_ERRORS else "no-error"


def _fd_state(window, fdtable):
    last = window[-1]
    fd = _first_int_arg(last["args"])
    if fd is None:
        return "no-fd"
    if fd == 0:
        return "stdin"
    if fd == 1:
        return "stdout"
    if fd == 2:
        return "stderr"
    return "%s-fd" % fdtable.get(fd, "no")


def _advanced_grams_per_file(calls, n=3):
    """3-gram + trang thai loi + trang thai fd (muc 3.5, TU DINH NGHIA)."""
    fdtable = {}
    out = []
    for i, c in enumerate(calls):
        call = c["call"]
        if call in FD_OPENERS:
            ret = c["ret"]
            try:
                fd = int(ret)
                if fd >= 0:
                    fdtable[fd] = FD_OPENERS[call]
            except ValueError:
                pass
        elif call == "close":
            fd = _first_int_arg(c["args"])
            fdtable.pop(fd, None)

        if i >= n - 1:
            window = calls[i - n + 1:i + 1]
            gram = tuple(x["call"] for x in window)
            out.append(gram + (_error_state(window), _fd_state(window, dict(fdtable))))
    return out


def parse_strace(file_paths, use_all_files: bool = False) -> dict:
    """file_paths: list duong dan strace_output_* cua MOT goi (co the .gz).

    use_all_files=False (mac dinh, DA KIEM CHUNG khop CSV tac gia): chi dung
    file "chinh" (basepid==tid trong ten file) qua select_main_file() - xem
    docstring cua ham do de biet ly do.
    use_all_files=True: cong don TAT CA file (hanh vi mo ta ban dau trong
    06-THIET-KE-EXTRACTOR.md muc 3.1, KHONG khop CSV khi co file con).

    Moi file con lai (sau khi chon) xu ly RIENG, giu thu tu trong file, roi
    cong don cac n-gram/counter giua cac file duoc chon."""
    if not use_all_files:
        file_paths = select_main_file(file_paths)

    feat = {}

    all_calls_ordered = []          # thu tu xuat hien lan dau, gop tat ca file
    seen_calls = set()
    total = 0
    gram3_counter = Counter()
    adv_gram_counter = Counter()

    cat_total = {c: 0 for c in CATEGORIES}
    cat_seen_ordered = {c: [] for c in CATEGORIES}
    cat_seen_set = {c: set() for c in CATEGORIES}

    for path in sorted(file_paths):
        calls = parse_one_file(path)
        total += len(calls)

        for c in calls:
            name = c["call"]
            if name not in seen_calls:
                seen_calls.add(name)
                all_calls_ordered.append(name)
            cat = CALL_TO_CATEGORY.get(name)
            if cat is not None:
                cat_total[cat] += 1
                if name not in cat_seen_set[cat]:
                    cat_seen_set[cat].add(name)
                    cat_seen_ordered[cat].append(name)

        gram3_counter.update(_ngrams_per_file(calls, 3))
        adv_gram_counter.update(_advanced_grams_per_file(calls, 3))

    feat["Total_System_Calls"] = total
    feat["Unique_System_Calls"] = len(seen_calls)
    feat["Unique_System_Calls_List"] = ", ".join(all_calls_ordered)

    for cat in CATEGORIES:
        feat[f"{cat}_Operations"] = cat_total[cat]
        feat[f"Unique_{cat}_Operations"] = len(cat_seen_set[cat])
        feat[f"Unique_{cat}_Operations_List"] = ", ".join(cat_seen_ordered[cat])

    if total < 3:
        for k in range(1, 11):
            feat[f"Pattern_{k}"] = "Unknown"
        return feat

    top5 = gram3_counter.most_common(5)
    for k in range(1, 6):
        feat[f"Pattern_{k}"] = " -> ".join(top5[k - 1][0]) if k <= len(top5) else "Unknown"

    top5_adv = adv_gram_counter.most_common(5)
    for k in range(6, 11):
        i = k - 6
        if i < len(top5_adv):
            gram = top5_adv[i][0]
            feat[f"Pattern_{k}"] = " -> ".join(str(x) for x in gram)
        else:
            feat[f"Pattern_{k}"] = "Unknown"

    return feat
