"""Bang phan nhom syscall KHOI PHUC tu du lieu tac gia (06-THIET-KE-EXTRACTOR.md muc 2).

KHONG duoc "sua cho dung" - day la bang "sach giao khoa" cua tac gia, chi phu
68/351 syscall phan biet trong dataset. Dung Y NGUYEN de feature sinh ra cung
phan phoi voi du lieu da train.
"""

SYSCALL_CATEGORIES = {
    "File": {
        "access", "chmod", "chown", "close", "dup2", "fstat", "fsync", "link", "lseek",
        "lstat", "mkdir", "newfstatat", "open", "openat", "read", "readlink", "rename",
        "rmdir", "stat", "symlink", "unlink", "write",
    },
    "Network": {
        "bind", "connect", "getpeername", "getsockname", "getsockopt", "recvfrom",
        "sendto", "setsockopt", "shutdown", "socket",
    },
    "Process_Management": {
        "clone", "execve", "getpgrp", "getpid", "kill", "setsid", "vfork", "wait4",
    },
    "Memory": {
        "brk", "mmap", "mprotect", "mremap", "msync", "munlockall", "munmap",
    },
    "Security": {
        "capget", "faccessat", "fchmodat", "geteuid", "getgid", "getuid",
    },
    "IO": {"ioctl", "poll", "select", "writev"},
    "IPC": {"pipe", "pipe2", "semctl", "semget"},
    "Miscellaneous": {"getrandom", "ptrace", "sysinfo", "uname"},
    "Time": {"clock_gettime", "time"},
    "Filesystem": {"chdir"},
}

CATEGORIES = list(SYSCALL_CATEGORIES.keys())

# tra nguoc: ten syscall -> ten nhom (mot syscall chi thuoc 1 nhom trong bang nay)
CALL_TO_CATEGORY = {
    call: cat for cat, calls in SYSCALL_CATEGORIES.items() for call in calls
}
