import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from io import BytesIO

# =========================================================
# PAGE SETUP
# =========================================================
st.set_page_config(page_title="PoolSeq vs Kapa Dashboard", layout="wide")
st.title("PoolSeq vs Kapa Dashboard")

uploaded_file = st.file_uploader("Upload Excel file", type=["xlsx"])

if uploaded_file is None:
    st.info("Upload your Excel file to begin.")
    st.stop()

# ==============================
# SHEETS
# ==============================
xls = pd.ExcelFile(uploaded_file)
sheets = xls.sheet_names

sheet_options = ["None"] + sheets

# ==============================
# SIDEBAR
# ==============================
st.sidebar.header("Experiment Selection")

st.sidebar.subheader("Experiment A")
pool_A = st.sidebar.selectbox("PoolSeq A", sheets)
kapa_A = st.sidebar.selectbox("Kapa A", sheets)

st.sidebar.subheader("Experiment B (Optional)")
pool_B = st.sidebar.selectbox("PoolSeq B", sheet_options)
kapa_B = st.sidebar.selectbox("Kapa B", sheet_options)

st.sidebar.subheader("Experiment C (Optional)")
pool_C = st.sidebar.selectbox("PoolSeq C", sheet_options)
kapa_C = st.sidebar.selectbox("Kapa C", sheet_options)


# ==============================
# LOAD FUNCTION
# ==============================
def load_pair(pool_sheet, kapa_sheet):
    pool = pd.read_excel(uploaded_file, sheet_name=pool_sheet)
    kapa = pd.read_excel(uploaded_file, sheet_name=kapa_sheet)

    pool.columns = pool.columns.str.strip().str.lower()
    kapa.columns = kapa.columns.str.strip().str.lower()

    pool["method"] = "PoolSeq"
    kapa["method"] = "Kapa"

    df = pd.concat([pool, kapa], ignore_index=True)

    plate_col = [c for c in df.columns if "plate" in c.lower()]
    if plate_col:
        df["plate"] = (
            df[plate_col[0]]
            .astype(str)
            .str.extract(r"(\d+)", expand=False)
            .astype("Int64")
        )
        df = df[df["plate"].notna()]

    return df

raw_A = load_pair(pool_A, kapa_A)

raw_B = None
if pool_B != "None" and kapa_B != "None":
    raw_B = load_pair(pool_B, kapa_B)

raw_C = None
if pool_C != "None" and kapa_C != "None":
    raw_C = load_pair(pool_C, kapa_C)


# ==============================
# SELECT Y COLUMN
# ==============================
numeric_cols = raw_A.select_dtypes(include=np.number).columns.tolist()
y_col = st.selectbox("Select Y-axis", numeric_cols)

# ==============================
# BOXPLOT FUNCTION
# ==============================


def make_boxplot(raw, title):
    df = raw.copy()
    df["y"] = pd.to_numeric(df[y_col], errors="coerce")

    fig, ax = plt.subplots(figsize=(8, 6))

    plates = sorted(df["plate"].dropna().unique())
    xpos = np.arange(len(plates))
    width = 0.35

    colors = {"PoolSeq": "#ED7D31", "Kapa": "#4472C4"}

    cv_labels = []

    y_min = df["y"].min()
    y_max = df["y"].max()
    y_range = y_max - y_min if y_max != y_min else 1

    for i, p in enumerate(plates):
        for m in ["PoolSeq", "Kapa"]:
            vals = df[(df["plate"] == p) & (df["method"] == m)]["y"].dropna()

            if len(vals) == 0:
                continue

            pos = xpos[i] + (-width / 2 if m == "PoolSeq" else width / 2)

            bp = ax.boxplot(
                vals,
                positions=[pos],
                patch_artist=True,
                showfliers=False,
                widths=0.25
            )

            for box in bp["boxes"]:
                box.set_facecolor(colors[m])
                box.set_alpha(0.45)

            if len(vals) > 1:
                cv = np.std(vals, ddof=1) / np.mean(vals) * 100
                cv_labels.append((pos, cv, colors[m]))

    ax.set_ylim(y_min - 0.10 * y_range, y_max + 0.08 * y_range)

    cv_y = y_min - 0.05 * y_range

    for pos, cv, color in cv_labels:
        ax.text(
            pos,
            cv_y,
            f"{cv:.0f}",
            ha="center",
            va="top",
            color=color,
            fontsize=11,
            fontweight="bold"
        )

    ax.text(
        -0.8,
        cv_y,
        "%CV",
        fontsize=11,
        fontweight="bold",
        ha="center"
    )

    # ==================================
    # AUTO-DETECT TARGET NAME FROM SHEET
    # ==================================
        # ==================================
    # AUTO-DETECT TARGET NAME FROM SHEET
    # ==================================

    sheet_name_lower = str(title).lower()

    gene_map = {
        "gfral": "GFRAL",
        "mc4r": "MC4R",
        "pmp22": "PMP22",
        "pcsk9": "PCSK9",
        "htt": "HTT",
        "huntingtin": "HTT"
    }

    gene = None

    for keyword, target in gene_map.items():
        if keyword in sheet_name_lower:
            gene = target
            break

    if gene:
        plot_title = f"PoolSeq vs Kapa Comparison of {gene}"
    else:
        plot_title = "PoolSeq vs Kapa Comparison"

    ax.set_title(
        plot_title,
        fontsize=15,
        fontweight="bold",
        pad=15
    )

    ax.set_xticks(xpos)

    ax.set_xticklabels(
        [f"Plate {int(p)}" for p in plates],
        fontsize=11
    )

    ax.set_ylabel(
        y_col.replace("_", " ").title(),
        fontsize=12,
        fontweight="bold"
    )

    ax.set_xlabel(
        "Plate Number",
        fontsize=12,
        fontweight="bold"
    )

    # Legend
    for method in colors:
        ax.scatter(
            [],
            [],
            color=colors[method],
            label=method
        )

        ax.legend(
        loc="upper right",
        fontsize=10,
        frameon=False
    )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    return fig

def fig_to_bytes(fig):
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
    buf.seek(0)
    return buf

# ==============================
# DISPLAY
# ==============================
# ==============================
# DISPLAY (SMART LAYOUT)
# ==============================

figs = []
titles = []
labels = []

# Always include A
figs.append(make_boxplot(raw_A, pool_A))
titles.append(pool_A)
labels.append("A")

# Optional B
if raw_B is not None:
    figs.append(make_boxplot(raw_B, pool_B))
    titles.append(pool_B)
    labels.append("B")

# Optional C
if raw_C is not None:
    figs.append(make_boxplot(raw_C, pool_C))
    titles.append(pool_C)
    labels.append("C")

# Number of columns depends on how many experiments selected
n = len(figs)
cols = st.columns(n)

for i in range(n):
    with cols[i]:
        st.pyplot(figs[i])

        st.download_button(
            f"Download Plot {labels[i]}",
            fig_to_bytes(figs[i]),
            f"plot_{labels[i]}.png"
        )


