"""Ve 4 bieu do bo sung cho bo 37 slide NT230 R49 tu du lieu trong ma-tai-lap/results/.

Moi con so doc truc tiep tu CSV/JSON trong ma-tai-lap/results/ (khong hardcode).
Dong bo 100% bang mau, font, DPI=200 va phong cach voi make_slide_charts.py:
    Nen:    #fcfcfb     Chu chinh: #0b0b0b     Chu phu: #52514e     Luoi: #e4e3df
    Run A:  #2a78d6     Run B:     #eb6834     DySec-36: #6250d6    Moc:  #8a8984

Xuat PNG (200 dpi) + SVG vao dung thu muc thanh vien va cap nhat so_lieu_cac_bieu_do.json:
    - 1_Hung/hinh/c14_thien-lech-qut.{png,svg}
    - 2_Ngo-Xuan-Minh-Hoang/hinh/c20_chi-phi-do-tre.{png,svg}
    - 2_Ngo-Xuan-Minh-Hoang/hinh/c24_chua-kich-hoat-ttp.{png,svg}
    - 3_Khanh-Dang/hinh/c29_bo-dep-that-bai.{png,svg}

Chay (tu thu muc src/): python -m analysis.make_extra_charts
"""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
from PIL import Image

SLIDE_DIR = Path(__file__).resolve().parents[2]          # goc repo
RES = SLIDE_DIR / "src" / "results"
FIG = SLIDE_DIR / "figures" / "bieu-do"

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, VIOLET, GRAY = "#2a78d6", "#eb6834", "#6250d6", "#8a8984"
SOFT_BG = "#f4f3ef"

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"],
    "font.size": 13.5,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "text.color": INK,
    "axes.labelcolor": INK2,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "axes.edgecolor": GRID,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "legend.frameon": False,
})


def vn(x, nd=1, pct=False):
    """Dinh dang so kieu Viet (dau phay thap phan)."""
    s = f"{x * (100 if pct else 1):.{nd}f}".replace(".", ",")
    return s + ("%" if pct else "")


def vn_int(n):
    """Dinh dang so nguyen kieu Viet (dau cham hang nghin, lam tron half-up)."""
    return f"{int(math.floor(float(n) + 0.5)):,}".replace(",", ".")


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def hgrid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, linewidth=1)
    ax.set_axisbelow(True)


def save_chart(fig, outdir: Path, name: str):
    outdir.mkdir(parents=True, exist_ok=True)
    png_path = outdir / f"{name}.png"
    svg_path = outdir / f"{name}.svg"
    fig.savefig(png_path, dpi=200)
    fig.savefig(svg_path)
    plt.close(fig)
    with Image.open(png_path) as im:
        w, h = im.size
    print(f"ve {png_path.relative_to(SLIDE_DIR)} ({w}x{h}px)")
    return str(png_path.relative_to(SLIDE_DIR)).replace("\\", "/"), (w, h)


# ------------------------------------------------------------------ S14 (Hung)
def chart_c14_thien_lech_qut():
    df = pd.read_csv(RES / "train_dependency_stats.csv").set_index("lop")
    n_mal = int(df.loc["độc", "n"])
    k_mal = int(df.loc["độc", "co_direct_dependency"])
    r_mal = k_mal / n_mal

    n_ben = int(df.loc["lành", "n"])
    k_ben = int(df.loc["lành", "co_direct_dependency"])
    r_ben = k_ben / n_ben
    ratio = r_ben / r_mal

    fig, ax = plt.subplots(figsize=(10.0, 5.4))
    x = np.array([0, 1])
    vals = [r_mal, r_ben]
    cols = [ORANGE, BLUE]

    ax.bar(x, vals, width=0.46, color=cols, edgecolor=SURFACE, linewidth=2, zorder=3)
    # Highlight near-zero malicious point cleanly
    ax.scatter([0], [r_mal], s=130, color=ORANGE, edgecolor=SURFACE, linewidth=2.2, zorder=5, clip_on=False)

    # Exact annotations
    ax.text(0, r_mal + 0.032, f"{vn(r_mal, 3, True)}\n({vn_int(k_mal)} / {vn_int(n_mal)} gói)",
            ha="center", va="bottom", color=ORANGE, fontsize=15, fontweight="bold")
    ax.text(1, r_ben + 0.022, f"{vn(r_ben, 2, True)}\n({vn_int(k_ben)} / {vn_int(n_ben)} gói)",
            ha="center", va="bottom", color=INK, fontsize=15, fontweight="bold")

    # Callout comparing the two classes (clean white gap from blue bar)
    ax.annotate(
        f"Gói lành cao hơn ~{vn_int(ratio)}×\n→ Đường tắt \"có dependency ⇒ lành\"",
        xy=(0.04, 0.145), xytext=(0.28, 0.39),
        ha="center", va="center", fontsize=12.8, fontweight="bold", color=VIOLET,
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#f4f2fd", edgecolor=VIOLET, linewidth=1.3),
        arrowprops=dict(arrowstyle="->", color=VIOLET, lw=1.6, connectionstyle="arc3,rad=0.20"),
        zorder=6,
    )

    ax.set_xticks(x)
    ax.set_xticklabels([
        f"Gói độc (Level = 1)\nn = {vn_int(n_mal)}",
        f"Gói lành (Level = 0)\nn = {vn_int(n_ben)}",
    ], fontsize=14, color=INK)
    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0, 0.65)
    yticks = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    ax.set_yticks(yticks)
    ax.set_yticklabels([vn(v, 0, True) for v in yticks], fontsize=13)
    ax.set_ylabel("Tỉ lệ gói có Direct_Dependency_Count > 0", fontsize=13.5)
    ax.set_title("Thiên lệch phân phối dependency trong tập huấn luyện QUT-DV25",
                 loc="left", fontsize=15.5, fontweight="bold", color=INK, pad=26)
    ax.text(0.0, 1.02,
            f"Tổng {vn_int(n_mal + n_ben)} gói ({vn_int(n_mal)} độc · {vn_int(n_ben)} lành) · nguồn: train_dependency_stats.csv",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=12.5, color=INK2, style="italic")
    hgrid(ax, "y")
    fig.tight_layout()

    path, dims = save_chart(fig, FIG, "c14_thien-lech-qut")
    return {
        "file": path,
        "pixels": list(dims),
        "malicious": {"k": k_mal, "n": n_mal, "rate": round(r_mal, 6)},
        "benign": {"k": k_ben, "n": n_ben, "rate": round(r_ben, 6)},
        "ratio_benign_to_malicious": round(ratio, 1),
    }


# ------------------------------------------------------------------ S20 (Hoang)
def chart_c20_chi_phi_do_tre():
    mA = json.load(open(RES / "runA_analysis" / "metrics.json", encoding="utf-8"))["latency"]
    mB = json.load(open(RES / "runB_analysis" / "metrics.json", encoding="utf-8"))["latency"]

    extA, extB = float(mA["t_extract_ms"]["median"]), float(mB["t_extract_ms"]["median"])
    extA_p95, extB_p95 = float(mA["t_extract_ms"]["p95"]), float(mB["t_extract_ms"]["p95"])
    predA, predB = float(mA["t_predict_ms"]["median"]), float(mB["t_predict_ms"]["median"])
    trA_s, trB_s = float(mA["thu_trace"]["trung_binh_giay_moi_goi"]), float(mB["thu_trace"]["trung_binh_giay_moi_goi"])
    trA_h, trB_h = float(mA["thu_trace"]["tong_gio_VM"]), float(mB["thu_trace"]["tong_gio_VM"])
    n_pkgs = int(mA["thu_trace"]["goi"])

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(11.2, 5.4),
        gridspec_kw={"width_ratios": [1.12, 1.0], "wspace": 0.30},
    )

    # Left panel: Post-trace latency (ms)
    x1 = np.array([0, 1])
    bw = 0.32
    valsA = [extA, predA]
    valsB = [extB, predB]
    ax1.bar(x1 - bw / 2 - 0.015, valsA, width=bw, color=BLUE, edgecolor=SURFACE, linewidth=2,
            label="Run A (Ubuntu 24.04)", zorder=3)
    ax1.bar(x1 + bw / 2 + 0.015, valsB, width=bw, color=ORANGE, edgecolor=SURFACE, linewidth=2,
            label="Run B (Ubuntu 20.04)", zorder=3)

    ax1.text(0 - bw / 2 - 0.015, extA + 6, f"{vn(extA, 0)} ms", ha="center", va="bottom",
             fontsize=13, fontweight="bold", color=INK)
    ax1.text(0 + bw / 2 + 0.015, extB + 6, f"{vn(extB, 0)} ms", ha="center", va="bottom",
             fontsize=13, fontweight="bold", color=INK)
    ax1.text(1 - bw / 2 - 0.015, predA + 6, f"{vn(predA, 1)} ms", ha="center", va="bottom",
             fontsize=12.5, fontweight="bold", color=INK)
    ax1.text(1 + bw / 2 + 0.015, predB + 6, f"{vn(predB, 1)} ms", ha="center", va="bottom",
             fontsize=12.5, fontweight="bold", color=INK)

    ax1.text(0.97, 0.94,
             f"Tổng xử lý sau log:\nRun A: {vn(extA + predA, 0)} ms · Run B: {vn(extB + predB, 0)} ms\n(p95 trích: {vn(extA_p95 / 1000, 2)} s / {vn(extB_p95 / 1000, 2)} s)",
             transform=ax1.transAxes, ha="right", va="top", fontsize=11.5, color=INK2,
             bbox=dict(boxstyle="round,pad=0.45", facecolor=SOFT_BG, edgecolor=GRID, linewidth=1.1))

    ax1.set_xticks(x1)
    ax1.set_xticklabels(["Trích đặc trưng\n(trung vị)", "Suy luận GB\n(trung vị)"], fontsize=13, color=INK)
    ax1.set_ylim(0, 305)
    ax1.set_yticks([0, 50, 100, 150, 200, 250])
    ax1.set_ylabel("Thời gian xử lý (mili-giây)", fontsize=13)
    ax1.set_title("A. Độ trễ tính toán sau thu log (< 0,3 giây)", loc="left",
                  fontsize=13.5, fontweight="bold", color=INK, pad=10)
    hgrid(ax1, "y")

    # Right panel: VM trace collection cost (seconds/pkg + total hours)
    x2 = np.array([0, 1])
    tr_vals = [trA_s, trB_s]
    tr_hrs = [trA_h, trB_h]
    tr_cols = [BLUE, ORANGE]
    ax2.bar(x2, tr_vals, width=0.46, color=tr_cols, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax2.axhline(120, color=GRAY, linestyle=(0, (5, 4)), linewidth=1.8, zorder=4)
    ax2.text(1.29, 120, "cửa sổ\n120 s", ha="left", va="center", fontsize=11.5, color=INK2, style="italic",
             bbox=dict(boxstyle="square,pad=0.14", facecolor=SURFACE, edgecolor="none"), zorder=6)

    for xi, sec, hr in zip(x2, tr_vals, tr_hrs):
        ax2.text(xi, sec + 4.5, f"~{vn(sec, 1)} s/gói\n({vn(hr, 1)} giờ / {n_pkgs} gói)",
                 ha="center", va="bottom", fontsize=12.5, fontweight="bold", color=INK)

    ax2.text(0.47, 0.95, "Nút thắt: >99% tổng thời gian nằm ở thu trace VM",
             transform=ax2.transAxes, ha="center", va="top", fontsize=11.3, fontweight="bold", color=VIOLET,
             bbox=dict(boxstyle="round,pad=0.4", facecolor="#f4f2fd", edgecolor=VIOLET, linewidth=1.1))

    ax2.set_xticks(x2)
    ax2.set_xticklabels(["Run A\n(Ubuntu 24.04)", "Run B\n(Ubuntu 20.04)"], fontsize=13, color=INK)
    ax2.set_xlim(-0.48, 1.66)
    ax2.set_ylim(0, 196)
    ax2.set_yticks([0, 30, 60, 90, 120, 150])
    ax2.set_ylabel("Thời gian thu trace trung bình (giây/gói)", fontsize=13)
    ax2.set_title("B. Chi phí thu trace trong VM (phút / giờ)", loc="left",
                  fontsize=13.5, fontweight="bold", color=INK, pad=10)
    hgrid(ax2, "y")

    handles = [
        Patch(facecolor=BLUE, label="Run A (Ubuntu 24.04 · Py3.12)"),
        Patch(facecolor=ORANGE, label="Run B (Ubuntu 20.04 · Py3.8)"),
    ]
    fig.suptitle("Độ trễ suy luận rất thấp nhưng chi phí thu trace VM rất lớn",
                 x=0.055, y=0.975, ha="left", fontsize=15.5, fontweight="bold", color=INK)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.05, 0.915), ncol=2, fontsize=12)
    fig.subplots_adjust(left=0.08, right=0.98, top=0.76, bottom=0.14)

    path, dims = save_chart(fig, FIG, "c20_chi-phi-do-tre")
    return {
        "file": path,
        "pixels": list(dims),
        "runA": {
            "extract_median_ms": round(extA, 2),
            "extract_p95_ms": round(extA_p95, 2),
            "predict_median_ms": round(predA, 2),
            "trace_avg_s_per_pkg": round(trA_s, 2),
            "trace_total_hours_270": round(trA_h, 2),
        },
        "runB": {
            "extract_median_ms": round(extB, 2),
            "extract_p95_ms": round(extB_p95, 2),
            "predict_median_ms": round(predB, 2),
            "trace_avg_s_per_pkg": round(trB_s, 2),
            "trace_total_hours_270": round(trB_h, 2),
        },
    }


# ------------------------------------------------------------------ S24 (Hoang)
def chart_c24_chua_kich_hoat_ttp():
    sA = pd.read_csv(RES / "runA_analysis" / "strata.csv")
    sB = pd.read_csv(RES / "runB_analysis" / "strata.csv")
    mA_all = json.load(open(RES / "runA_analysis" / "metrics.json", encoding="utf-8"))["metrics"]
    mB_all = json.load(open(RES / "runB_analysis" / "metrics.json", encoding="utf-8"))["metrics"]

    rA_fail = sA[(sA.tang == "b_install_outcome") & (sA.gia_tri == "not_success")].iloc[0]
    rB_fail = sB[(sB.tang == "b_install_outcome") & (sB.gia_tri == "not_success")].iloc[0]

    n_mal_total = int(mA_all["TP"] + mA_all["FN"])  # 135
    fail_nA, fail_nB = int(rA_fail["N_doc"]), int(rB_fail["N_doc"])
    fail_rateA, fail_rateB = fail_nA / n_mal_total, fail_nB / n_mal_total
    pred_mal_nA = fail_nA - int(rA_fail["FN"])
    pred_mal_nB = fail_nB - int(rB_fail["FN"])
    pred_mal_rA, pred_mal_rB = float(rA_fail["recall"]), float(rB_fail["recall"])

    ttp = pd.read_csv(RES / "strata_ttp.csv")
    ttp_order = [
        ("PoC/CTF (theo ten)", "PoC / CTF"),
        ("dependency confusion (version>=99)", "Dep. confusion\n(version ≥ 99)"),
        ("combosquat", "Combosquatting"),
        ("typosquat", "Typosquatting"),
        ("goi ve may chu ngoai (IP la)", "Gọi C2 ngoài\n(IP lạ)"),
    ]
    tA = ttp[ttp.run == "runA"].set_index("nhom")
    tB = ttp[ttp.run == "runB"].set_index("nhom")

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(11.6, 5.6),
        gridspec_kw={"width_ratios": [0.92, 1.38], "wspace": 0.44},
    )

    # Left panel: Install-failed packages & "right for wrong reason"
    x1 = np.array([0, 1])
    bw = 0.32
    leftA = [fail_rateA, pred_mal_rA]
    leftB = [fail_rateB, pred_mal_rB]
    ax1.bar(x1 - bw / 2 - 0.015, leftA, width=bw, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax1.bar(x1 + bw / 2 + 0.015, leftB, width=bw, color=ORANGE, edgecolor=SURFACE, linewidth=2, zorder=3)

    ann_left = [
        (0 - bw / 2 - 0.015, fail_rateA, f"{vn(fail_rateA, 1, True)}\n({fail_nA}/{n_mal_total})"),
        (0 + bw / 2 + 0.015, fail_rateB, f"{vn(fail_rateB, 1, True)}\n({fail_nB}/{n_mal_total})"),
        (1 - bw / 2 - 0.015, pred_mal_rA, f"{vn(pred_mal_rA, 1, True)}\n({pred_mal_nA}/{fail_nA})"),
        (1 + bw / 2 + 0.015, pred_mal_rB, f"{vn(pred_mal_rB, 1, True)}\n({pred_mal_nB}/{fail_nB})"),
    ]
    for xi, yi, txt in ann_left:
        ax1.text(xi, yi + 0.025, txt, ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=INK)

    ax1.text(1.0, 1.15, "\"Đúng vì lý do sai\"\n(chưa chạy payload)",
             ha="center", va="top", fontsize=11.3, fontweight="bold", color=ORANGE,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#fff4ee", edgecolor=ORANGE, linewidth=1.1))

    ax1.set_xticks(x1)
    ax1.set_xticklabels(["Tỉ lệ gói độc\ncài lỗi", "Gói cài lỗi vẫn\nbị đoán độc"], fontsize=12.5, color=INK)
    ax1.set_ylim(0, 1.20)
    ax1.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax1.set_yticklabels([vn(v, 0, True) for v in [0, 0.25, 0.5, 0.75, 1.0]], fontsize=12)
    ax1.set_ylabel("Tỉ lệ (%)", fontsize=12.5)
    ax1.set_title("A. Gói độc chưa kích hoạt (cài lỗi)", loc="left",
                  fontsize=13.5, fontweight="bold", color=INK, pad=10)
    hgrid(ax1, "y")

    # Right panel: Recall by TTP stratum (horizontal grouped bars)
    y = np.arange(len(ttp_order))[::-1]
    bh = 0.34
    recA = [float(tA.loc[k, "recall"]) for k, _ in ttp_order]
    recB = [float(tB.loc[k, "recall"]) for k, _ in ttp_order]
    kA = [int(tA.loc[k, "bat_duoc"]) for k, _ in ttp_order]
    nA_t = [int(tA.loc[k, "n"]) for k, _ in ttp_order]
    kB = [int(tB.loc[k, "bat_duoc"]) for k, _ in ttp_order]
    nB_t = [int(tB.loc[k, "n"]) for k, _ in ttp_order]

    # Subtle highlight band on lowest TTP (C2 external, y=0)
    ax2.axhspan(-0.48, 0.48, color="#fff4ee", zorder=0)

    ax2.barh(y + bh / 2 + 0.015, recA, height=bh, color=BLUE, edgecolor=SURFACE, linewidth=1.5, zorder=3)
    ax2.barh(y - bh / 2 - 0.015, recB, height=bh, color=ORANGE, edgecolor=SURFACE, linewidth=1.5, zorder=3)

    for yi, rA, rB, ka, na, kb, nb, (key, _) in zip(y, recA, recB, kA, nA_t, kB, nB_t, ttp_order):
        is_c2 = key.startswith("goi ve")
        tcolA = ORANGE if is_c2 else INK
        tcolB = ORANGE if is_c2 else INK
        fw = "bold" if is_c2 else "normal"
        ax2.text(rA + 0.018, yi + bh / 2 + 0.015, f"{vn(rA, 1, True)} ({ka}/{na})",
                 va="center", ha="left", fontsize=11, fontweight=fw, color=tcolA)
        ax2.text(rB + 0.018, yi - bh / 2 - 0.015, f"{vn(rB, 1, True)} ({kb}/{nb})",
                 va="center", ha="left", fontsize=11, fontweight=fw, color=tcolB)

    ylabels = []
    for (key, lab), na, nb in zip(ttp_order, nA_t, nB_t):
        n_txt = f"n={na}" if na == nb else f"n={na}/{nb}"
        ylabels.append(f"{lab}\n({n_txt})")
    ax2.set_yticks(y)
    ax2.set_yticklabels(ylabels, fontsize=11.5, color=INK)
    # Bold the C2 ytick label
    ax2.get_yticklabels()[-1].set_fontweight("bold")
    ax2.get_yticklabels()[-1].set_color(ORANGE)

    ax2.set_xlim(0, 1.32)
    ax2.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax2.set_xticklabels([vn(v, 0, True) for v in [0, 0.25, 0.5, 0.75, 1.0]], fontsize=12)
    ax2.set_xlabel("Recall theo tầng TTP (n ≤ 13, CI Wilson rộng — chỉ mang tính chỉ báo)", fontsize=11.5)
    ax2.set_title("B. Recall theo phân tầng TTP (nhóm C2 ngoài thấp nhất)", loc="left",
                  fontsize=13.5, fontweight="bold", color=INK, pad=10)
    hgrid(ax2, "x")

    handles = [
        Patch(facecolor=BLUE, label="Run A (Ubuntu 24.04)"),
        Patch(facecolor=ORANGE, label="Run B (Ubuntu 20.04)"),
    ]
    fig.suptitle("Gói chưa kích hoạt và phân tầng Recall theo kỹ thuật tấn công (TTP)",
                 x=0.05, y=0.975, ha="left", fontsize=15.5, fontweight="bold", color=INK)
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.045, 0.915), ncol=2, fontsize=12)
    fig.subplots_adjust(left=0.075, right=0.98, top=0.76, bottom=0.14)

    path, dims = save_chart(fig, FIG, "c24_chua-kich-hoat-ttp")
    ttp_summary = {}
    for key, _ in ttp_order:
        ttp_summary[key] = {
            "runA": {"k": int(tA.loc[key, "bat_duoc"]), "n": int(tA.loc[key, "n"]), "recall": float(tA.loc[key, "recall"])},
            "runB": {"k": int(tB.loc[key, "bat_duoc"]), "n": int(tB.loc[key, "n"]), "recall": float(tB.loc[key, "recall"])},
        }
    return {
        "file": path,
        "pixels": list(dims),
        "install_failed": {
            "runA": {"failed_n": fail_nA, "total_mal": n_mal_total, "failed_rate": round(fail_rateA, 4),
                     "pred_mal_n": pred_mal_nA, "pred_mal_rate": round(pred_mal_rA, 4)},
            "runB": {"failed_n": fail_nB, "total_mal": n_mal_total, "failed_rate": round(fail_rateB, 4),
                     "pred_mal_n": pred_mal_nB, "pred_mal_rate": round(pred_mal_rB, 4)},
        },
        "ttp_strata": ttp_summary,
    }


# ------------------------------------------------------------------ S29 (Dang)
def chart_c29_bo_dep_that_bai():
    # Panel A data: Benign FPR on install-success packages (Run B 20.04 vs Run A 24.04) + McNemar from os_effect.csv
    oe = pd.read_csv(RES / "os_effect.csv")
    oe_ben = oe[oe.lop == "lành"].set_index("bien_the")

    variants = [
        ("E0-clean", "DySec\n(đủ 36 cột)"),
        ("E1", "E1\n(bỏ Dep+TCP)"),
        ("E2", "E2\n(bỏ +Filetop)"),
    ]
    fprB, fprA = [], []
    ciB, ciA = [], []
    knB, knA = [], []
    for v, _ in variants:
        dfB = pd.read_csv(RES / f"runB_scored_{v}.csv")
        benB = dfB[(dfB.Level_true == 0) & (dfB.install_status == "success")]
        kB, nB = int((benB.Level_pred == 1).sum()), len(benB)

        dfA = pd.read_csv(RES / f"runA_scored_{v}.csv")
        benA = dfA[(dfA.Level_true == 0) & (dfA.install_status == "success")]
        kA, nA = int((benA.Level_pred == 1).sum()), len(benA)

        fprB.append(kB / nB); ciB.append(wilson(kB, nB)); knB.append((kB, nB))
        fprA.append(kA / nA); ciA.append(wilson(kA, nA)); knA.append((kA, nA))

    fprB, fprA = np.array(fprB), np.array(fprA)
    ciB, ciA = np.array(ciB), np.array(ciA)

    # Panel B data: Counterfactual 8/8 median proba & ablation cause transfer
    ad = pd.read_csv(RES / "ablate_dependency.csv")
    ag = pd.read_csv(RES / "ablate_by_group.csv").set_index("nhom_doi")
    pc = pd.read_csv(RES / "phan_chung_8_goi.csv")
    sys_pre_med = float(pc["syscall_truoc"].median())
    sys_post_med = float(pc["syscall_sau"].median())

    pre_p, cf_p, caught_pre, caught_cf = [], [], [], []
    for v, _ in variants:
        sub = ad[ad.variant == v].set_index("dieu_kien")
        pre_p.append(float(sub.loc["1. PRE (goc, 0 dependency)", "proba_trung_vi"]))
        cf_p.append(float(sub.loc["2. CF (+2 dependency that)", "proba_trung_vi"]))
        caught_pre.append(int(sub.loc["1. PRE (goc, 0 dependency)", "bat_duoc_tren_8"]))
        caught_cf.append(int(sub.loc["2. CF (+2 dependency that)", "bat_duoc_tren_8"]))

    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(11.6, 5.6),
        gridspec_kw={"width_ratios": [1.14, 1.06], "wspace": 0.34},
    )

    # Left panel: Benign FPR across OS (Run B 20.04 -> Run A 24.04)
    x = np.arange(len(variants))
    bw = 0.33
    ax1.bar(x - bw / 2 - 0.015, fprB, width=bw, color=ORANGE, edgecolor=SURFACE, linewidth=2,
            label="Run B (Ubuntu 20.04)", zorder=3)
    ax1.bar(x + bw / 2 + 0.015, fprA, width=bw, color=BLUE, edgecolor=SURFACE, linewidth=2,
            label="Run A (Ubuntu 24.04)", zorder=3)

    ax1.errorbar(x - bw / 2 - 0.015, fprB, yerr=[fprB - ciB[:, 0], ciB[:, 1] - fprB],
                 fmt="none", ecolor=INK2, elinewidth=1.4, capsize=4, zorder=4)
    ax1.errorbar(x + bw / 2 + 0.015, fprA, yerr=[fprA - ciA[:, 0], ciA[:, 1] - fprA],
                 fmt="none", ecolor=INK2, elinewidth=1.4, capsize=4, zorder=4)
    ax1.scatter(x - bw / 2 - 0.015, fprB, s=75, color=ORANGE, edgecolor=SURFACE, linewidth=1.6, zorder=5, clip_on=False)
    ax1.scatter(x + bw / 2 + 0.015, fprA, s=75, color=BLUE, edgecolor=SURFACE, linewidth=1.6, zorder=5, clip_on=False)

    for xi, fb, fa, hb, ha_, (kb, nb), (ka, na) in zip(x, fprB, fprA, ciB[:, 1], ciA[:, 1], knB, knA):
        ax1.text(xi - bw / 2 - 0.015, hb + 0.028, f"{vn(fb, 1, True)}\n{kb}/{nb}",
                 ha="center", va="bottom", fontsize=10.8, color=INK)
        ax1.text(xi + bw / 2 + 0.015, ha_ + 0.028, f"{vn(fa, 1, True)}\n{ka}/{na}",
                 ha="center", va="bottom", fontsize=10.8,
                 fontweight="bold" if fa > 0.5 else "normal",
                 color=BLUE if fa > 0.5 else INK)

    e1_flip = int(oe_ben.loc["E1", "chi_A_doan_doc"])
    e1_n = int(oe_ben.loc["E1", "n"])
    e1_p = float(oe_ben.loc["E1", "mcnemar_p"])
    exp_val = int(math.floor(math.log10(e1_p)))
    mant_val = e1_p / (10 ** exp_val)
    sup_map = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    e1_p_str = f"{vn(mant_val, 1)}×10{str(exp_val).translate(sup_map)}"
    ax1.text(0.54, 0.98,
             f"E1 so cặp 2 OS: {e1_flip}/{e1_n} đổi nhãn\n(McNemar p = {e1_p_str})",
             transform=ax1.transAxes, ha="center", va="top", fontsize=11, fontweight="bold", color=VIOLET,
             bbox=dict(boxstyle="round,pad=0.35", facecolor="#f4f2fd", edgecolor=VIOLET, linewidth=1.1))

    ax1.set_xticks(x)
    ax1.set_xticklabels([lab for _, lab in variants], fontsize=12, color=INK)
    ax1.set_ylim(0, 1.24)
    ax1.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax1.set_yticklabels([vn(v, 0, True) for v in [0, 0.25, 0.5, 0.75, 1.0]], fontsize=12)
    ax1.set_ylabel("FPR gói lành cài thành công (CI Wilson 95%)", fontsize=12)
    ax1.set_title("A. Bỏ Dependency làm FPR vỡ qua OS", loc="left",
                  fontsize=13.5, fontweight="bold", color=INK, pad=10)
    ax1.legend(loc="upper left", bbox_to_anchor=(0.0, 0.80), fontsize=11)
    hgrid(ax1, "y")

    # Right panel: Counterfactual 8/8 still evades E1 & E2 via SysCall transfer
    y2 = np.array([2.0, 1.0, 0.0])
    ax2.axvline(0.5, color=GRAY, linestyle=(0, (5, 4)), linewidth=1.8, zorder=1)
    ax2.text(0.535, 2.50, "ngưỡng 0,5", ha="left", va="bottom", fontsize=11, color=INK2)

    cause_notes = [
        "Lật 0/8 khi chỉ đổi: Direct_Dependency (1 cột)",
        f"Vẫn né 0/8 · đổi sang SysCall ({vn_int(sys_pre_med)} → {vn_int(sys_post_med)})",
        f"Vẫn né 0/8 · đổi sang SysCall ({vn_int(sys_pre_med)} → {vn_int(sys_post_med)})",
    ]
    row_cols = [VIOLET, ORANGE, ORANGE]

    for yi, p0, p1, col, note in zip(y2, pre_p, cf_p, row_cols, cause_notes):
        ax2.annotate(
            "", xy=(p1 + 0.032, yi), xytext=(p0 - 0.032, yi),
            arrowprops=dict(arrowstyle="-|>", color=col, lw=2.2, mutation_scale=13),
            zorder=2,
        )
        ax2.scatter([p0], [yi], s=160, facecolor=SURFACE, edgecolor=col, linewidth=2.8, zorder=4)
        ax2.scatter([p1], [yi], s=160, color=col, edgecolor=SURFACE, linewidth=1.2, zorder=4)

        ax2.text(p0, yi + 0.16, f"{vn(p0, 3)} (8/8)", ha="center", va="bottom",
                 fontsize=11, fontweight="bold", color=INK)
        ax2.text(p1, yi + 0.16, f"{vn(p1, 3)} (0/8)", ha="center", va="bottom",
                 fontsize=11, fontweight="bold", color=col)
        ax2.text(0.5, yi - 0.27, note, ha="center", va="top",
                 fontsize=10.5, fontweight="bold" if col == ORANGE else "normal",
                 color=col if col == ORANGE else INK2,
                 bbox=dict(boxstyle="square,pad=0.14", facecolor=SURFACE, edgecolor="none", alpha=0.92),
                 zorder=5)

    ax2.set_yticks(y2)
    ax2.set_yticklabels([lab for _, lab in variants], fontsize=12, color=INK)
    ax2.set_xlim(-0.08, 1.12)
    ax2.set_ylim(-0.62, 2.72)
    ax2.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax2.set_xticklabels([vn(v, 2) for v in [0, 0.25, 0.5, 0.75, 1.0]], fontsize=12)
    ax2.set_xlabel("Xác suất độc trung vị trên 8 gói phản chứng", fontsize=12)
    ax2.set_title("B. 8/8 gói phản chứng vẫn né hoàn toàn (0/8)", loc="left",
                  fontsize=13.5, fontweight="bold", color=INK, pad=10)

    leg_b = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=9, markerfacecolor=SURFACE,
               markeredgecolor=INK2, markeredgewidth=2.2, label="Bản gốc (8/8 bắt)"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=9, markerfacecolor=INK2,
               markeredgecolor=INK2, label="Thêm 2 dep (0/8 bắt)"),
    ]
    ax2.legend(handles=leg_b, loc="lower center", bbox_to_anchor=(0.5, -0.30), ncol=2, fontsize=11)
    hgrid(ax2, "x")

    fig.suptitle("Bỏ nhóm Dependency không vá được lỗ hổng: lỗi chuyển sang SysCall và vỡ qua OS",
                 x=0.05, y=0.985, ha="left", fontsize=15, fontweight="bold", color=INK)
    fig.subplots_adjust(left=0.075, right=0.98, top=0.83, bottom=0.20)

    path, dims = save_chart(fig, FIG, "c29_bo-dep-that-bai")
    return {
        "file": path,
        "pixels": list(dims),
        "os_benign_fpr": {
            v: {
                "runB": {"fp": knB[i][0], "n": knB[i][1], "fpr": round(float(fprB[i]), 4)},
                "runA": {"fp": knA[i][0], "n": knA[i][1], "fpr": round(float(fprA[i]), 4)},
                "paired_onlyA_mal": int(oe_ben.loc[v, "chi_A_doan_doc"]),
                "paired_n": int(oe_ben.loc[v, "n"]),
                "mcnemar_p": float(oe_ben.loc[v, "mcnemar_p"]),
            }
            for i, (v, _) in enumerate(variants)
        },
        "counterfactual_8": {
            v: {
                "pre_caught": caught_pre[i],
                "cf_caught": caught_cf[i],
                "pre_proba_median": round(pre_p[i], 4),
                "cf_proba_median": round(cf_p[i], 4),
                "swap_only_direct_dep_caught": int(ag.loc["Direct_Dependency_Count (1 cot)", v]),
                "swap_only_syscall_caught": int(ag.loc["SysCall (6 cot dem)", v]),
            }
            for i, (v, _) in enumerate(variants)
        },
        "syscall_median_pre_post": [round(sys_pre_med, 1), round(sys_post_med, 1)],
    }


def update_summary_json(extra_info: dict):
    json_path = SLIDE_DIR / "figures" / "so_lieu_cac_bieu_do.json"
    data = json.loads(json_path.read_text(encoding="utf-8"))

    # Fix stale c22 entry to match current DySec-36 zero-out c22 chart
    z = pd.read_csv(RES / "os_zero_out.csv").set_index("nhom_dat_ve_0")
    oe = pd.read_csv(RES / "os_effect.csv")
    oe0 = oe[oe.bien_the == "E0-clean"]
    order = ["không đổi", "TCP (5 cột)", "Install (3 cột dependency)", "Install + TCP"]
    data["c22"] = {
        "zero_out": [[int(z.loc[k, "goi_lanh_bi_doan_nham"]), int(z.loc[k, "tren"])] for k in order],
        "labels": order,
        "os_n": int(oe0["n"].sum()),
        "os_flip": int(oe0["chi_A_doan_doc"].sum() + oe0["chi_B_doan_doc"].sum()),
        "os_p": float(oe0["mcnemar_p"].min()),
    }

    for k, v in extra_info.items():
        data[k] = v

    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"cap nhat {json_path.relative_to(SLIDE_DIR)}")


def main():
    extra_info = {
        "c14_thien-lech-qut": chart_c14_thien_lech_qut(),
        "c20_chi-phi-do-tre": chart_c20_chi_phi_do_tre(),
        "c24_chua-kich-hoat-ttp": chart_c24_chua_kich_hoat_ttp(),
        "c29_bo-dep-that-bai": chart_c29_bo_dep_that_bai(),
    }
    update_summary_json(extra_info)
    print(json.dumps(extra_info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
