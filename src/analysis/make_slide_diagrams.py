"""Ve cac SO DO co so lieu cho slide NT230 (slide 4, 5, 8, 9), cung bang mau/phong chu voi make_slide_charts.py.
Moi con so doc truc tiep tu file (manifest, dataset, strata_ttp.csv, strata.csv), khong go tay.
Chay: python -m analysis.make_slide_diagrams --out <thu muc>
"""
import argparse
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pandas as pd

from .make_slide_charts import (SURFACE, INK, INK2, GRID, BLUE, ORANGE, VIOLET, GRAY, RES, RUNS, W, H)

PANEL, EDGE = "#f3f2ee", "#c9c7bf"
plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "figure.facecolor": SURFACE, "savefig.facecolor": SURFACE})


def canvas():
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56.25)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text="", fc=PANEL, ec=EDGE, fs=13, bold=False, ls="-", color=INK, lw=1.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.1", fc=fc, ec=ec, lw=lw, ls=ls))
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=color,
                fontweight="bold" if bold else "normal", linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, color=INK2, lw=2.2, ls="-"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0, mutation_scale=18))


def line(ax, xs, ys, color=INK2, lw=2.2, ls="-"):
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle="butt")


def save(fig, out, name):
    fig.savefig(out / f"{name}.png", dpi=200)
    fig.savefig(out / f"{name}.svg")
    plt.close(fig)
    print("ve", name)


def facts():
    f = {}
    sp = pp = both = none = 0
    for p in (RUNS / "runB_malicious" / "out").glob("*/*_install_log.txt"):
        t = p.read_text(errors="ignore")
        a, b = "setup.py" in t, "pyproject.toml" in t
        if a and b:
            both += 1
        elif a:
            sp += 1
        elif b:
            pp += 1
        else:
            none += 1
    f.update(setup=sp, pyproject=pp, both=both, none=none, n_mal=sp + pp + both + none)
    t = pd.read_csv(RES / "strata_ttp.csv")
    t = t[t.run == "runB"].set_index("nhom")
    f["typo"], f["combo"] = int(t.loc["typosquat", "n"]), int(t.loc["combosquat", "n"])
    f["conf"] = int(t.loc["dependency confusion (version>=99)", "n"])
    f["poc"] = int(t.loc["PoC/CTF (theo ten)", "n"])
    for r in ("A", "B"):
        d = pd.read_csv(RES / f"run{r}_dataset.csv")
        d = d[d.Level == 1]
        f[f"fail{r}"] = int((d.install_status != "success").sum())
        f[f"n{r}"] = len(d)
        s = pd.read_csv(RES / f"run{r}_analysis" / "strata.csv")
        s = s[s.tang == "b_deps"].copy()
        s["gia_tri"] = s["gia_tri"].astype(float).astype(int)
        row = s[s.gia_tri == 1].iloc[0]
        f[f"dep{r}_k"], f[f"dep{r}_n"] = int(round(row.recall * row.N_doc)), int(row.N_doc)
    return f


# ------------------------------------------------------------------ slide 4
def s04(out, f):
    fig, ax = canvas()
    # Zone headers
    ax.text(23, 52.8, "VÙNG KHÔNG TIN CẬY (UNTRUSTED)", ha="center", va="center",
            fontsize=11.5, color=INK2, fontweight="bold")
    ax.text(77, 52.8, "MÁY NẠN NHÂN / CI (TRUSTED)", ha="center", va="center",
            fontsize=11.5, color=BLUE, fontweight="bold")

    # Subtle zone containers
    ax.add_patch(FancyBboxPatch((3, 12.0), 40, 38.2, boxstyle="round,pad=0.25,rounding_size=1.4",
                                fc="#f7f6f3", ec="#dfddd6", lw=1.4, zorder=0))
    ax.add_patch(FancyBboxPatch((57, 12.0), 40, 38.2, boxstyle="round,pad=0.25,rounding_size=1.4",
                                fc="#f2f7fd", ec="#c5dcf7", lw=1.4, zorder=0))

    # Trust Boundary vertical dashed line
    line(ax, [50, 50], [11.2, 46.8], color=ORANGE, lw=2.4, ls=(0, (5, 4)))
    ax.text(50, 51.0, "RANH GIỚI\nTIN CẬY", ha="center", va="center",
            fontsize=10.5, color=ORANGE, fontweight="bold", linespacing=1.15,
            bbox=dict(fc=SURFACE, ec="none", pad=1.5))

    # Left boxes (Attacker -> PyPI)
    box(ax, 6, 33.5, 34, 13.5, "Kẻ tấn công (Adversary)\nĐăng ký tài khoản tự do,\nđăng gói nguồn chứa payload",
        fc=SURFACE, ec=EDGE, fs=12.5)
    box(ax, 6, 14.5, 34, 13.5, "Kho gói PyPI (Registry)\nKhông kiểm duyệt mã nguồn\ntrước khi phát hành",
        fc=SURFACE, ec=EDGE, fs=12.5)
    arrow(ax, 23, 33.1, 23, 28.4)

    # Cross-boundary arrow
    arrow(ax, 40.4, 21.25, 59.6, 21.25, color=ORANGE, lw=2.5)
    ax.text(50, 24.4, "tải gói", ha="center", va="center", fontsize=11.5,
            fontweight="bold", color=ORANGE, bbox=dict(fc=SURFACE, ec="none", pad=1.6))

    # Right boxes (Dev/CI -> pip build execution)
    box(ax, 60, 14.5, 34, 13.5, "Lập trình viên / Máy chủ CI\nChạy lệnh  pip install <gói>\n(ngầm tin kho gói là sạch)",
        fc=SURFACE, ec="#9ec5f4", fs=12.5)
    box(ax, 60, 33.5, 34, 13.5, "Thực thi lúc cài đặt\npip CHẠY setup.py / pyproject.toml\nđể lấy metadata và build",
        fc=SURFACE, ec=BLUE, fs=12.5, lw=2.2)
    arrow(ax, 77, 28.4, 77, 33.1, color=BLUE)

    # Bottom takeaway bar
    box(ax, 3, 1.5, 94, 8.2,
        "Hậu quả Threat Model: Mã độc vượt ranh giới tin cậy và chạy với quyền người cài,\nTRƯỚC khi lập trình viên gọi import bất kỳ dòng nào.",
        fs=12.8, bold=True, fc=PANEL, ec=INK2, lw=1.8)
    save(fig, out, "s04_ranh-gioi-tin-cay")


# ------------------------------------------------------------------ slide 5
def s05(out, f):
    fig, ax = canvas()
    bw = 20.5
    gap = (96 - 4 * bw) / 3
    xs = [2 + k * (bw + gap) for k in range(4)]
    bh, y1, y2 = 14.5, 36.5, 7.5

    # Row labels
    ax.text(2.2, 53.2, "1. LUỒNG KÍCH HOẠT MÃ ĐỘC LÚC CÀI ĐẶT", ha="left", va="center",
            fontsize=11.5, fontweight="bold", color=INK2)
    ax.text(xs[1], 24.4, "2. LUỒNG GIÁM SÁT ĐỘNG & PHÂN LOẠI (DYSEC)", ha="left", va="center",
            fontsize=11.5, fontweight="bold", color=BLUE)

    top = [
        ("Kẻ tấn công", "Soạn gói độc,\nchọn tên đánh lừa"),
        ("Kho gói PyPI", "Phát hành tự do,\nkhông kiểm duyệt"),
        ("Nạn nhân / CI", "Chạy lệnh\npip install <gói>"),
        ("Code của gói chạy", "setup.py / pyproject.toml\n(build backend)"),
    ]
    for x, (a, b) in zip(xs, top):
        box(ax, x, y1, bw, bh, fc=PANEL, ec=EDGE)
        ax.text(x + bw / 2, y1 + bh - 4.2, a, ha="center", va="center", fontsize=14, fontweight="bold", color=INK)
        ax.text(x + bw / 2, y1 + 4.8, b, ha="center", va="center", fontsize=11.5, color=INK2, linespacing=1.3)
    for k in range(3):
        arrow(ax, xs[k] + bw + 0.35, y1 + bh / 2, xs[k + 1] - 0.35, y1 + bh / 2)

    bot = [
        ("Bề mặt quan sát", "strace · opensnoop\nfiletop · tcpstates · log pip"),
        ("Trích 36 đặc trưng", "22 cột số +\n14 cột văn bản"),
        ("Mô hình ML", "GB / RF / DT / SVM\n(huấn luyện QUT-DV25)"),
        ("Phán quyết", "Phân loại\nĐộc / Lành"),
    ]
    for x, (a, b) in zip(xs, bot):
        box(ax, x, y2, bw, bh, fc=SURFACE, ec=BLUE, lw=2.2)
        ax.text(x + bw / 2, y2 + bh - 4.2, a, ha="center", va="center", fontsize=14, fontweight="bold", color=INK)
        ax.text(x + bw / 2, y2 + 4.8, b, ha="center", va="center", fontsize=11.2, color=INK2, linespacing=1.3)
    for k in range(3):
        arrow(ax, xs[k] + bw + 0.35, y2 + bh / 2, xs[k + 1] - 0.35, y2 + bh / 2, color=BLUE)

    # Connector from Row 1 (Box 4) -> Row 2 (Box 1)
    x_start = xs[3] + bw / 2
    x_end = xs[0] + bw / 2
    y_mid = 29.5
    line(ax, [x_start, x_start], [y1 - 0.3, y_mid], color=BLUE, lw=2.3)
    line(ax, [x_start, x_end], [y_mid, y_mid], color=BLUE, lw=2.3)
    arrow(ax, x_end, y_mid, x_end, y2 + bh + 0.35, color=BLUE, lw=2.3)
    ax.text((x_start + x_end) / 2, y_mid + 1.8, "Telemetry kernel / user-space khi code của gói thực thi",
            ha="center", va="center", fontsize=11.5, fontweight="bold", color=BLUE,
            bbox=dict(fc=SURFACE, ec="none", pad=1.8))

    save(fig, out, "s05_concept-map")


# ------------------------------------------------------------------ slide 8
def versions():
    rows = {}
    for r in ("runA", "runB"):
        m = pd.read_csv(RUNS / f"{r}_malicious" / "manifest.csv")
        rows[r] = {k: str(m[k].mode()[0]) for k in ["os_release", "kernel", "python", "pip", "setuptools", "bcc", "strace"]}
    return rows


def s08(out, f):
    v = versions()
    fig, ax = canvas()
    box(ax, 2, 8, 24, 40)
    ax.text(14, 43.8, "Máy thật", ha="center", fontsize=14, fontweight="bold", color=INK)
    ax.text(14, 40.2, "(Windows, VMware)", ha="center", fontsize=11, color=INK2)
    for k, t in enumerate(["KHÔNG chạy mã độc", "điều phối qua SSH", "chỉ nhận log văn bản", "archive độc không\n   rời khỏi VM"]):
        ax.text(4.0, 33.5 - k * 7.0, "•  " + t, fontsize=11.5, color=INK, va="center", linespacing=1.2)
    groups = [("Run A", "Ubuntu 24.04 · Python 3.12", BLUE, 30), ("Run B", "Ubuntu 20.04 · Python 3.8", ORANGE, 5)]
    for name, osn, col, y in groups:
        ax.add_patch(FancyBboxPatch((32, y), 43, 22, boxstyle="round,pad=0.25,rounding_size=1.1", fc=SURFACE, ec=col, lw=2.6))
        ax.text(34, y + 19.2, name, fontsize=13.5, fontweight="bold", color=INK, va="center")
        ax.text(47, y + 19.2, osn, fontsize=11.5, color=INK2, va="center")
        box(ax, 34, y + 2, 18.5, 13, "VM gói độc\nnetguard bật\nsnapshot clean", fs=11)
        box(ax, 54.5, y + 2, 18.5, 13, "VM gói lành\n(cấu hình y hệt)", fs=11)
        arrow(ax, 26.4, 28 if y > 20 else 18, 31.7, y + 11, color=col)
        line(ax, [75.4, 78], [y + 11, y + 11])
    line(ax, [78, 78], [16, 41])
    box(ax, 84, 35, 14, 12, "Internet\nPyPI, CDN", fs=12)
    box(ax, 84, 11, 14, 12, "Mạng nội bộ\n(LAN, host)", fs=12)
    arrow(ax, 78, 41, 83.6, 41)
    ax.text(80.8, 43.2, "cho phép", fontsize=9.5, ha="center", color=INK2)
    arrow(ax, 78, 17, 83.6, 17, color=GRAY, ls=(0, (3, 3)))
    ax.text(80.8, 19.2, "chặn", fontsize=9.5, ha="center", color=INK2, fontweight="bold")
    ax.text(91, 31.0, "để tải dependency\nthật của gói", ha="center", fontsize=9.5, color=INK2, linespacing=1.3)
    ax.text(91, 6.2, "10/8 · 172.16/12\n192.168/16 · link-local\nCGNAT · multicast", ha="center", fontsize=9.5, color=INK2, linespacing=1.3)
    ax.text(79.6, 26.2, "cùng chính sách\ncho cả hai run", ha="left", va="center", fontsize=9.5, color=INK2, linespacing=1.25)
    save(fig, out, "s08_cach-ly")

    fig, ax = canvas()
    rows = [("Hệ điều hành", v["runA"]["os_release"], v["runB"]["os_release"]),
            ("Kernel", v["runA"]["kernel"], v["runB"]["kernel"]),
            ("Python", v["runA"]["python"], v["runB"]["python"]),
            ("pip / setuptools", f"{v['runA']['pip']} / {v['runA']['setuptools']}", f"{v['runB']['pip']} / {v['runB']['setuptools']}"),
            ("bcc-tools", v["runA"]["bcc"], v["runB"]["bcc"]),
            ("strace", v["runA"]["strace"], v["runB"]["strace"])]
    ax.text(42, 50, "Run A (24.04)", fontsize=15, fontweight="bold", color=BLUE, ha="left", va="center")
    ax.text(72, 50, "Run B (20.04)", fontsize=15, fontweight="bold", color=ORANGE, ha="left", va="center")
    line(ax, [3, 97], [46.5, 46.5], lw=1.6)
    for i, (a, b, c) in enumerate(rows):
        y = 41.5 - i * 6.4
        ax.text(4, y, a, fontsize=14, color=INK2, va="center")
        ax.text(42, y, b, fontsize=14, color=INK, va="center")
        ax.text(72, y, c, fontsize=14, color=INK, va="center")
        line(ax, [3, 97], [y - 3.2, y - 3.2], color=GRID, lw=1.2)
    ax.text(4, 2.2, "Mỗi run: 2 VM (gói độc, gói lành), 2 vCPU · 4 GB RAM · 40 GB, mạng NAT. Hai run do hai người, hai máy chạy.",
            fontsize=11, color=INK2, va="center")
    save(fig, out, "s08_bang-phien-ban")


# ------------------------------------------------------------------ slide 9
def s09(out, f):
    fig, ax = canvas()
    stages = [("1", "Tạo venv riêng,\nkiểm sha256\ncủa archive"), ("2", "Bật 3 tracer,\nchờ sẵn sàng\n(~20 s biên dịch BPF)"),
              ("3", "pip install\n+ strace gắn vào pip\ncửa sổ 120 giây"), ("4", "Dừng tracer,\ngom log,\nxoá venv"),
              ("5", "Trích 36 đặc trưng\n→ chấm điểm\nngay trên host")]
    bw, gap, x0 = 17.2, 2.7, 2
    for i, (n, t) in enumerate(stages):
        x = x0 + i * (bw + gap)
        box(ax, x, 24, bw, 21, fc=PANEL if i != 2 else SURFACE, ec=EDGE if i != 2 else BLUE, lw=1.8 if i != 2 else 2.8)
        ax.text(x + 2.6, 41.4, n, fontsize=18, fontweight="bold", color=BLUE if i == 2 else INK2, va="center")
        ax.text(x + bw / 2, 32.0, t, fontsize=11.5, color=INK, ha="center", va="center", linespacing=1.35)
        if i < 4:
            arrow(ax, x + bw + 0.2, 34.5, x + bw + gap - 0.2, 34.5)
    lat = pd.read_json(RES / "runB_analysis" / "metrics.json")["latency"]
    ext, pred, tr = lat["t_extract_ms"], lat["t_predict_ms"], lat["thu_trace"]
    xs5 = x0 + 4 * (bw + gap)
    pm = str(round(pred["median"], 1)).replace(".", ",")
    ax.text(xs5 + bw / 2, 19.2, f"trích {ext['median']:.0f} ms · chấm {pm} ms\n(trung vị mỗi gói)", ha="center", va="center",
            fontsize=10.5, color=BLUE, fontweight="bold", linespacing=1.25)
    gio = str(round(tr["tong_gio_VM"], 1)).replace(".", ",")
    ax.text(50, 13.6, f"≈ {tr['trung_binh_giay_moi_goi']:.0f} giây mỗi gói (trung bình, {tr['goi']} gói)  ·  ≈ {gio} giờ máy ảo cho 270 gói",
            ha="center", fontsize=14, fontweight="bold", color=INK, va="center")
    ax.text(50, 7.4, "Host điều phối từng gói qua SSH, tự thử lại khi lỗi hạ tầng, ghi manifest và tiến độ\nMỗi 27 gói độc: host quay VM về snapshot sạch",
            ha="center", fontsize=11.5, color=INK2, va="center", linespacing=1.4)
    save(fig, out, "s09_quy-trinh-thu-trace")


def trich_log(out):
    logf = next((RUNS / "runB_malicious").glob("run_remote_*.log"))
    lines = [ln.rstrip() for ln in logf.read_text(errors="ignore").splitlines()
             if re.match(r"^(=== run_remote|RAW |HEALTH|SCORE |LUY KE)", ln)][:13]
    lines[0] = re.sub(r"VM=dysec@[\d.]+ ", "VM=dysec@<ip> ", lines[0])
    lines = [(ln[:118] + "…") if len(ln) > 118 else ln for ln in lines]
    fig = plt.figure(figsize=(W, 0.7 + 0.30 * len(lines)))
    fig.patch.set_facecolor("#1c1c1b")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 1)
    ax.axis("off")
    n = len(lines)
    for i, ln in enumerate(lines):
        col = "#e8e6e0"
        if ln.startswith("SCORE"):
            col = "#86b6ef"
        elif ln.startswith("LUY KE"):
            col = "#8bd9a8"
        elif ln.startswith("HEALTH"):
            col = "#9a9890"
        elif ln.startswith("==="):
            col = "#f0b27a"
        ax.text(1.2, 1 - (i + 0.9) / (n + 1.8), ln, family="Consolas", fontsize=8.4, color=col, va="center", ha="left")
    ax.text(98.8, 0.025, "Trích log thật của trace/run_remote.sh (Run B): 13 dòng RAW/HEALTH/SCORE/LUY KE đầu tiên, đã lọc dòng cảnh báo SSH", fontsize=8,
            color="#9a9890", ha="right", va="bottom")
    fig.savefig(out / "s09_trich-log-run_remote.png", dpi=200, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("ve s09_trich-log-run_remote")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    f = facts()
    for fn in (s04, s05, s08, s09):
        fn(out, f)
    trich_log(out)


if __name__ == "__main__":
    main()
