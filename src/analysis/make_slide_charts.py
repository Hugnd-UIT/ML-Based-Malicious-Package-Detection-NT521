"""Ve cac bieu do cho slide NT230 (21-KE-HOACH-SLIDE-NT230.md) tu du lieu trong results/ va runs/.

Moi con so doc truc tiep tu file; chi co mot so lieu go tay la mon cua BAI BAO (Bang IV, DySec arXiv:2503.00324),
khai bao o PAPER_ACC ben duoi.

Quy uoc mau (da kiem bang validate_palette.js, ca 5 kiem tra PASS):
    Run A (24.04) = xanh duong  #2a78d6        Run B (20.04) = cam  #eb6834
    "nhom tai lap / dieu kien thi nghiem" = tim #6250d6       "bai bao / moc doi chieu" = xam #8a8984
Chay: python -m analysis.make_slide_charts --out ../../NT230/slide  (xuat PNG 200 dpi + SVG)
"""
import argparse
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

try:
    from .analyze_run import wilson
except ImportError:
    import math

    def wilson(k: int, n: int, z: float = 1.96):
        if n == 0:
            return (float("nan"), float("nan"))
        p = k / n
        d = 1 + z * z / n
        c = (p + z * z / (2 * n)) / d
        h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
        return (max(0.0, c - h), min(1.0, c + h))

ROOT = Path(__file__).resolve().parent.parent          # SanPhamTaiLap hoac slide
RES = (ROOT / "results") if (ROOT / "results").exists() else (ROOT / "ma-tai-lap" / "results")
RUNS = ROOT.parent / "runs"

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, VIOLET, GRAY = "#2a78d6", "#eb6834", "#6250d6", "#8a8984"
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]   # sequential blue
PAPER_ACC = {"RF": 0.9599, "DT": 0.9402, "SVM": 0.9528, "GB": 0.9411}                  # Bang IV, cot Combined

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 14,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": False, "legend.frameon": False,
})
W, H = 10, 5.625   # 16:9


def vn(x, nd=1, pct=False):
    """Dinh dang so kieu Viet (dau phay)."""
    s = f"{x * (100 if pct else 1):.{nd}f}".replace(".", ",")
    return s + ("%" if pct else "")


def new(w=W, h=H):
    fig, ax = plt.subplots(figsize=(w, h))
    return fig, ax


def finish(fig, outdir, name):
    fig.tight_layout()
    fig.savefig(outdir / f"{name}.png", dpi=200)
    fig.savefig(outdir / f"{name}.svg")
    plt.close(fig)
    print("ve", name)


def hgrid(ax, axis="x"):
    ax.grid(axis=axis, color=GRID, linewidth=1)
    ax.set_axisbelow(True)


# ---------------------------------------------------------------- slide 4 (Hung)
def c04(out):
    sp = pp = both = none = 0
    for f in (RUNS / "runB_malicious" / "out").glob("*/*_install_log.txt"):
        t = f.read_text(errors="ignore")
        a, b = "setup.py" in t, ("pyproject.toml" in t)
        if a and b: both += 1
        elif a: sp += 1
        elif b: pp += 1
        else: none += 1
    labels = ["chỉ setup.py", "chỉ pyproject.toml\n(build backend)", "cả hai", "log không nêu tệp cấu hình\n(lỗi ở bước build dependencies)"]
    vals = [sp, pp, both, none]
    fig, ax = new()
    y = np.arange(len(vals))[::-1]
    ax.barh(y, vals, height=0.5, color=BLUE)
    for yi, v in zip(y, vals):
        ax.text(v + 1.2, yi, f"{v}  ({vn(v / sum(vals), 0, True)})", va="center", color=INK, fontsize=15)
    ax.set_yticks(y); ax.set_yticklabels(labels)
    ax.set_xlabel(f"Số gói độc (n = {sum(vals)}, Run B)")
    ax.set_xlim(0, max(vals) * 1.3); hgrid(ax)
    finish(fig, out, "c04_co-che-kich-hoat")
    return dict(setup=sp, pyproject=pp, both=both, none=none)


# ---------------------------------------------------------------- slide 12 (Hoang)
def c12(out):
    r = pd.read_csv(RES / "results.csv")
    r = r[r.variant == "E0-clean"].groupby("model").tail(1).set_index("model")
    models = ["RF", "DT", "SVM", "GB"]
    ours = [float(r.loc[m, "test_acc"]) for m in models]
    paper = [PAPER_ACC[m] for m in models]
    fig, ax = new()
    y = np.arange(len(models))[::-1]
    for yi, a, b in zip(y, paper, ours):
        ax.plot([a, b], [yi, yi], color=GRID, linewidth=3, zorder=1)
    ax.scatter(paper, y, s=170, color=GRAY, zorder=3, label="Bài báo (Bảng IV)")
    ax.scatter(ours, y, s=170, color=VIOLET, zorder=3, label="DySec")
    for yi, a, b in zip(y, paper, ours):
        lo, hi = sorted([a, b])
        ax.text(lo - 0.003, yi, vn(lo, 4), ha="right", va="center", color=INK2, fontsize=13)
        ax.text(hi + 0.003, yi, vn(hi, 4), ha="left", va="center", color=INK2, fontsize=13)
        d = (b - a) * 100
        ax.text(1.012, yi, f"{'+' if d >= 0 else '−'}{vn(abs(d), 1)} điểm", ha="left", va="center",
                color=INK, fontsize=14, fontweight="bold")
    ax.set_yticks(y); ax.set_yticklabels(models, fontsize=16)
    ax.set_xlim(0.88, 1.07); ax.set_xlabel("Test Accuracy trên tập test của tác giả")
    ax.set_xticks([0.88, 0.90, 0.92, 0.94, 0.96, 0.98, 1.00]); ax.set_xticklabels([vn(v, 2) for v in [0.88, 0.90, 0.92, 0.94, 0.96, 0.98, 1.00]])
    ax.legend(loc="lower left", bbox_to_anchor=(0, -0.28), ncol=2); hgrid(ax)
    finish(fig, out, "c12_tai-lap-vs-bai")


# ---------------------------------------------------------------- slide 13 (Hoang)
def c13(out):
    d = pd.read_csv(RES / "diag_rf.csv")
    names = {"bai bao: 100 cay, depth 8, sqrt": "Theo bài: độ sâu 8, mặc định",
             "depth 16": "Độ sâu 16",
             "depth khong gioi han": "Độ sâu không giới hạn",
             "depth khong gioi han, 300 cay": "Không giới hạn độ sâu, 300 cây",
             "depth 8, max_features=0.3": "Độ sâu 8, max_features = 0,3"}
    order = ["bai bao: 100 cay, depth 8, sqrt", "depth 16", "depth khong gioi han",
             "depth khong gioi han, 300 cay", "depth 8, max_features=0.3"]
    d = d.set_index("cau_hinh").loc[order]
    fig, ax = new()
    y = np.arange(len(d))[::-1]
    ax.axvline(0.9599, color=GRAY, linestyle=(0, (5, 4)), linewidth=2, zorder=1)
    ax.text(0.9599 + 0.0015, len(d) - 0.2, "Bài báo: 0,9599", ha="left", va="bottom", color=INK2, fontsize=13)
    ax.scatter(d.test_acc, y, s=190, color=VIOLET, zorder=3)
    for yi, v in zip(y, d.test_acc):
        if v > 0.9599:
            ax.text(v + 0.003, yi, vn(v, 4), ha="left", va="center", color=INK, fontsize=14, fontweight="bold")
        else:
            ax.text(v - 0.003, yi, vn(v, 4), ha="right", va="center", color=INK2, fontsize=13)
    ax.set_yticks(y); ax.set_yticklabels([names[k] for k in d.index])
    ax.set_xlim(0.89, 0.985); ax.set_ylim(-0.6, len(d) - 0.05)
    ax.set_xlabel("Test Accuracy của Random Forest (52.910 cột đầu vào)")
    ticks = [0.90, 0.92, 0.94, 0.96, 0.98]; ax.set_xticks(ticks); ax.set_xticklabels([vn(v, 2) for v in ticks])
    hgrid(ax)
    finish(fig, out, "c13_rf-chan-doan")


# ---------------------------------------------------------------- slide 14 (Hoang)
def c14(out):
    fig, axes = plt.subplots(1, 2, figsize=(W, 4.9))
    for ax, run, title in zip(axes, ["runA", "runB"], ["Run A (Ubuntu 24.04)", "Run B (Ubuntu 20.04)"]):
        m = json.load(open(RES / f"{run}_analysis" / "metrics.json"))["metrics"]
        M = np.array([[m["TP"], m["FN"]], [m["FP"], m["TN"]]])
        rowsum = M.sum(axis=1, keepdims=True)
        ax.imshow(M / rowsum, cmap=matplotlib.colors.ListedColormap(SEQ), vmin=0, vmax=1)
        for i in range(2):
            for j in range(2):
                frac = M[i, j] / rowsum[i, 0]
                ax.text(j, i, f"{M[i, j]}\n{vn(frac, 1, True)}", ha="center", va="center", fontsize=19, fontweight="bold",
                        color="white" if frac > 0.5 else INK)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["Đoán độc", "Đoán lành"], fontsize=14)
        ax.set_yticks([0, 1]); ax.set_yticklabels(["Thực tế độc", "Thực tế lành"], fontsize=14)
        ax.tick_params(length=0); ax.xaxis.tick_top()
        for s in ax.spines.values(): s.set_visible(False)
        lo, hi = m["recall_wilson"]
        ax.set_xlabel(f"{title}\nrecall {vn(m['recall'], 1, True)} (CI {vn(lo, 1, True)} – {vn(hi, 1, True)})  ·  FPR {vn(m['fpr'], 1, True)}",
                      fontsize=13, color=INK, labelpad=10)
    finish(fig, out, "c14_ma-tran-nham-lan")


# ---------------------------------------------------------------- slide 15 (Hoang)
def c15(out):
    w = pd.read_csv(RES / "window_exp_runB.csv")
    s = w[w["T"] == 120].strace_span_s.astype(float)
    fig, ax = new()
    bins = np.arange(0, 125, 5)
    cnt, edges = np.histogram(s, bins=bins)
    ax.bar(edges[:-1] + 2.5, cnt, width=4.2, color=BLUE)
    ax.axvline(120, color=GRAY, linestyle=(0, (5, 4)), linewidth=2)
    ax.text(118, cnt.max() * 0.62, "cửa sổ quan sát\n120 giây", ha="right", color=INK2, fontsize=13)
    n30 = int((s > 30).sum())
    ax.text(30, cnt.max() * 0.35, f"{n30}/{len(s)} gói có strace\ndài hơn 30 giây", color=INK, fontsize=14, ha="left")
    ax.text(edges[0] + 8, cnt.max() * 0.97, f"trung vị {vn(s.median(), 0)} giây", color=INK, fontsize=15, fontweight="bold", va="top")
    ax.set_xlabel("Thời gian strace thực tế của mỗi gói (giây)"); ax.set_ylabel("Số gói (n = 270)")
    ax.set_xlim(0, 125); hgrid(ax, "y")
    finish(fig, out, "c15_thoi-gian-strace")
    return dict(median=float(s.median()), over30=n30)


# ---------------------------------------------------------------- slide 16 (Hoang)
def c16(out):
    rows = {}
    for run in ("A", "B"):
        b = pd.read_csv(RES / f"baselines_cv_run{run}.csv")
        g = b[b.model == "GB"].set_index("feature_set")
        a = b[b.feature_set.str.startswith("dynamic 36")].iloc[0]
        rows[run] = [g.loc["static", "f1_mean"], g.loc["dynamic", "f1_mean"], g.loc["dynamic+static", "f1_mean"], a.f1_mean]
    cats = ["Tĩnh", "Động", "Tĩnh + động", "Mô hình tác giả\n(train CSV gốc →\ntest 269 gói)"]
    fig, ax = new()
    x = np.arange(len(cats)); bw = 0.34
    for off, run, col, lab in [(-bw / 2 - 0.01, "A", BLUE, "Run A"), (bw / 2 + 0.01, "B", ORANGE, "Run B")]:
        ax.bar(x + off, rows[run], width=bw, color=col, label=lab, edgecolor=SURFACE, linewidth=2)
        for xi, v in zip(x + off, rows[run]):
            ax.text(xi, v + 0.012, vn(v, 3), ha="center", va="bottom", color=INK, fontsize=12.5)
    ax.axvline(2.5, color=GRAY, linestyle=(0, (2, 3)), linewidth=1.5)
    ax.text(2.54, 1.17, "khác giao thức →", ha="left", color=INK2, fontsize=12)
    ax.text(2.46, 1.17, "← CV trong 269 gói", ha="right", color=INK2, fontsize=12)
    ax.set_xticks(x); ax.set_xticklabels(cats); ax.set_ylim(0, 1.24)
    ax.set_ylabel("F1 (gói độc là lớp dương)"); ax.legend(loc="upper left", ncol=2); hgrid(ax, "y")
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0]); ax.set_yticklabels([vn(v, 2) for v in [0, 0.25, 0.5, 0.75, 1.0]])
    finish(fig, out, "c16_baseline-f1")


# ---------------------------------------------------------------- slide 17 (Hoang)
def c17(out):
    data = {}
    for run in ("A", "B"):
        e = pd.read_csv(RES / f"run{run}_analysis" / "errors.csv")
        et = e.error_type.fillna("")
        data[run] = (int(et.str.startswith("FN-E").sum()), int(et.str.startswith("FN-A").sum()))
    fig, ax = new(h=4.2)
    y = [1, 0]
    for yi, run in zip(y, ["A", "B"]):
        e_, a_ = data[run]
        ax.barh(yi, e_, height=0.5, color=VIOLET, edgecolor=SURFACE, linewidth=2)
        ax.barh(yi, a_, height=0.5, left=e_, color=GRAY, edgecolor=SURFACE, linewidth=2)
        ax.text(e_ / 2, yi, f"{e_}", ha="center", va="center", color="white", fontsize=18, fontweight="bold")
        ax.text(e_ + a_ / 2, yi, f"{a_}", ha="center", va="center", color="white", fontsize=16, fontweight="bold")
    ax.set_yticks(y); ax.set_yticklabels(["Run A\n(24.04)", "Run B\n(20.04)"], fontsize=15)
    ax.set_xlabel("Số gói độc bị bỏ sót (FN)"); ax.set_xlim(0, 60); hgrid(ax)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=VIOLET, label="cài thành công, có dependency thật"),
                       Patch(color=GRAY, label="cài không thành công")], loc="upper center",
              bbox_to_anchor=(0.5, -0.28), ncol=2, fontsize=13)
    finish(fig, out, "c17_phan-loai-fn")
    return data


# ---------------------------------------------------------------- slide 18 (Hoang)
def c18(out):
    fig, ax = new()
    x = np.arange(2); bw = 0.32
    info = {}
    for off, run, col, lab in [(-bw / 2 - 0.01, "A", BLUE, "Run A (24.04)"), (bw / 2 + 0.01, "B", ORANGE, "Run B (20.04)")]:
        s = pd.read_csv(RES / f"run{run}_analysis" / "strata.csv")
        s = s[s.tang == "b_deps"].copy(); s["gia_tri"] = s["gia_tri"].astype(float).astype(int); s = s.set_index("gia_tri")
        rec = np.array([s.loc[0, "recall"], s.loc[1, "recall"]]) * 1.0
        lo = np.array([s.loc[0, "recall_lo"], s.loc[1, "recall_lo"]]); hi = np.array([s.loc[0, "recall_hi"], s.loc[1, "recall_hi"]])
        n = [int(s.loc[0, "N_doc"]), int(s.loc[1, "N_doc"])]
        ax.bar(x + off, rec, width=bw, color=col, label=lab, edgecolor=SURFACE, linewidth=2)
        ax.errorbar(x + off, rec, yerr=[rec - lo, hi - rec], fmt="none", ecolor=INK2, elinewidth=1.6, capsize=5, zorder=4)
        ax.scatter(x + off, rec, s=110, color=col, edgecolor=SURFACE, linewidth=2, zorder=5, clip_on=False)
        for xi, r_, h_, nn in zip(x + off, rec, hi, n):
            k = int(round(r_ * nn))
            ax.text(xi, h_ + 0.03, f"{vn(r_, 1, True)}\n{k}/{nn}", ha="center", va="bottom", color=INK, fontsize=13)
        info[run] = (rec.tolist(), n)
    ax.set_xticks(x); ax.set_xticklabels(["Gói độc KHÔNG có dependency", "Gói độc CÓ dependency"], fontsize=15)
    ax.set_ylim(0, 1.28); ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0]); ax.set_yticklabels([vn(v, 0, True) for v in [0, .25, .5, .75, 1.0]])
    ax.set_ylabel("Recall (thanh = khoảng tin cậy Wilson 95%)"); ax.legend(loc="upper right"); hgrid(ax, "y")
    finish(fig, out, "c18_recall-theo-dependency")
    return info


# ---------------------------------------------------------------- slide 19 (Dang)
def c19(out):
    pre = pd.read_csv(RES / "runB_scored_E0-clean.csv").set_index("Package_Name")
    post = pd.read_csv(RES / "runB_cf_scored_E0-clean.csv").set_index("Package_Name")
    pk = post.index.tolist()
    d = pd.DataFrame({"pre": pre.loc[pk, "proba_malicious"], "post": post.loc[pk, "proba_malicious"]}).sort_values("pre", ascending=False)
    fig, ax = new()
    y = np.arange(len(d))[::-1]
    ax.axvline(0.5, color=GRAY, linestyle=(0, (5, 4)), linewidth=2, zorder=1)
    for yi, (a, b) in zip(y, zip(d.pre, d.post)):
        ax.plot([a, b], [yi, yi], color=GRID, linewidth=3, zorder=1)
    ax.scatter(d.pre, y, s=170, facecolor=SURFACE, edgecolor=VIOLET, linewidth=3, zorder=3, label="nguyên bản (0 dependency)")
    ax.scatter(d.post, y, s=170, color=VIOLET, zorder=3, label="thêm 2 dependency (payload không đổi)")
    ax.set_yticks(y); ax.set_yticklabels([re.sub(r"-\d.*$", "", p) for p in d.index], fontsize=13)
    ax.set_xlim(-0.02, 1.04); ax.set_ylim(-0.6, len(d) - 0.3)
    ax.text(0.5, len(d) - 0.35, "ngưỡng 0,5", ha="center", va="bottom", color=INK2, fontsize=12)
    ax.text(0.25, -0.58, "← đoán lành", ha="center", va="bottom", color=INK2, fontsize=12)
    ax.text(0.75, -0.58, "đoán độc →", ha="center", va="bottom", color=INK2, fontsize=12)
    ax.set_xlabel("Xác suất độc (DySec, GB)"); ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.38), ncol=2, fontsize=12.5)
    ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels([vn(v, 2) for v in [0, .25, .5, .75, 1]]); hgrid(ax)
    finish(fig, out, "c19_phan-chung-truoc-sau")
    return dict(pre_med=float(d.pre.median()), post_med=float(d.post.median()))


# ---------------------------------------------------------------- slide 21 (Dang)
def c21(out):
    from matplotlib.patches import FancyBboxPatch

    g = pd.read_csv(RES / "ablate_by_group.csv").set_index("nhom_doi")
    d = pd.read_csv(RES / "ablate_dependency.csv")
    d = d[d.variant == "E0-clean"].set_index("dieu_kien")

    p_pre = float(d.loc["1. PRE (goc, 0 dependency)", "proba_trung_vi"])
    p_cf = float(d.loc["2. CF (+2 dependency that)", "proba_trung_vi"])
    p_dep = float(d.loc["3. PRE + chi dependency cua CF", "proba_trung_vi"])
    p_rev = float(d.loc["4. CF + dependency tra ve cua PRE", "proba_trung_vi"])

    n_pre = int(g.loc["(khong doi gi - PRE)", "E0-clean"])
    n_sys = int(g.loc["SysCall (6 cot dem)", "E0-clean"])
    n_open = int(g.loc["Opensnoop (7 cot duong dan)", "E0-clean"])
    n_ftop = int(g.loc["Filetop (2 cot + 3 text)", "E0-clean"])
    n_tcp = int(g.loc["TCP (4 cot + 1 text)", "E0-clean"])
    n_pat = int(g.loc["Pattern (10 text)", "E0-clean"])
    n_dep3_fwd = int(g.loc["Install 3 cot", "E0-clean"])
    n_dep1_fwd = int(g.loc["Direct_Dependency_Count (1 cot)", "E0-clean"])
    n_cf = int(g.loc["(doi het - CF)", "E0-clean"])
    n_dep3_rev = int(d.loc["4. CF + dependency tra ve cua PRE", "bat_duoc_tren_8"])

    NAVY = "#162B4D"
    fig = plt.figure(figsize=(10.5, 6.0), facecolor=SURFACE)
    ax = fig.add_axes([0.02, 0.115, 0.96, 0.745])
    ax.set_facecolor(SURFACE)
    ax.set_xlim(-7.45, 16.0)
    ax.set_ylim(0.0, 11.75)

    for spine in ("top", "right", "left", "bottom"):
        ax.spines[spine].set_visible(False)
    ax.set_yticks([])
    ax.set_xticks([0, 2, 4, 6, 8])
    ax.set_xticklabels(["0", "2", "4", "6", "8"], fontsize=11.5, color=INK2)
    ax.tick_params(axis="x", length=4, color="#C8C7C2", pad=4)

    # Title & subtitle in figure coordinates
    fig.text(0.028, 0.955, "Tách biến chứng minh nhân quả 2 chiều trên DySec",
             fontsize=16.5, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text(0.028, 0.902,
             "Thử tráo riêng từng nhóm đặc trưng giữa bản gốc (đang bắt 8/8) và bản phản chứng (đang lọt 0/8) trên 8 gói độc",
             fontsize=11.0, color=INK2, ha="left", va="top")

    # Helper to draw rounded group card with numbered header pill
    def draw_card(y0, y1, fc, ec, lw, num, pill_col, head_bold, head_rest="", head_col=NAVY, rest_x=None):
        card = FancyBboxPatch(
            (-7.30, y0), 23.15, y1 - y0,
            boxstyle="round,pad=0.0,rounding_size=0.18",
            facecolor=fc, edgecolor=ec, linewidth=lw, zorder=1
        )
        ax.add_patch(card)
        yc = y1 - 0.36
        pill = FancyBboxPatch(
            (-7.02, yc - 0.19), 0.56, 0.38,
            boxstyle="round,pad=0.0,rounding_size=0.12",
            facecolor=pill_col, edgecolor="none", zorder=4
        )
        ax.add_patch(pill)
        ax.text(-6.74, yc, str(num), ha="center", va="center",
                fontsize=10.5, fontweight="bold", color="white", zorder=5)
        ax.text(-6.28, yc, head_bold, ha="left", va="center",
                fontsize=11.5, fontweight="bold", color=head_col, zorder=5)
        if head_rest:
            rx = rest_x if rest_x is not None else (-6.28 + len(head_bold) * 0.19)
            ax.text(rx, yc, head_rest,
                    ha="left", va="center", fontsize=10.3, color=INK2, zorder=5)

    # Draw 3 group cards
    draw_card(5.48, 11.65, "#F5F7FB", "#D2DFEE", 1.3,
              1, BLUE, "Thử tráo riêng 5 nhóm hành vi khác",
              "(từ bản gốc đang bắt 8/8)", head_col=NAVY, rest_x=0.35)
    draw_card(2.38, 5.18, "#FFF5EF", ORANGE, 1.8,
              2, ORANGE, "Chiều thuận: CHỈ tráo cột Dependency",
              "(từ bản gốc đang bắt 8/8)", head_col="#C94A18", rest_x=0.80)
    draw_card(0.15, 2.08, "#F4F2FD", VIOLET, 1.8,
              3, VIOLET, "Chiều ngược: Từ bản đang lọt (0/8), CHỈ trả Dependency về 0",
              "", head_col="#4937B5")

    # Subtle vertical gridlines restricted inside each card's bar area
    for y_lo, y_hi in [(5.62, 10.75), (2.52, 4.35), (0.30, 1.32)]:
        for gx in (0, 2, 4, 6, 8):
            ax.plot([gx, gx], [y_lo, y_hi],
                    color="#CFCFC9" if gx == 0 else "#E3E5EA",
                    linewidth=1.2 if gx == 0 else 0.9,
                    linestyle="-" if gx == 0 else "--", zorder=2)

    # ---------------- GROUP 1: Baseline + 5 behavior groups ----------------
    y_base = 10.35
    ax.barh(y_base, n_pre, height=0.46, color=GRAY, edgecolor=SURFACE, linewidth=1.2, zorder=3)
    ax.text(-0.30, y_base, "Bản gốc (0 dependency)", ha="right", va="center",
            fontsize=11.0, fontweight="bold", color=INK, zorder=5)
    ax.text(n_pre + 0.28, y_base, f"{n_pre}/8", ha="left", va="center",
            fontsize=11.5, fontweight="bold", color=NAVY, zorder=5)
    ax.text(n_pre + 1.25, y_base, f"·  xác suất độc {vn(p_pre, 1, True)}", ha="left", va="center",
            fontsize=10.5, color=INK2, zorder=5)

    # Subtle divider between baseline and 5 swapped groups
    ax.plot([-7.00, 15.55], [9.82, 9.82], color="#DCE4F0", linewidth=0.9, linestyle=":", zorder=2)

    g1_rows = [
        ("Chỉ tráo SysCall (6 cột)", n_sys),
        ("Chỉ tráo Opensnoop / đọc file (7 cột)", n_open),
        ("Chỉ tráo Filetop (5 cột)", n_ftop),
        ("Chỉ tráo TCP / mạng (5 cột)", n_tcp),
        ("Chỉ tráo Pattern / chuỗi lệnh (10 cột)", n_pat),
    ]
    g1_ys = [9.30, 8.50, 7.70, 6.90, 6.10]
    for yi, (lab, val) in zip(g1_ys, g1_rows):
        ax.barh(yi, val, height=0.46, color=BLUE, edgecolor=SURFACE, linewidth=1.2, zorder=3)
        ax.text(-0.30, yi, lab, ha="right", va="center", fontsize=10.8, color=INK, zorder=5)
        ax.text(val + 0.28, yi, f"{val}/8", ha="left", va="center",
                fontsize=11.0, fontweight="bold", color=BLUE, zorder=5)

    # Right-side bracket + callout box for the 5 blue bars
    bx = 9.40
    ax.plot([bx - 0.18, bx, bx, bx - 0.18], [g1_ys[0], g1_ys[0], g1_ys[-1], g1_ys[-1]],
            color=BLUE, linewidth=1.6, zorder=4)
    ax.plot([bx, bx + 0.25], [7.70, 7.70], color=BLUE, linewidth=1.6, zorder=4)
    callout = FancyBboxPatch(
        (9.68, 6.62), 5.82, 2.16,
        boxstyle="round,pad=0.0,rounding_size=0.16",
        facecolor="#E9F2FD", edgecolor=BLUE, linewidth=1.3, zorder=3
    )
    ax.add_patch(callout)
    ax.text(12.59, 8.20, "5 nhóm hành vi khác", ha="center", va="center",
            fontsize=11.5, fontweight="bold", color=NAVY, zorder=5)
    ax.text(12.59, 7.62, "→ KHÔNG lừa được DySec", ha="center", va="center",
            fontsize=12.0, fontweight="bold", color=BLUE, zorder=5)
    ax.text(12.59, 7.04, "(cả 5 đều vẫn bắt đủ 8/8)", ha="center", va="center",
            fontsize=10.0, color=INK2, zorder=5)

    # ---------------- GROUP 2: Forward Dependency swap ----------------
    y_dep = 3.88
    ax.text(-0.30, y_dep + 0.16, "Chỉ tráo cột Dependency", ha="right", va="center",
            fontsize=11.3, fontweight="bold", color=NAVY, zorder=5)
    ax.text(-0.30, y_dep - 0.25, f"(1 cột Direct_Dependency_Count cũng {n_dep1_fwd}/8)",
            ha="right", va="center", fontsize=9.3, color=INK2, zorder=5)

    ax.scatter([n_dep3_fwd], [y_dep], s=145, color=ORANGE, edgecolor="white", linewidth=2.0, zorder=5)
    # Highlight callout pill for 0/8 drop
    drop_pill = FancyBboxPatch(
        (0.45, y_dep - 0.36), 15.05, 0.72,
        boxstyle="round,pad=0.0,rounding_size=0.14",
        facecolor="#FFE8DC", edgecolor=ORANGE, linewidth=1.2, zorder=3
    )
    ax.add_patch(drop_pill)
    ax.text(0.80, y_dep, f"← {n_dep3_fwd}/8 — LỌT SẠCH!", ha="left", va="center",
            fontsize=12.0, fontweight="bold", color="#D14912", zorder=5)
    ax.text(5.45, y_dep,
            f"·  Xác suất độc tụt {vn(p_pre, 1, True)} → {vn(p_dep, 1, True)} (nhóm 3 cột)",
            ha="left", va="center", fontsize=10.8, fontweight="bold", color=NAVY, zorder=5)

    # Full counterfactual reference row
    y_cf = 2.84
    ax.text(-0.30, y_cf, "Bản phản chứng đầy đủ (+2 dependency thật)",
            ha="right", va="center", fontsize=10.0, color=INK2, zorder=5)
    ax.scatter([n_cf], [y_cf], s=95, color="#A6A5A0", edgecolor="white", linewidth=1.6, zorder=5)
    ax.text(0.45, y_cf, f"{n_cf}/8  ·  xác suất độc {vn(p_cf, 1, True)}  (mốc so sánh)",
            ha="left", va="center", fontsize=10.2, color=INK2, zorder=5)

    # ---------------- GROUP 3: Reverse Dependency restore ----------------
    y_rev = 0.82
    ax.text(-0.30, y_rev + 0.18, "Chỉ trả nhóm Dependency về 0", ha="right", va="center",
            fontsize=11.2, fontweight="bold", color=NAVY, zorder=5)
    ax.text(-0.30, y_rev - 0.24, "(giữ nguyên SysCall/mạng phình to)",
            ha="right", va="center", fontsize=9.5, color=INK2, zorder=5)

    ax.barh(y_rev, n_dep3_rev, height=0.52, color=VIOLET, edgecolor=SURFACE, linewidth=1.4, zorder=3)
    ax.text(n_dep3_rev + 0.30, y_rev + 0.21, f"{n_dep3_rev}/8 — BẮT LẠI NGAY!",
            ha="left", va="center", fontsize=12.0, fontweight="bold", color=VIOLET, zorder=5)
    ax.text(n_dep3_rev + 0.30, y_rev - 0.23,
            f"Xác suất độc bật lên {vn(p_rev, 1, True)}",
            ha="left", va="center", fontsize=10.8, fontweight="bold", color=NAVY, zorder=5)

    # Centered x-axis label directly under the 0..8 bar region
    ax.text(4.0, -0.92, "Số gói độc bị DySec bắt (trên 8 gói phản chứng)",
            ha="center", va="top", fontsize=11.5, fontweight="bold", color=INK2)

    fig.savefig(out / "c21_tach-bien.png", dpi=200)
    fig.savefig(out / "c21_tach-bien.svg")
    plt.close(fig)
    print("ve c21_tach-bien")
    return dict(pre=p_pre, dep_3col_fwd=p_dep, direct_1col_fwd_caught=n_dep1_fwd, cf=p_cf, dep_3col_rev=p_rev)


# ---------------------------------------------------------------- slide 22 (Dang)
def c22(out):
    z = pd.read_csv(RES / "os_zero_out.csv").set_index("nhom_dat_ve_0")
    oe = pd.read_csv(RES / "os_effect.csv")
    oe0 = oe[oe.bien_the == "E0-clean"]
    n_os = int(oe0["n"].sum())
    n_flip = int(oe0["chi_A_doan_doc"].sum() + oe0["chi_B_doan_doc"].sum())
    p_os = float(oe0["mcnemar_p"].min())

    order = [
        ("không đổi", "Gốc\n(đủ 36 đặc trưng)", BLUE),
        ("TCP (5 cột)", "Tắt nhóm TCP\n(5 cột)", BLUE),
        ("Install (3 cột dependency)", "Tắt nhóm Dependency\n(3 cột)", ORANGE),
        ("Install + TCP", "Tắt cả TCP +\nDependency", ORANGE),
    ]
    ks = [int(z.loc[k, "goi_lanh_bi_doan_nham"]) for k, _, _ in order]
    ns = [int(z.loc[k, "tren"]) for k, _, _ in order]
    fp = np.array([k / n for k, n in zip(ks, ns)])
    ci = np.array([wilson(k, n) for k, n in zip(ks, ns)])
    cols = [c for _, _, c in order]

    fig, ax = new()
    x = np.arange(len(order))
    bw = 0.48
    ax.bar(x, fp, width=bw, color=cols, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax.errorbar(x, fp, yerr=[fp - ci[:, 0], ci[:, 1] - fp], fmt="none",
                ecolor=INK2, elinewidth=1.6, capsize=5, zorder=4)
    ax.scatter(x, fp, s=110, color=cols, edgecolor=SURFACE, linewidth=2, zorder=5, clip_on=False)
    for xi, f_, k, n, h_ in zip(x, fp, ks, ns, ci[:, 1]):
        ax.text(xi, h_ + 0.03, f"{vn(f_, 1, True)}\n{k}/{n}",
                ha="center", va="bottom", color=INK, fontsize=13.5,
                fontweight="bold" if k > 0 else "normal")

    ax.set_xticks(x)
    ax.set_xticklabels([lab for _, lab, _ in order], fontsize=13)
    ax.set_ylim(0, 1.18)
    ax.set_yticks([0, .25, .5, .75, 1])
    ax.set_yticklabels([vn(v, 0, True) for v in [0, .25, .5, .75, 1]])
    ax.set_ylabel("Tỉ lệ báo nhầm FPR (thanh = CI Wilson 95%)", fontsize=13)
    ax.set_title("FPR của DySec trên 111 gói lành Run A khi tắt từng nhóm đặc trưng",
                 loc="left", fontsize=14.5, fontweight="bold", color=INK, pad=24)
    ax.text(0.0, 1.02, f"Đổi 20.04 ↔ 24.04 trên {n_os} gói: {n_flip} đổi nhãn (p = {vn(p_os, 1)})",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=12.5, color=INK2, style="italic")
    hgrid(ax, "y")
    finish(fig, out, "c22_fpr-he-dieu-hanh")
    return dict(zero_out=[(k, n) for k, n in zip(ks, ns)], os_n=n_os, os_flip=n_flip, os_p=p_os)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    info = {}
    for fn in (c04, c12, c13, c14, c15, c16, c17, c18, c19, c21, c22):
        r = fn(out)
        if r is not None: info[fn.__name__] = r
    (out / "so_lieu_cac_bieu_do.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
