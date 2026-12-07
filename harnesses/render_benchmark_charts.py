#!/usr/bin/env python3
"""Render clean, publication-grade benchmark charts for cam-mcp-benchmark.

All values come from committed benchmark receipts and verified aggregate
lab logs (zero customer identifiers or proprietary geometry).
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "charts"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Cohesive palette matching existing profile_leads_inch plots
BG = "#F7F9FA"
CARD = "#FFFFFF"
INK = "#0F2433"
MUTED = "#526575"
GRID = "#DCE4EA"
BORDER = "#CBD5E1"

C_CAMCRAFT = "#0E7490"   # Teal-blue (Headless CamCraft)
C_MASTERCAM = "#1E293B"  # Deep slate (Mastercam 2027)
C_FREECAD = "#B45309"    # Burnt amber (FreeCAD 26.3)
C_MILLBILL = "#94A3B8"   # Cool grey (MillBill baseline)
C_GOOD = "#0F766E"       # Emerald-teal
C_WARN = "#C2410C"       # Rust orange
C_ACCENT = "#2563EB"     # Royal blue (Frontier)
C_LOCAL = "#0E7490"      # Teal (Bolt 4B local)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "text.color": INK,
    "axes.labelcolor": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.edgecolor": BORDER,
    "figure.facecolor": BG,
    "axes.facecolor": CARD,
})


def style_axes(ax, grid_axis="x"):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(BORDER)
    ax.spines["bottom"].set_color(BORDER)
    ax.grid(axis=grid_axis, color=GRID, linestyle="-", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)


def render_hero_scorecard():
    """Hero 3-panel scorecard: Accuracy, Footprint, and Cycle Time."""
    fig = plt.figure(figsize=(16.2, 6.4), dpi=200)
    fig.patch.set_facecolor(BG)

    fig.text(
        0.02, 0.945,
        "Headless CamCraft & Mastercam 2027 · Complementary Strengths (demo_bracket.step, ±0.1 mm)",
        fontsize=14.8, fontweight="bold", color=INK
    )
    fig.text(
        0.02, 0.902,
        "Both reach ~99.5% geometric accuracy. CamCraft gives agents fast, headless safety rails; Mastercam gives skilled programmers fine control and shorter cycles.",
        fontsize=10.1, color=MUTED
    )

    gs = fig.add_gridspec(
        1, 3,
        left=0.14, right=0.985, top=0.81, bottom=0.15,
        wspace=0.34, width_ratios=[1.15, 0.85, 1.30]
    )

    # ── Panel 1: Surface Accuracy ──
    ax1 = fig.add_subplot(gs[0])
    style_axes(ax1, "x")

    labels = [
        "Shop Repost (Dec 3)\nMastercam 2027",
        "Finish + Threads\nMastercam 2027",
        "Finish + Threads\nFreeCAD 26.3",
        "Finish + Threads\nCamCraft 0.29 fork",
        "Round 1 Auto MCP\nCamCraft 0.28",
        "Round 1 Auto MCP\nMastercam 2027*",
        "Round 1 Auto MCP\nMillBill (FreeCAD)",
    ]
    vals = [99.40, 99.40, 99.48, 99.47, 99.35, 96.99, 90.63]
    colors = [C_MASTERCAM, C_MASTERCAM, C_FREECAD, C_CAMCRAFT, C_CAMCRAFT, "#64748B", C_MILLBILL]

    # Explicit y-positions with clean gap between the two groups
    y = np.array([0.0, 0.95, 1.90, 2.85,  4.35, 5.30, 6.25])
    bars = ax1.barh(y, vals, height=0.66, color=colors, edgecolor="none", zorder=3)
    ax1.set_xlim(86, 102.8)
    ax1.set_ylim(6.95, -0.85)
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=8.3, fontweight="bold", color=INK)
    ax1.set_xlabel("Surface within ±0.1 mm (%)", fontsize=9.2, fontweight="bold", labelpad=6)
    ax1.set_title("1. Geometric Accuracy", fontsize=11.5, fontweight="bold", loc="left", pad=10)

    ax1.axhline(3.60, color=BORDER, linestyle="--", linewidth=1.0, zorder=2)
    ax1.text(86.4, -0.58, "Matched inch finishing + shop proof", fontsize=7.9, color=MUTED, fontweight="bold")
    ax1.text(86.4, 3.86, "Round 1 autonomous MCP (out of box)", fontsize=7.9, color=MUTED, fontweight="bold")

    for bar, v in zip(bars, vals):
        ax1.text(v + 0.25, bar.get_y() + bar.get_height() / 2, f"{v:.2f}%",
                 va="center", ha="left", fontsize=8.4, fontweight="bold", color=INK)

    ax1.text(-0.34, -0.18,
             "*Round 1 Mastercam passed static NC check (0 warnings) while missing all 3 chamfers.",
             transform=ax1.transAxes, fontsize=7.8, color=C_WARN, fontweight="bold")

    # ── Panel 2: Headless Footprint (RAM & Generation Time) ──
    ax2 = fig.add_subplot(gs[1])
    style_axes(ax2, "y")

    systems = ["CamCraft\n(Headless Rust)", "Mastercam 2027\n(Desktop + HASP)"]
    ram_mib = [171, 1638]
    wall_s = [4.4, 8.4]

    x = np.arange(len(systems))
    b_ram = ax2.bar(x, ram_mib, width=0.52, color=[C_CAMCRAFT, C_MASTERCAM], zorder=3)
    ax2.set_ylim(0, 2080)
    ax2.set_xticks(x)
    ax2.set_xticklabels(systems, fontsize=8.8, fontweight="bold", color=INK)
    ax2.set_ylabel("Peak Memory (MiB RSS)", fontsize=9.2, fontweight="bold")
    ax2.set_title("2. Runtime Footprint", fontsize=11.5, fontweight="bold", loc="left", pad=10)

    for bar, mem, sec in zip(b_ram, ram_mib, wall_s):
        mem_lbl = f"{mem} MiB" if mem < 1024 else f"{mem/1024:.2f} GiB"
        ax2.text(bar.get_x() + bar.get_width() / 2, mem + 45,
                 f"{mem_lbl}\n({sec:.1f} s run)",
                 ha="center", va="bottom", fontsize=8.6, fontweight="bold", color=INK)

    ax2.annotate(
        "9.4× less RAM\n1.9× faster run\nNo GUI / dongle",
        xy=(0, 415), xytext=(0.42, 1220),
        ha="center", fontsize=8.4, fontweight="bold", color=C_CAMCRAFT,
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#ECFEFF", edgecolor=C_CAMCRAFT, lw=1.1),
        arrowprops=dict(arrowstyle="->", color=C_CAMCRAFT, lw=1.2, connectionstyle="arc3,rad=0.18")
    )

    ax2.text(0.0, -0.18, "MillBill (FreeCAD + 2 LLM calls): 121.1 s.",
             transform=ax2.transAxes, fontsize=7.8, color=MUTED)

    # ── Panel 3: Posted Cycle Time (Standard Inch) ──
    ax3 = fig.add_subplot(gs[2])
    style_axes(ax3, "x")

    variants = [
        "Air-entry",
        "Air-entry +\nM6 threads",
        "Shop finishing",
        "Shop finishing +\nM6 threads",
    ]
    cc_t = [4.38, 10.60, 8.02, 14.25]
    fc_t = [3.29, 3.83, 4.87, 5.41]
    mc_t = [3.12, 3.61, 4.04, 4.54]

    y3 = np.arange(len(variants))
    h = 0.25
    b1 = ax3.barh(y3 - h, cc_t, height=h, color=C_CAMCRAFT, label="CamCraft 0.29 fork", zorder=3)
    b2 = ax3.barh(y3,     fc_t, height=h, color=C_FREECAD,  label="FreeCAD 26.3", zorder=3)
    b3 = ax3.barh(y3 + h, mc_t, height=h, color=C_MASTERCAM, label="Mastercam 2027", zorder=3)

    ax3.set_xlim(0, 17.8)
    ax3.set_yticks(y3)
    ax3.set_yticklabels(variants, fontsize=8.8, fontweight="bold", color=INK)
    ax3.invert_yaxis()
    ax3.set_xlabel("Estimated Cycle Time (min, incl. tool changes)", fontsize=9.2, fontweight="bold", labelpad=6)
    ax3.set_title("3. Posted Cycle Time (Standard Inch)", fontsize=11.5, fontweight="bold", loc="left", pad=10)

    for bars_grp in (b1, b2, b3):
        for bar in bars_grp:
            w = bar.get_width()
            ax3.text(w + 0.22, bar.get_y() + bar.get_height() / 2, f"{w:.2f}",
                     va="center", ha="left", fontsize=7.9, fontweight="bold", color=INK)

    ax3.legend(loc="lower right", frameon=True, facecolor=CARD, edgecolor=BORDER, fontsize=8.3)

    ax3.annotate(
        "+6.2 min from conservative\n3.28 ipm thread feed\n(Mastercam: 13.78 ipm)",
        xy=(10.65, 0.78), xytext=(10.9, 1.85),
        fontsize=7.8, color=C_WARN, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#FFF7ED", edgecolor=C_WARN, lw=0.95),
        arrowprops=dict(arrowstyle="->", color=C_WARN, lw=1.1, connectionstyle="arc3,rad=-0.15")
    )

    ax3.text(0.0, -0.18, "Dec 3 licensed shop Mastercam repost: 4.99 min (99.40%, 0 plunges/rapids).",
             transform=ax3.transAxes, fontsize=7.8, color=MUTED)

    out = OUT_DIR / "camcraft_vs_mastercam_scorecard.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Wrote {out}")


def render_strategy_depth_ab():
    """Weekend Lab Finding: Depth-Keyed Pocket vs. Adaptive A/B in CamCraft."""
    fig = plt.figure(figsize=(15.4, 6.0), dpi=200)
    fig.patch.set_facecolor(BG)

    fig.text(
        0.025, 0.94,
        "Weekend Lab Finding · Area Clearing by Depth in Headless CamCraft (6061-T6, 12.7 mm 3-Flute)",
        fontsize=14.5, fontweight="bold", color=INK
    )
    fig.text(
        0.025, 0.892,
        "Strategy choice depends on geometry depth: 2D pocket suits shallow cuts (<0.5×D), while tuned HSM adaptive suits deep pockets (>1×D).",
        fontsize=10.2, color=MUTED
    )

    gs = fig.add_gridspec(1, 2, left=0.17, right=0.975, top=0.79, bottom=0.24, wspace=0.52)

    # Left: Shallow 0.24xD (3.03 mm)
    ax1 = fig.add_subplot(gs[0])
    style_axes(ax1, "x")
    s_labels = [
        "2D Pocket (25% ae)\nBest shallow · 4.2× faster",
        "Adaptive (chip-thinned)",
        "Adaptive HSM (10% ae)",
        "Adaptive (CamCraft default)",
    ]
    s_vals = [3.7, 15.5, 21.1, 21.9]
    s_cols = [C_GOOD, "#64748B", "#94A3B8", C_WARN]
    y1 = np.arange(len(s_labels))
    bars1 = ax1.barh(y1, s_vals, height=0.58, color=s_cols, zorder=3)
    ax1.set_xlim(0, 31.5)
    ax1.set_yticks(y1)
    ax1.set_yticklabels(s_labels, fontsize=8.8, fontweight="bold", color=INK)
    ax1.invert_yaxis()
    ax1.set_xlabel("Cycle Time (min · shop median aluminum feeds)", fontsize=9, fontweight="bold")
    ax1.set_title("Shallow Pocket (0.24×D · 3.03 mm deep)", fontsize=11.2, fontweight="bold", loc="left", pad=10)

    # Put long details neatly without overflowing
    ax1.text(3.7 + 0.5, 0, "3.7 min  (8,538 mm³/min)", va="center", ha="left", fontsize=8.4, fontweight="bold", color=C_GOOD)
    ax1.text(15.5 + 0.5, 1, "15.5 min", va="center", ha="left", fontsize=8.4, fontweight="bold", color=INK)
    ax1.text(21.1 + 0.5, 2, "21.1 min", va="center", ha="left", fontsize=8.4, fontweight="bold", color=INK)
    ax1.text(21.1 - 0.6, 2, "avg ae 2.6%", va="center", ha="right", fontsize=8.0, fontweight="bold", color="#FFFFFF")
    ax1.text(21.9 + 0.5, 3, "21.9 min", va="center", ha="left", fontsize=8.4, fontweight="bold", color=C_WARN)
    ax1.text(21.9 - 0.6, 3, "avg ae 4.2% vs 14.6%", va="center", ha="right", fontsize=8.0, fontweight="bold", color="#FFFFFF")

    ax1.text(0.0, -0.23, "Synthetic plate control (3.03 mm): Pocket 3.7 min vs Adaptive 18.2–19.2 min.",
             transform=ax1.transAxes, fontsize=8.0, color=MUTED)

    # Right: Deep 2.1xD (26.67 mm)
    ax2 = fig.add_subplot(gs[1])
    style_axes(ax2, "x")
    d_labels = [
        "Adaptive HSM (2×D ap, 10% ae)\nBest deep · 2.15× faster",
        "2D Pocket (multi-step)",
        "Adaptive (chip-thinned, 5 mm ap)",
        "Adaptive (CamCraft default)",
    ]
    d_vals = [98.0, 210.7, 237.0, 334.0]
    d_cols = [C_CAMCRAFT, C_MASTERCAM, "#64748B", C_WARN]
    y2 = np.arange(len(d_labels))
    bars2 = ax2.barh(y2, d_vals, height=0.58, color=d_cols, zorder=3)
    ax2.set_xlim(0, 440)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(d_labels, fontsize=8.8, fontweight="bold", color=INK)
    ax2.invert_yaxis()
    ax2.set_xlabel("Cycle Time (min · ~2.49M mm³ removal)", fontsize=9, fontweight="bold")
    ax2.set_title("Deep Pocket (2.1×D · 26.7 mm deep)", fontsize=11.2, fontweight="bold", loc="left", pad=10)

    ax2.text(98.0 + 7, 0, "98.0 min  (25,342 mm³/min)", va="center", ha="left", fontsize=8.4, fontweight="bold", color=C_CAMCRAFT)
    ax2.text(210.7 + 7, 1, "210.7 min", va="center", ha="left", fontsize=8.4, fontweight="bold", color=INK)
    ax2.text(210.7 - 8, 1, "11,780 mm³/min", va="center", ha="right", fontsize=8.0, fontweight="bold", color="#FFFFFF")
    ax2.text(237.0 + 7, 2, "237.0 min", va="center", ha="left", fontsize=8.4, fontweight="bold", color=INK)
    ax2.text(334.0 + 7, 3, "334.0 min", va="center", ha="left", fontsize=8.4, fontweight="bold", color=C_WARN)
    ax2.text(334.0 - 8, 3, "3.4× slower than HSM", va="center", ha="right", fontsize=8.0, fontweight="bold", color="#FFFFFF")

    ax2.text(0.0, -0.23, "Band between 0.5×D and 1.0×D: unmeasured — simulate both per part.",
             transform=ax2.transAxes, fontsize=8.0, color=MUTED)

    # Clean 2-line footer banner that fits comfortably inside figure width
    fig.text(
        0.5, 0.055,
        "In-process engagement check (0.25 mm heightmap): Every pocket entry hit 163–180° slotting on cut 1.\n"
        "CamCraft 2D Adaptive ran at ~1/3 of target optimal_load with 145–180° helix-breakout spikes  →  filed upstream as NeoTech/Camcraft#5671.",
        ha="center", va="center", fontsize=8.7, fontweight="bold", color=C_WARN,
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#FFF7ED", edgecolor=C_WARN, lw=1.0)
    )

    out = OUT_DIR / "weekend_strategy_depth_ab.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Wrote {out}")


def render_model_comparison():
    """AI Model Comparison: Structured Workflows vs. Blind Autonomous CAM."""
    fig = plt.figure(figsize=(15.6, 6.4), dpi=200)
    fig.patch.set_facecolor(BG)

    fig.text(
        0.025, 0.942,
        "AI Model Comparison · Where 4B Local Models Match Frontier — and Where Spatial CAM Still Breaks",
        fontsize=14.4, fontweight="bold", color=INK
    )
    fig.text(
        0.025, 0.875,
        "Local 4B Bolt (~8 GB VRAM) matches 35B+ and frontier models on structured shop/CAM pipelines.\n"
        "On blind end-to-end CAM, harness fixes unlocked 100% clean NC posting — isolating real 3D machining judgment as the remaining gap.",
        fontsize=9.5, color=MUTED
    )

    gs = fig.add_gridspec(
        1, 2,
        left=0.17, right=0.975, top=0.775, bottom=0.15,
        wspace=0.38, width_ratios=[1.12, 1.0]
    )

    # ── Panel A: Structured Workflows ──
    ax1 = fig.add_subplot(gs[0])
    style_axes(ax1, "x")

    m_labels = [
        "Bolt E4B (4B local, think ON)",
        "ERNIE",
        "GPT-6 Luna",
        "Bolt E4B (Thinking ON)",
        "Bolt E4B (Thinking OFF)",
        "Inkling 2 Mini",
        "DeepSeek V4 Flash",
        "Bolt E4B (4B local)",
        "Qwen 3.6 35B",
    ]
    m_vals = [96.8, 96.8, 95.2, 95.8, 81.8, 98.72, 98.62, 98.57, 98.50]
    m_notes = [
        "96.8%  (61/63)",
        "96.8%  (61/63)",
        "95.2%  (60/63)",
        "95.8%  (102.5/107)",
        "81.8%  (87.5/107)",
        "98.7%  (3 parts)",
        "98.6%  (3 parts)",
        "98.6%  (3 parts)",
        "98.5%  (8 F/S flags)",
    ]
    m_cols = [
        C_LOCAL, "#64748B", C_ACCENT,
        C_LOCAL, "#94A3B8",
        C_GOOD, "#475569", C_LOCAL, C_FREECAD
    ]
    y_pos = np.array([0.0, 0.85, 1.7,  3.15, 4.0,  5.45, 6.3, 7.15, 8.0])

    bars1 = ax1.barh(y_pos, m_vals, height=0.62, color=m_cols, zorder=3)
    ax1.set_xlim(70, 113)
    ax1.set_ylim(8.65, -0.85)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(m_labels, fontsize=8.5, fontweight="bold", color=INK)
    ax1.set_xlabel("Pass Rate / Mean Surface Accuracy (%)", fontsize=9.2, fontweight="bold")
    ax1.set_title("A. Structured Shop & MillBill Pipelines", fontsize=11.2, fontweight="bold", loc="left", pad=10)

    ax1.axhline(2.42, color=BORDER, linestyle="--", lw=0.9)
    ax1.axhline(4.72, color=BORDER, linestyle="--", lw=0.9)
    ax1.text(70.6, -0.58, "Process-Sheet Packs (63 packs, G6 rule)", fontsize=8.0, color=MUTED, fontweight="bold")
    ax1.text(70.6, 2.68, "Machining Q&A Eval (107 questions)", fontsize=8.0, color=MUTED, fontweight="bold")
    ax1.text(70.6, 4.98, "MillBill 3-Part Surface Match (±0.1 mm)", fontsize=8.0, color=MUTED, fontweight="bold")

    for bar, v, note in zip(bars1, m_vals, m_notes):
        ax1.text(v + 0.5, bar.get_y() + bar.get_height() / 2, note,
                 va="center", ha="left", fontsize=8.0, fontweight="bold", color=INK)

    ax1.text(0.0, -0.17, "2 of 63 packs unpassable due to pack source data (ceiling = 96.8%).",
             transform=ax1.transAxes, fontsize=7.8, color=MUTED)

    # ── Panel B: Blind End-to-End Autonomous Programming ──
    ax2 = fig.add_subplot(gs[1])
    style_axes(ax2, "x")

    b_labels = [
        "Claude Opus 5.5\n(Mastercam MCP)",
        "Bolt E4B · Dec 7\n(CamCraft MCP)",
        "Bolt E4B · Dec 5\n(Mastercam MCP)",
        "Bolt E4B · Baseline\n(Pre-harness fixes)",
    ]
    posted_pct = [100.0, 100.0, 100.0, 0.0]
    pass_pct = [100.0, 0.0, 0.0, 0.0]

    y2 = np.arange(len(b_labels))
    h = 0.34
    b_post = ax2.barh(y2 - h/2, posted_pct, height=h, color=C_CAMCRAFT,
                      label="Clean NC Posted (0 harness faults)", zorder=3)
    b_pass = ax2.barh(y2 + h/2, pass_pct,   height=h, color=C_ACCENT,
                      label="Full-Part Geometry Pass (0 gouges)", zorder=3)

    ax2.set_xlim(0, 105)
    ax2.set_xticks([0, 25, 50, 75, 100])
    ax2.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax2.set_yticks(y2)
    ax2.set_yticklabels(b_labels, fontsize=8.7, fontweight="bold", color=INK)
    ax2.invert_yaxis()
    ax2.set_xlabel("Share of Blind Parts (%)", fontsize=9.2, fontweight="bold")
    ax2.set_title("B. Blind Autonomous CAM (STEP → Posted NC)", fontsize=11.2, fontweight="bold", loc="left", pad=10)

    # Put 100% bar notes cleanly INSIDE the bars in white bold text; 0% notes cleanly to the right of 0
    post_notes = [
        "100% · 3/3 posted ($5.01, 12 min by r06)",
        "100% · 3/3 posted (11 min, 0 harness faults)",
        "100% · 3/3 posted (258 real tool calls)",
        "0% · 0/6 CamCraft · 0/3 Mastercam (harness fails)",
    ]
    pass_notes = [
        "100% · 100.0% surface, 0 gouges (scored pass)",
        "0% · 0/3 pass (faced top only, skipped pocket)",
        "0% · 0/18 dev (7 gouges: 5/7 from Y-up parts)",
        "—",
    ]

    for bar, v, note in zip(b_post, posted_pct, post_notes):
        cy = bar.get_y() + bar.get_height() / 2
        if v >= 50:
            ax2.text(3, cy, note, va="center", ha="left", fontsize=8.0, fontweight="bold", color="#FFFFFF")
        else:
            ax2.text(2.5, cy, note, va="center", ha="left", fontsize=7.9, fontweight="bold", color=MUTED)

    for bar, v, note in zip(b_pass, pass_pct, pass_notes):
        cy = bar.get_y() + bar.get_height() / 2
        if v >= 50:
            ax2.text(3, cy, note, va="center", ha="left", fontsize=8.0, fontweight="bold", color="#FFFFFF")
        else:
            col = C_WARN if note != "—" else MUTED
            ax2.text(2.5, cy, note, va="center", ha="left", fontsize=7.9, fontweight="bold", color=col)

    ax2.legend(loc="lower right", frameon=True, facecolor=CARD, edgecolor=BORDER, fontsize=8.2)

    ax2.text(0.0, -0.17, "Clipper2 edges + grammar proxy + pinned assets isolated real 3D machining judgment.",
             transform=ax2.transAxes, fontsize=7.6, color=C_WARN, fontweight="bold")

    out = OUT_DIR / "ai_model_comparison.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Wrote {out}")


def render_live_agent_mcp_leaderboard():
    """10-Model Live Autonomous CamCraft 0.29 MCP Benchmark on demo_bracket.step."""
    fig = plt.figure(figsize=(16.0, 7.0), dpi=200)
    fig.patch.set_facecolor(BG)

    fig.text(
        0.022, 0.948,
        "Live Autonomous CamCraft 0.29 MCP Benchmark · 10 Models on demo_bracket.step ($0 Cost)",
        fontsize=14.8, fontweight="bold", color=INK
    )
    fig.text(
        0.022, 0.903,
        "Same prompt, isolated workspace (no bash/write), pinned headless CamCraft MCP (158 tools), 12-min cap, exact 600k-point B-rep scoring & ordered entry replay.",
        fontsize=9.8, color=MUTED
    )

    gs = fig.add_gridspec(
        1, 2,
        left=0.175, right=0.98, top=0.81, bottom=0.145,
        wspace=0.30, width_ratios=[1.35, 0.95]
    )

    # ── Panel A: All 10 Models Ranked by Outcome ──
    ax1 = fig.add_subplot(gs[0])
    style_axes(ax1, "x")

    models = [
        "DeepSeek V4.1 Flash",
        "HY4 Flash",
        "Seaglass Alpha",
        "Flint 40B",
        "Nemotron 3.5 Super VL",
        "Nemotron 3.5 Lightning",
        "Iceman",
        "SubQ Savant 1.4",
        "Big Pickle",
        "Bolt E4B (4B local)",
    ]
    scores = [99.47, 99.35, 66.25, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    cols = [
        C_GOOD, C_CAMCRAFT, C_FREECAD,
        C_WARN, "#64748B", "#64748B", "#94A3B8", "#94A3B8", "#94A3B8", "#94A3B8"
    ]
    y = np.array([0.0, 0.9, 1.8,  3.1, 3.95, 4.8, 5.65, 6.5, 7.35, 8.2])

    bars = ax1.barh(y, scores, height=0.64, color=cols, zorder=3)
    ax1.set_xlim(0, 108)
    ax1.set_ylim(8.9, -0.75)
    ax1.set_yticks(y)
    ax1.set_yticklabels(models, fontsize=8.8, fontweight="bold", color=INK)
    ax1.set_xlabel("Swept-Volume Surface Match within ±0.1 mm (%)", fontsize=9.2, fontweight="bold")
    ax1.set_title("A. 10-Model Autonomous Outcomes (Zero Hand-Holding)", fontsize=11.3, fontweight="bold", loc="left", pad=10)

    # Reference line for hand-written Round 1 CamCraft script (99.35%)
    ax1.axvline(99.35, color=C_MASTERCAM, linestyle=":", linewidth=1.2, zorder=2)
    ax1.text(98.5, -0.45, "Round 1 scripted ref (99.35%)", ha="right", fontsize=7.6, color=C_MASTERCAM, fontweight="bold")

    ax1.axhline(2.45, color=BORDER, linestyle="--", linewidth=1.0, zorder=2)
    ax1.text(2.0, 2.72, "Did not post NC within 12-min cap (0 bad G-code escaped CamCraft's verify gate):",
             fontsize=7.9, color=MUTED, fontweight="bold")

    # Crisp text annotations
    ax1.text(3.0, 0.0, "99.47% (99.61% excl. cones) · 0.00% gouge · 6.96 min · 573 s",
             va="center", ha="left", fontsize=8.0, fontweight="bold", color="#FFFFFF")
    ax1.text(3.0, 0.9, "99.35% (99.48% excl. cones) · 0.00% gouge · 7.06 min · 322 s",
             va="center", ha="left", fontsize=8.0, fontweight="bold", color="#FFFFFF")
    ax1.text(3.0, 1.8, "66.25% · 3-op partial post · 0.00% gouge · timed out mid-run",
             va="center", ha="left", fontsize=7.8, fontweight="bold", color="#FFFFFF")

    status_notes = [
        (3.1, "Blocked by verify gate: caught OuterProfile gouge (move 24) before posting", C_WARN),
        (3.95, "Saved 7-op .camproj in 7 turns — timed out on latency before verify/post", INK),
        (4.8, "81 turns / 171 MCP calls — setup-switch loop (post_gate refused empty setup)", MUTED),
        (5.65, "15 turns / 42 MCP calls — built 7 tools & 8 ops, timed out before verify", MUTED),
        (6.5, "31 turns / 44 MCP calls — spent budget on WCS/stock/features before ops", MUTED),
        (7.35, "26 turns / 43 MCP calls — built tools & 5 ops, timed out before verify", MUTED),
        (8.2, "18 turns / 13 MCP calls (194 s) — claimed done without saving or posting NC", C_WARN),
    ]
    for yp, txt, col in status_notes:
        ax1.text(2.0, yp, txt, va="center", ha="left", fontsize=7.9, fontweight="bold", color=col)

    # ── Panel B: Independent Ordered Stock-Entry Replay Catch ──
    ax2 = fig.add_subplot(gs[1])
    style_axes(ax2, "x")

    posted_labels = [
        "Deterministic Ref\n(CamCraft 0.29\nair-entry)",
        "DeepSeek V4.1\nFlash (Auto MCP)",
        "HY4 Flash\n(Auto MCP)",
        "Seaglass Alpha\n(Partial Auto MCP)",
    ]
    plunges = [0, 7, 7, 4]
    rapids = [0, 0, 0, 0]
    y2 = np.arange(len(posted_labels))
    h = 0.34

    b_plg = ax2.barh(y2 - h/2, plunges, height=h, color=C_WARN, label="Endmill axial plunges into stock (0.05 mm replay)", zorder=3)
    b_rap = ax2.barh(y2 + h/2, rapids,  height=h, color=C_MASTERCAM, label="Rapids into remaining stock", zorder=3)

    ax2.set_xlim(0, 9.2)
    ax2.set_xticks([0, 2, 4, 6, 8])
    ax2.set_yticks(y2)
    ax2.set_yticklabels(posted_labels, fontsize=8.5, fontweight="bold", color=INK)
    ax2.invert_yaxis()
    ax2.set_xlabel("Violations Caught by Ordered Dexel Replay (0.05 mm)", fontsize=9.0, fontweight="bold")
    ax2.set_title("B. What Independent Entry Replay Caught", fontsize=11.3, fontweight="bold", loc="left", pad=10)

    plg_inside = [
        "",
        "0.045–0.12 mm³ stepdowns",
        "pocket/slot Z descents",
        "3 ops checked",
    ]
    for bar, v, inside in zip(b_plg, plunges, plg_inside):
        cy = bar.get_y() + bar.get_height() / 2
        if v == 0:
            ax2.text(0.2, cy, "0 plunges · PASS", va="center", ha="left", fontsize=8.1, fontweight="bold", color=C_GOOD)
        else:
            ax2.text(0.22, cy, inside, va="center", ha="left", fontsize=7.9, fontweight="bold", color="#FFFFFF")
            ax2.text(v + 0.2, cy, f"{v} plunges", va="center", ha="left", fontsize=8.2, fontweight="bold", color=C_WARN)
    for bar, v in zip(b_rap, rapids):
        ax2.text(0.2, bar.get_y() + bar.get_height() / 2, "0 rapids into stock",
                 va="center", ha="left", fontsize=7.9, fontweight="bold", color=C_GOOD)

    ax2.legend(loc="lower right", frameon=True, facecolor=CARD, edgecolor=BORDER, fontsize=7.7)

    # Bottom takeaway banner
    fig.text(
        0.5, 0.048,
        "Key insight: DeepSeek V4.1 Flash (99.47%) & HY4 Flash (99.35%) autonomously matched hand-written CAM accuracy at $0 cost, and CamCraft's verify gate blocked bad gouges (Flint 40B).\n"
        "Yet independent ordered entry replay still caught 7 small axial stepdowns in both top runs — proving layered verification beats any single check.",
        ha="center", va="center", fontsize=8.4, fontweight="bold", color=INK,
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#ECFEFF", edgecolor=C_CAMCRAFT, lw=1.0)
    )

    out = OUT_DIR / "live_agent_mcp_leaderboard.png"
    fig.savefig(out, dpi=200)
    plt.close(fig)
    print(f"Wrote {out}")


if __name__ == "__main__":
    render_hero_scorecard()
    render_strategy_depth_ab()
    render_model_comparison()
    render_live_agent_mcp_leaderboard()
