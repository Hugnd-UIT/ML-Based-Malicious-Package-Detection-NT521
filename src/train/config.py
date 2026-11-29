"""Cau hinh chung cho pipeline train/inference DySec tai lap.

Nguon dac ta: ../04-BANG-36-FEATURE.md (36 cot) va ../07-THIET-KE-TRAIN-INFERENCE.md
(cau hinh train/inference). Khong doi thu tu NUM_COLS / TEXT_COLS sau khi da
train mot artifact - xem canh bao trong 07 muc 4.2.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # .../SanPhamTaiLap
PROJECT_ROOT = ROOT.parent                               # .../TaiLapDySec
DATA_DIR = PROJECT_ROOT / "QUT-DV25_Processed_Datasets"
ARTIFACT_DIR = ROOT / "artifacts"
RESULTS_DIR = ROOT / "results"
LOG_DIR = ROOT / "logs"

for d in (ARTIFACT_DIR, RESULTS_DIR, LOG_DIR):
    d.mkdir(parents=True, exist_ok=True)

FILE_GROUPS = ["Filetop", "Install", "Opensnoop", "Pattern", "SysCall", "TCP"]

KEY = "Package_Name"     # khoa ghep 6 CSV - PHAI drop truoc khi train
LABEL = "Level"           # 1 = malicious, 0 = benign

# 22 cot SO - thu tu co dinh (04 muc 8 / 07 muc 4.2)
NUM_COLS = [
    "Total_Read_Data_Transfer", "Total_Write_Data_Transfer",                     # Filetop   2
    "Total_Dependency_Count", "Direct_Dependency_Count",
    "Indirect_Dependency_Count",                                                 # Install   3
    "Root_DIR_Installation", "Temporary_DIR_Installation",
    "Home_DIR_Installation", "User_Access", "Sys_Access",
    "Etc_DIR_Installation", "Other_DIR_Installation",                            # Opensnoop 7
    "Local_IP_Address_Access", "Remote_IP_Address_Access",
    "Local_Port_Access", "Remote_Port_Access",                                   # TCP       4
    "IO_Operations", "File_Operations", "Network_Operations",
    "Time_Operations", "Security_Operations",
    "Process_Management_Operations",                                            # SysCall   6
]

# 14 cot TEXT - thu tu co dinh, LA HOP DONG (xem 07 muc 4.2)
TEXT_COLS = [
    "Pattern_1", "Pattern_2", "Pattern_3", "Pattern_4", "Pattern_5",
    "Pattern_6", "Pattern_7", "Pattern_8", "Pattern_9", "Pattern_10",            # Pattern  10
    "State_Transition",                                                         # TCP       1
    "Read_Processes", "Write_Processes", "File_Access_Processes",               # Filetop   3
]

assert len(NUM_COLS) == 22
assert len(TEXT_COLS) == 14
assert len(NUM_COLS) + len(TEXT_COLS) == 36

# Nhom bi loai theo tung thi nghiem (07 muc 9)
TCP_NUM_COLS = ["Local_IP_Address_Access", "Remote_IP_Address_Access",
                "Local_Port_Access", "Remote_Port_Access"]
TCP_TEXT_COLS = ["State_Transition"]
INSTALL_NUM_COLS = ["Total_Dependency_Count", "Direct_Dependency_Count",
                     "Indirect_Dependency_Count"]
FILETOP_TEXT_COLS = ["Read_Processes", "Write_Processes", "File_Access_Processes"]

RANDOM_STATE = 42
TEST_SIZE_TEMP = 0.30     # 70 / 15 / 15
VAL_SIZE_OF_TEMP = 0.50

# Sieu tham so theo BAI BAO (07 muc 2.3) - dung cho E0/E1/E2/E3
MODEL_PARAMS_PAPER = {
    "RF": dict(n_estimators=100, max_depth=8, random_state=RANDOM_STATE),
    "DT": dict(max_depth=8, min_samples_split=10, random_state=RANDOM_STATE),
    "SVM": dict(kernel="linear", probability=True, random_state=RANDOM_STATE),
    "GB": dict(n_estimators=100, max_depth=5, learning_rate=0.1,
                random_state=RANDOM_STATE),
}

# Sieu tham so theo REPO cong bo (dung rieng cho E4)
MODEL_PARAMS_REPO = {
    "RF": dict(n_estimators=10, max_depth=10, random_state=RANDOM_STATE),
}

NGRAM_RANGE = (2, 3)

# Sua loi Excel auto-format: 1 goi ten toan chu so (vd. goi test/troll) bi mot
# trong 6 CSV luu lai duoi dang khoa hoc (vd. file Filetop). Phat hien khi join
# bi thieu 1 dong o ca 5 file khac so voi Filetop.
NAME_FIXES = {
    "5.35E+15": "5345345345345345",
}

EXPECTED_ROWS = 14271
EXPECTED_LABEL_COUNTS = {1: 7127, 0: 7144}
EXPECTED_PATTERN_NGRAM_DIMS = 1473          # 07 muc 11, buoc 2
PAPER_RF_TEST_ACC = 0.9599                   # moc doi chieu E0-leak
