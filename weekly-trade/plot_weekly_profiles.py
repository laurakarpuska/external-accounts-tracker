"""Render the weekly-profile research charts from a reproducible JSON payload.

The model and data preparation live in weekly_profile.py. This module only
renders the supplied data: it never fills absent months, forecasts or actuals.
Requires matplotlib; the numerical model itself remains standard-library only.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator


ROOT = Path(__file__).resolve().parent
DEFAULT_OUT = ROOT / "reports" / "weekly-profile"
PT_MONTHS = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
COLORS = {"x": "#087E8B", "m": "#7953A0"}
INK = "#1F2D3D"
MUTED = "#647487"
GREY = "#A2ABB6"
GRID = "#E7ECF0"
BACKGROUND = "#FFFFFF"
CURRENT_BG = "#FFF4DC"


def configure_style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelcolor": MUTED,
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.edgecolor": "#CDD5DD",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.facecolor": BACKGROUND,
        "figure.facecolor": BACKGROUND,
        "savefig.facecolor": BACKGROUND,
        "svg.fonttype": "none",
        "svg.hashsalt": "weekly-trade-profile-v1",
    })


def month_label(month: str, multiline: bool = False) -> str:
    year, number = month.split("-")
    separator = "\n" if multiline else "/"
    return f"{PT_MONTHS[int(number) - 1]}{separator}{year}"


def date_label(value: str | None) -> str:
    if not value:
        return "não informada"
    year, month, day = value[:10].split("-")
    return f"{day}/{month}/{year}"


def numeric_label(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def axis_style(ax):
    ax.set_axisbelow(True)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.xaxis.grid(False)
    ax.tick_params(axis="both", length=0, pad=6)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, min_n_ticks=3))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: numeric_label(x)))


def legend_handles(color: str):
    return [
        Line2D([0], [0], color=color, marker="o", markersize=4,
               linewidth=2.2, label="Projeção com perfil semanal"),
        Line2D([0], [0], color=GREY, linestyle=(0, (4, 3)),
               linewidth=1.6, label="B0: média diária constante"),
        Line2D([0], [0], color=INK, marker="o", linestyle="none",
               markersize=6, label="Realizado mensal"),
    ]


def save_figure(fig, out: Path, name: str):
    out.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "svg"):
        metadata = {"Date": None} if extension == "svg" else {}
        fig.savefig(out / f"{name}.{extension}", dpi=180, metadata=metadata)
        if extension == "svg":
            path = out / f"{name}.{extension}"
            path.write_text("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()) + "\n", encoding="utf-8")
    plt.close(fig)


def validate(data):
    if not data.get("months") or not data.get("stack") or not data.get("profile_curve"):
        raise ValueError("Expected nonempty months, stack and profile_curve in chart data")
    seen = set()
    for month in data["months"]:
        if month["month"] in seen:
            raise ValueError(f"Duplicate chart month: {month['month']}")
        seen.add(month["month"])
        if month["kind"] not in {"backtest", "current"}:
            raise ValueError(f"Unsupported month kind: {month['kind']}")
        for point in month["points"]:
            for field in ("week", "elapsed_days", "x_b0", "m_b0", "x_profile", "m_profile"):
                if not math.isfinite(point[field]):
                    raise ValueError(f"Nonfinite chart value: {month['month']}/{field}")
        for flow in ("x", "m"):
            actual = month.get(f"{flow}_actual")
            if actual is not None and not math.isfinite(actual):
                raise ValueError("Nonfinite monthly actual")


def note(meta):
    test = meta.get("test_months", "—")
    training = meta.get("training_months", "—")
    points = meta.get("forecast_points", "—")
    return (
        f"{test} meses de teste ({points} cortes semanais), em amostra descontínua; "
        f"perfil atual estimado com {training} meses. Histórico reconstruído, sem vintages semanais.\n"
        f"Última divulgação na base: {date_label(meta.get('latest_release'))}. "
        "Calendário do mês corrente provisório. Fonte: base do projeto (MDIC/SECEX e ADVFN)."
    )


def panorama(data, out):
    months = data["months"]
    fig, axes = plt.subplots(2, 1, figsize=(19, 9.5), sharex=True)
    fig.subplots_adjust(left=0.055, right=0.98, top=0.81, bottom=0.17, hspace=0.29)
    fig.text(0.055, 0.956, "Balança comercial | histórico e projeções semanais",
             fontsize=22, fontweight="bold")
    fig.text(0.055, 0.917,
             "Nowcast do fechamento mensal • US$ bilhões FOB • cada bloco mostra um mês observado",
             fontsize=12, color=MUTED)
    handles = legend_handles(COLORS["x"])
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.05, 0.888),
               ncol=3, frameon=False, fontsize=10.5, handlelength=2.8, columnspacing=2.5)
    span = 6.2
    for ax, flow, title in zip(axes, ("x", "m"), ("Exportações (X)", "Importações (M)")):
        color = COLORS[flow]
        for i, month in enumerate(months):
            left = i * span
            live = month["kind"] == "current"
            if live or i % 2 == 0:
                ax.axvspan(left + 0.2, left + span - 0.2,
                           color=CURRENT_BG if live else "#F7F9FB", zorder=0)
            if i:
                ax.axvline(left, color="#DCE3E9", linewidth=0.8)
            points = sorted(month["points"], key=lambda p: p["week"])
            x = [left + p["week"] for p in points]
            if not points:
                continue
            ax.plot(x, [p[f"{flow}_b0"] / 1000 for p in points],
                    color=GREY, linewidth=1.3, linestyle=(0, (4, 3)), zorder=2)
            ax.plot(x, [p[f"{flow}_profile"] / 1000 for p in points],
                    color=color, linewidth=2.0, marker="o", markersize=3.8, zorder=3)
            actual = month.get(f"{flow}_actual")
            if actual is not None:
                ax.scatter(left + 5.2, actual / 1000, color=INK, s=39,
                           edgecolors="white", linewidths=0.7, zorder=5)
            if live:
                last = points[-1][f"{flow}_profile"] / 1000
                ax.annotate(numeric_label(last, 2), (x[-1], last), xytext=(7, 7),
                            textcoords="offset points", color=color, fontsize=10,
                            fontweight="bold", bbox={"facecolor": CURRENT_BG,
                            "edgecolor": "none", "alpha": 0.9, "pad": 1.5})
                ax.text(left + 3.1, 0.97, "Em aberto", color="#94611C", fontsize=8.5,
                        ha="center", va="top", transform=ax.get_xaxis_transform())
        axis_style(ax)
        ax.set_title(title, loc="left", color=color, pad=11)
        ax.set_ylabel("US$ bi", labelpad=9)
        ax.set_xlim(0.2, len(months) * span - 0.2)
        ax.margins(y=0.22)
    axes[-1].set_xticks([i * span + 3.1 for i in range(len(months))],
                       [month_label(m["month"], multiline=True) for m in months])
    axes[-1].tick_params(axis="x", labelsize=10, pad=10)
    fig.text(0.055, 0.105,
             "Dentro de cada bloco: semanas em ordem de divulgação → ponto preto do fechamento. "
             "As linhas não conectam meses distintos.", fontsize=10, color=MUTED)
    fig.text(0.055, 0.049, note(data["meta"]), fontsize=9.1, color=MUTED, linespacing=1.65)
    save_figure(fig, out, "history_projection")


def monthly_grid(data, out, flow):
    months = data["months"]
    ncols = 3
    nrows = math.ceil(len(months) / ncols)
    fig, axs = plt.subplots(nrows, ncols, figsize=(15.8, 2.7 * nrows + 2.6), squeeze=False)
    fig.subplots_adjust(left=0.065, right=0.975, top=0.865, bottom=0.108,
                        hspace=0.51, wspace=0.23)
    color = COLORS[flow]
    title = "Exportações (X)" if flow == "x" else "Importações (M)"
    fig.text(0.065, 0.966, f"{title} | da primeira semana ao fechamento",
             fontsize=22, fontweight="bold")
    fig.text(0.065, 0.937,
             "Projeção do total mensal a cada divulgação • US$ bilhões FOB • escalas próprias por painel",
             fontsize=11.5, color=MUTED)
    fig.legend(handles=legend_handles(color), loc="upper left", bbox_to_anchor=(0.06, 0.919),
               ncol=3, frameon=False, fontsize=10.5, handlelength=2.8, columnspacing=2.0)
    for ax, month in zip(axs.flat, months):
        live = month["kind"] == "current"
        if live:
            ax.set_facecolor(CURRENT_BG)
        points = sorted(month["points"], key=lambda p: p["week"])
        x = [p["week"] for p in points]
        profile = [p[f"{flow}_profile"] / 1000 for p in points]
        b0 = [p[f"{flow}_b0"] / 1000 for p in points]
        ax.plot(x, b0, color=GREY, linestyle=(0, (4, 3)), linewidth=1.6,
                marker="o", markersize=3.0, zorder=2)
        ax.plot(x, profile, color=color, linewidth=2.3, marker="o", markersize=4.6, zorder=3)
        actual = month.get(f"{flow}_actual")
        values = b0 + profile + ([] if actual is None else [actual / 1000])
        if not values:
            raise ValueError(f"No points for monthly panel {month['month']}")
        low, high = min(values), max(values)
        pad = max((high - low) * 0.23, (low + high) / 2 * 0.025, 0.25)
        ax.set_ylim(low - pad, high + pad * 1.5)
        if actual is not None:
            actual /= 1000
            ax.axhline(actual, xmin=0.05, xmax=0.91, color=INK, linewidth=0.8,
                       alpha=0.22, linestyle=(0, (2, 3)), zorder=1)
            ax.scatter(5.2, actual, color=INK, s=48, zorder=5,
                       edgecolors="white", linewidths=0.8)
            ax.annotate(numeric_label(actual, 2), (5.2, actual),
                        xytext=(0, 10), textcoords="offset points",
                        ha="center", fontsize=9, fontweight="bold", color=INK)
        elif points:
            ax.annotate(numeric_label(profile[-1], 2), (x[-1], profile[-1]),
                        xytext=(7, 9), textcoords="offset points", color=color,
                        fontsize=10, fontweight="bold")
            ax.text(0.98, 0.93, "MÊS EM ABERTO", transform=ax.transAxes,
                    ha="right", va="top", color="#94611C", fontsize=8.0, fontweight="bold")
        ax.set_title(month_label(month["month"]), loc="left", fontsize=12, pad=9, color=INK)
        ax.set_xticks([1, 2, 3, 4, 5.2], ["S1", "S2", "S3", "S4", "Real."])
        ax.set_xlim(0.65, 5.7)
        axis_style(ax)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4, min_n_ticks=3))
        ax.tick_params(axis="both", labelsize=9)
    for ax in list(axs.flat)[len(months):]:
        ax.set_visible(False)
    fig.text(0.065, 0.069, "S1–S4: projeções com a informação acumulada até aquela semana. "
             "O realizado é mostrado apenas como ponto de comparação no fechamento.",
             fontsize=9.5, color=MUTED)
    fig.text(0.065, 0.033, note(data["meta"]), fontsize=9.0, color=MUTED, linespacing=1.6)
    save_figure(fig, out, "exports_monthly" if flow == "x" else "imports_monthly")


def stacked_profiles(data, out):
    grouped = defaultdict(list)
    for row in data["stack"]:
        grouped[row["month"]].append(row)
    fig, axes = plt.subplots(1, 2, figsize=(15.8, 7.6), sharex=True)
    fig.subplots_adjust(left=0.07, right=0.975, top=0.76, bottom=0.23, wspace=0.22)
    fig.text(0.07, 0.95, "Semanas empilhadas | o padrão dentro do mês",
             fontsize=23, fontweight="bold")
    fig.text(0.07, 0.901,
             f"{len(grouped)} meses completos • índice da média diária: média do próprio mês = 100",
             fontsize=12, color=MUTED)
    handles = [
        Line2D([0], [0], color="#B1BDCA", linewidth=1.4, label="Cada mês observado"),
        Line2D([0], [0], color=COLORS["x"], linewidth=3, label="Perfil estimado com encolhimento"),
        Line2D([0], [0], color=INK, linewidth=1.1, linestyle=(0, (4, 3)), label="Média mensal = 100"),
    ]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.065, 0.866),
               ncol=3, frameon=False, handlelength=2.6, columnspacing=2.4, fontsize=10.5)
    for ax, flow, title in zip(axes, ("x", "m"), ("Exportações (X)", "Importações (M)")):
        for month, rows in sorted(grouped.items()):
            rows = sorted(rows, key=lambda r: r["week"])
            # Each horizontal segment is the reported weekly daily average,
            # stretched only by its own share of the month's business days.
            values = [r[f"{flow}_index"] for r in rows]
            edges = [rows[0]["progress_mid"] - rows[0]["days"] / rows[0]["total_days"] / 2]
            edges.extend(r["progress_mid"] + r["days"] / r["total_days"] / 2 for r in rows)
            ax.stairs(values, edges, baseline=None, color="#AAB8C6",
                      linewidth=1.0, alpha=0.51, zorder=1)
        curve = sorted(data["profile_curve"], key=lambda p: p["progress"])
        xx = [p["progress"] for p in curve]
        yy = [p[f"{flow}_index"] for p in curve]
        # The payload may contain step boundaries or bin midpoints.
        step = "steps-post" if xx[0] <= 1e-9 and xx[-1] >= 1 - 1e-9 else "steps-mid"
        ax.plot(xx, yy, color=COLORS[flow], linewidth=3.2, drawstyle=step, zorder=5)
        ax.axhline(100, color=INK, linewidth=1.0, linestyle=(0, (4, 3)), zorder=3)
        ax.set_title(title, loc="left", fontsize=14, color=COLORS[flow], pad=14)
        ax.set_xlim(0, 1)
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0%", "25%", "50%", "75%", "100%"])
        ax.set_xlabel("Parcela dos dias úteis do mês", labelpad=10)
        ax.set_ylabel("Índice da média diária", labelpad=10)
        axis_style(ax)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: numeric_label(x, 0)))
    fig.text(0.07, 0.141,
             "Leitura: 110 significa uma média diária 10% acima da média daquele mês; 90, 10% abaixo.",
             fontsize=10.5, color=INK)
    fig.text(0.07, 0.081,
             "Diagnóstico descritivo ex post: a normalização das curvas finas usa o fechamento mensal. "
             "Não é uma surpresa disponível em tempo real.\n"
             "No teste histórico, o perfil é reestimado somente com meses anteriores. "
             "Semanas curtas entram pela quantidade de dias úteis; não são equiparadas à quinta semana.",
             fontsize=9.6, color=MUTED, linespacing=1.7)
    fig.text(0.07, 0.033, "Fonte: base do projeto (snapshots MDIC/SECEX e ADVFN). "
             "Meses sem cobertura completa ou com inconsistência de reconciliação foram excluídos.",
             fontsize=9.0, color=MUTED)
    save_figure(fig, out, "stacked_weeks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_OUT / "chart_data.json")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    validate(data)
    configure_style()
    panorama(data, args.out)
    monthly_grid(data, args.out, "x")
    monthly_grid(data, args.out, "m")
    stacked_profiles(data, args.out)
    print(f"Saved four PNG/SVG charts to {args.out}")


if __name__ == "__main__":
    main()
