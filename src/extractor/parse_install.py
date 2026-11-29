"""Parser 5 - install log (06-THIET-KE-EXTRACTOR.md muc 7). 6 feature + 1 cot phu (install_status)."""

import re

RE_COLLECT = re.compile(
    r'^\s*Collecting\s+(?P<spec>\S+(?:[<>=!~,][^\s(]+)?)(?:\s+\(from\s+(?P<from>[^)]+)\))?')
RE_SUCCESS = re.compile(r'^Successfully installed\s+(?P<pkgs>.+)$')

ARCHIVE_EXT_RE = re.compile(r'\.(tar\.gz|tar\.bz2|zip|whl|tar)$', re.IGNORECASE)
VERSION_SUFFIX_RE = re.compile(r'-\d[\w.]*$')
BASE_BEFORE_OP_RE = re.compile(r'^[^<>=!~,\s]+')


def normalize_pep503(name: str) -> str:
    return re.sub(r'[-_.]+', '-', name).lower()


def guess_dist_name(package_name: str) -> str:
    """Suy tu ten file (vd 'aaiohttp-0.1.tar.gz') ra ten goi 'aaiohttp' de so sanh
    PEP503 voi 'from <X>' trong log. Goi lanh thuong da la ten tran (khong doi)."""
    name = package_name
    if name.startswith("./"):
        name = name[2:]
    name = ARCHIVE_EXT_RE.sub("", name)
    m = VERSION_SUFFIX_RE.search(name)
    if m:
        name = name[: m.start()]
    return normalize_pep503(name)


def _base_before_operator(s: str) -> str:
    """'1337z==4.4.7' -> '1337z' ; 'beautifulsoup4<5.0.0,>=4.12.3' -> 'beautifulsoup4'."""
    m = BASE_BEFORE_OP_RE.match(s.strip())
    return normalize_pep503(m.group()) if m else normalize_pep503(s.strip())


def _detect_status(text: str) -> str:
    if "Successfully installed" in text:
        return "success"
    if "FileNotFoundError" in text and "setup.py" in text:
        return "missing_setup"
    # build backend khong co trong venv (vd hatchling/flit/poetry) do --no-build-isolation
    # (09 muc 3 #1) - phai dat TRUOC build_failed vi log loai nay cung co the chua
    # 'subprocess-exited-with-error'
    if "BackendUnavailable" in text or (
            "ModuleNotFoundError" in text and "No module named" in text
            and ("build_meta" in text or "hatchling" in text or "flit" in text
                 or "poetry" in text or "pyproject_hooks" in text)):
        return "build_backend_missing"
    if "error: subprocess-exited-with-error" in text or "Failed building wheel" in text:
        return "build_failed"
    if "No matching distribution found" in text:
        return "no_distribution"
    return "unknown"


def parse_install(path, package_name: str = "") -> dict:
    with open(path, "rt", errors="replace") as f:
        text = f.read()
    lines = text.splitlines()

    target = guess_dist_name(package_name) if package_name else None

    direct, indirect, total_deps = [], [], []

    for line in lines:
        m = RE_COLLECT.match(line)
        if not m:
            continue
        spec, frm = m.group("spec"), m.group("from")
        if frm:
            frm_base = _base_before_operator(frm)
            if target and frm_base == target:
                direct.append(spec)
            else:
                indirect.append(spec)
        else:
            direct.append(spec)   # khong co "(from ...)" -> coi la direct (muc 7.2)

    # 🔎 PHAT HIEN THUC NGHIEM: Total_Dependencies la danh sach THO tu dong
    # "Successfully installed", KHONG loai goi dich. Da kiem chung tren
    # 'aaiohttp-0.1.tar.gz' (0 dependency thuc) - CSV cua tac gia van ghi
    # Total_Dependency_Count=1, Total_Dependencies="aaiohttp-0.1;" (chinh no).
    # 4033/7125 goi doc co Total_Dependency_Count=0 KHONG phai vi loai duoc
    # chinh no, ma vi dong "Successfully installed" khong xuat hien (cot la
    # NaN trong CSV goc) - khac han gia thuyet "loai gia dich" ban dau trong
    # 06-THIET-KE-EXTRACTOR.md muc 7.2.
    for line in lines:
        m = RE_SUCCESS.match(line)
        if not m:
            continue
        total_deps.extend(m.group("pkgs").split())

    def join(items):
        return ("; ".join(items) + ";") if items else ""

    return {
        "Total_Dependencies": join(total_deps),
        "Total_Dependency_Count": len(total_deps),
        "Direct_Dependencies": join(direct),
        "Direct_Dependency_Count": len(direct),
        "Indirect_Dependencies": join(indirect),
        "Indirect_Dependency_Count": len(indirect),
        "install_status": _detect_status(text),
    }
