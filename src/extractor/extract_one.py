"""Gop 5 parser cho MOT goi (06-THIET-KE-EXTRACTOR.md muc 1).

Ho tro 2 cach to chuc file:
  - "flat" (dung cho 270 goi moi, xem 05-THIET-KE-THU-TRACE.md muc 7):
        out/<pkg>/<pkg>_filetop_trace.txt, <pkg>_opensnoop_trace.txt,
            <pkg>_tcptraces.txt, <pkg>_install_log.txt, strace_output_*
  - "by_type" (dung cho bo mau QUT-DV25_Datasets/QUT-DV_Raw_Datasets cua tac
    gia, de doi chieu kiem chung): moi loai log nam trong 1 thu muc rieng.
"""

from pathlib import Path

from .parse_filetop import parse_filetop
from .parse_install import parse_install
from .parse_opensnoop import parse_opensnoop
from .parse_strace import parse_strace
from .parse_tcp import parse_tcp

# gia tri rong theo quy uoc (06 muc 8): so = 0, text = ''
EMPTY_BY_GROUP = {
    "strace": {
        "Total_System_Calls": 0, "Unique_System_Calls": 0, "Unique_System_Calls_List": "",
        **{f"Pattern_{k}": "Unknown" for k in range(1, 11)},
    },
    "opensnoop": {
        "Root_DIR_Installation": 0, "Temporary_DIR_Installation": 0, "Home_DIR_Installation": 0,
        "User_Access": 0, "Sys_Access": 0, "Etc_DIR_Installation": 0, "Other_DIR_Installation": 0,
        "Total_Paths": 0, "Total_Error": 0, "Total_ File_Descriptor": 0,
        "Python_Related_Keywords": 0, "Install_Package_Keywords": 0,
    },
    "tcp": {
        "Local_IP_Address_Access": 0, "Remote_IP_Address_Access": 0,
        "Local_Port_Access": 0, "Remote_Port_Access": 0, "Total_Entries": 0,
        "Unique_C-COMM": 0, "Python_Related_Process": 0, "State_Transition": "{}",
    },
    "filetop": {
        "Total_Reads": 0, "Total_Writes": 0, "Total_Read_Data_Transfer": 0,
        "Total_Write_Data_Transfer": 0, "Read_Processes": "", "Write_Processes": "",
        "Read_Data_Transfer_Processes": "", "Write_Data_Transfer_Processes": "",
        "File_Access_Processes": "",
    },
    "install": {
        "Total_Dependencies": "", "Total_Dependency_Count": 0,
        "Direct_Dependencies": "", "Direct_Dependency_Count": 0,
        "Indirect_Dependencies": "", "Indirect_Dependency_Count": 0,
        "install_status": "unknown",
    },
}

from . import syscall_categories as _sc   # noqa: E402  (bo sung cac cot con lai cua strace)
for _cat in _sc.CATEGORIES:
    EMPTY_BY_GROUP["strace"].setdefault(f"{_cat}_Operations", 0)
    EMPTY_BY_GROUP["strace"].setdefault(f"Unique_{_cat}_Operations", 0)
    EMPTY_BY_GROUP["strace"].setdefault(f"Unique_{_cat}_Operations_List", "")


def extract_one(pkg_dir, pkg_name: str) -> dict:
    """pkg_dir: thu muc chua TAT CA log cua 1 goi (layout 'flat')."""
    pkg_dir = Path(pkg_dir)
    feat = {"Package_Name": pkg_name}

    strace_files = list(pkg_dir.glob("strace_output_*"))
    feat.update(parse_strace(strace_files) if strace_files else EMPTY_BY_GROUP["strace"])

    opensnoop_files = list(pkg_dir.glob("*_opensnoop_trace.txt")) or list(pkg_dir.glob("*opensnoop*.txt"))
    feat.update(parse_opensnoop(opensnoop_files[0]) if opensnoop_files else EMPTY_BY_GROUP["opensnoop"])

    tcp_files = list(pkg_dir.glob("*_tcptraces.txt")) or list(pkg_dir.glob("*tcp*.txt"))
    feat.update(parse_tcp(tcp_files[0]) if tcp_files else EMPTY_BY_GROUP["tcp"])

    filetop_files = list(pkg_dir.glob("*_filetop_trace.txt")) or list(pkg_dir.glob("*filetop*.txt"))
    feat.update(parse_filetop(filetop_files[0]) if filetop_files else EMPTY_BY_GROUP["filetop"])

    install_files = list(pkg_dir.glob("*_install_log.txt")) or list(pkg_dir.glob("*install*.txt"))
    feat.update(parse_install(install_files[0], pkg_name) if install_files else EMPTY_BY_GROUP["install"])

    return feat
