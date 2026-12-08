import os

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st

st.set_page_config(page_title="Bike Sharing Dashboard", layout="wide")
sns.set_theme(style="whitegrid")

HIGHLIGHT = "#2E86AB"
BASE = "#C9D6DF"
ACCENT = "#F18F01"
SEASON_ORDER = ["Winter", "Spring", "Summer", "Fall"]
WEATHER_ORDER = ["Cerah", "Berkabut/Berawan", "Hujan/Salju Ringan", "Hujan Lebat/Badai"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

@st.cache_data
def load_data():
    day = pd.read_csv(os.path.join(BASE_DIR, "main_data.csv"), parse_dates=["dteday"])
    hour = pd.read_csv(os.path.join(BASE_DIR, "hour_data.csv"), parse_dates=["dteday"])
    return day, hour

def fmt(n):
    return f"{n:,.0f}".replace(",", ".")

def highlight_colors(values):
    return [HIGHLIGHT if v == max(values) else BASE for v in values]

def label_bars(ax, bars, values, suffix=""):
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v, f"{fmt(v)}{suffix}", ha="center", va="bottom", fontsize=9)

day_df, hour_df = load_data()

# Sidebar 
with st.sidebar:
    st.title("Capital Bikeshare")
    st.caption("Bike Sharing Dataset 2011–2012")
    min_date, max_date = day_df["dteday"].min().date(), day_df["dteday"].max().date()
    date_range = st.date_input("Rentang tanggal", value=(min_date, max_date),
                               min_value=min_date, max_value=max_date)
    seasons = st.multiselect("Musim", SEASON_ORDER, default=SEASON_ORDER)
    weathers = st.multiselect("Kondisi cuaca", [w for w in WEATHER_ORDER if w in day_df["weathersit"].unique()],
                              default=[w for w in WEATHER_ORDER if w in day_df["weathersit"].unique()])

if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
else:
    start = end = pd.to_datetime(date_range[0] if isinstance(date_range, (list, tuple)) else date_range)

day_f = day_df[(day_df["dteday"].between(start, end)) & day_df["season"].isin(seasons) & day_df["weathersit"].isin(weathers)]
hour_f = hour_df[hour_df["dteday"].isin(day_f["dteday"])]

st.title("Dashboard Analisis Penyewaan Sepeda")
st.caption(f"Periode: {start:%d %b %Y} – {end:%d %b %Y} · {len(day_f)} hari terpilih")

if day_f.empty:
    st.warning("Tidak ada data untuk filter yang dipilih. Ubah rentang tanggal, musim, atau cuaca.")
    st.stop()

# Metric
c1, c2, c3, c4 = st.columns(4)
total = day_f["cnt"].sum()
c1.metric("Total penyewaan", fmt(total))
c2.metric("Rata-rata per hari", fmt(day_f["cnt"].mean()))
c3.metric("Pengguna registered", f"{day_f['registered'].sum() / total * 100:.1f}%")
c4.metric("Pengguna casual", f"{day_f['casual'].sum() / total * 100:.1f}%")

# Tren harian
st.subheader("Tren Penyewaan Harian")
fig, ax = plt.subplots(figsize=(14, 4))
daily = day_f.set_index("dteday")[["registered", "casual"]]
ax.plot(daily.index, daily["registered"], color=HIGHLIGHT, linewidth=1.2, label="Registered")
ax.plot(daily.index, daily["casual"], color=ACCENT, linewidth=1.2, label="Casual")
ax.set_ylabel("Penyewaan per hari")
ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: fmt(v)))
ax.legend(loc="upper left")
st.pyplot(fig)

tab1, tab2, tab3, tab4 = st.tabs(["Cuaca & Musim", "Pola per Jam", "Pertumbuhan 2011 vs 2012", "Clustering"])

# Pertanyaan 1
with tab1:
    st.markdown("**Pertanyaan 1:** Seberapa besar pengaruh cuaca dan musim terhadap rata-rata penyewaan harian?")
    col1, col2 = st.columns(2)
    with col1:
        w = day_f.groupby("weathersit")["cnt"].mean().reindex([x for x in WEATHER_ORDER if x in weathers]).dropna()
        fig, ax = plt.subplots(figsize=(7, 4.5))
        bars = ax.bar(w.index, w.values, color=highlight_colors(w.values))
        label_bars(ax, bars, w.values)
        ax.set_title("Rata-rata penyewaan harian per kondisi cuaca", fontweight="bold")
        ax.set_ylabel("Rata-rata penyewaan per hari")
        ax.set_ylim(0, w.max() * 1.15)
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: fmt(v)))
        st.pyplot(fig)
        if "Cerah" in w.index and "Hujan/Salju Ringan" in w.index:
            gap = (1 - w["Hujan/Salju Ringan"] / w["Cerah"]) * 100
            st.info(f"Hari hujan/salju ringan {gap:.0f}% lebih rendah dibanding hari cerah.")
    with col2:
        s = day_f.groupby("season")["cnt"].mean().reindex([x for x in SEASON_ORDER if x in seasons]).dropna()
        fig, ax = plt.subplots(figsize=(7, 4.5))
        bars = ax.bar(s.index, s.values, color=highlight_colors(s.values))
        label_bars(ax, bars, s.values)
        ax.set_title("Rata-rata penyewaan harian per musim", fontweight="bold")
        ax.set_ylabel("Rata-rata penyewaan per hari")
        ax.set_ylim(0, s.max() * 1.15)
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: fmt(v)))
        st.pyplot(fig)
        st.info(f"Musim tertinggi: **{s.idxmax()}** ({fmt(s.max())}/hari) · terendah: **{s.idxmin()}** ({fmt(s.min())}/hari).")

# Pertanyaan 2
with tab2:
    st.markdown("**Pertanyaan 2:** Kapan jam puncak penyewaan pada hari kerja vs libur, dan siapa penggunanya?")
    pattern = hour_f.groupby(["hr", "day_type"])["cnt"].mean().unstack()
    col1, col2 = st.columns([2, 1])
    with col1:
        fig, ax = plt.subplots(figsize=(10, 4.8))
        for col, color in {"Hari Kerja": HIGHLIGHT, "Libur/Akhir Pekan": ACCENT}.items():
            if col in pattern:
                ax.plot(pattern.index, pattern[col], marker="o", markersize=4, color=color, linewidth=2, label=col)
                ax.scatter(pattern[col].idxmax(), pattern[col].max(), s=120, color=color, zorder=5)
        ax.set_xticks(range(24))
        ax.set_xlabel("Jam")
        ax.set_ylabel("Rata-rata penyewaan per jam")
        ax.set_title("Pola penyewaan per jam", fontweight="bold")
        ax.legend()
        st.pyplot(fig)
    with col2:
        rows = {}
        for dt in pattern.columns:
            peak_hrs = pattern[dt].nlargest(3).index.tolist()
            sub = hour_f[(hour_f["day_type"] == dt) & hour_f["hr"].isin(peak_hrs)][["registered", "casual"]].sum()
            rows[dt] = sub / sub.sum() * 100
            st.metric(f"Jam puncak {dt}", ", ".join(f"{h:02d}.00" for h in sorted(peak_hrs)))
        share = pd.DataFrame(rows).T
        fig, ax = plt.subplots(figsize=(5, 4.5))
        ax.bar(share.index, share["registered"], color=HIGHLIGHT, label="Registered")
        ax.bar(share.index, share["casual"], bottom=share["registered"], color=ACCENT, label="Casual")
        for i, (r, c) in enumerate(zip(share["registered"], share["casual"])):
            ax.text(i, r / 2, f"{r:.0f}%", ha="center", color="white", fontweight="bold")
            ax.text(i, r + c / 2, f"{c:.0f}%", ha="center", color="white", fontweight="bold")
        ax.set_ylim(0, 100)
        ax.set_ylabel("Proporsi (%)")
        ax.set_title("Komposisi pengguna di 3 jam puncak", fontweight="bold")
        ax.tick_params(axis="x", labelsize=9)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.32), ncol=2)
        st.pyplot(fig)

# Pertanyaan 3
with tab3:
    st.markdown("**Pertanyaan 3:** Berapa pertumbuhan penyewaan bulanan 2012 dibanding 2011? "
                "*(menggunakan seluruh data agar perbandingan tahun tetap utuh)*")
    monthly = day_df.groupby(["yr", "mnth"])["cnt"].sum().unstack(0)
    monthly["growth"] = (monthly[2012] / monthly[2011] - 1) * 100
    yoy = (monthly[2012].sum() / monthly[2011].sum() - 1) * 100
    m1, m2, m3 = st.columns(3)
    m1.metric("Total 2011", fmt(monthly[2011].sum()))
    m2.metric("Total 2012", fmt(monthly[2012].sum()), f"{yoy:.1f}%")
    m3.metric("Pertumbuhan tertinggi", MONTHS[monthly["growth"].idxmax() - 1], f"{monthly['growth'].max():.0f}%")

    fig, axes = plt.subplots(1, 2, figsize=(15, 4.8))
    x = np.arange(12)
    axes[0].bar(x - 0.2, monthly[2011], width=0.4, color=BASE, label="2011")
    axes[0].bar(x + 0.2, monthly[2012], width=0.4, color=HIGHLIGHT, label="2012")
    axes[0].set_title("Total penyewaan per bulan", fontweight="bold")
    axes[0].yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v/1000:,.0f} rb"))
    axes[0].legend()
    g = monthly["growth"].values
    bars = axes[1].bar(x, g, color=highlight_colors(g))
    label_bars(axes[1], bars, g, "%")
    axes[1].axhline(yoy, color=ACCENT, linestyle="--", label=f"Tahunan ({yoy:.1f}%)")
    axes[1].set_title("Pertumbuhan Year-over-Year per bulan", fontweight="bold")
    axes[1].set_ylabel("Pertumbuhan (%)")
    axes[1].legend()
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(MONTHS)
    st.pyplot(fig)

# Analisis lanjutan
with tab4:
    st.markdown("**Analisis lanjutan:** clustering manual dengan binning (tanpa machine learning).")
    col1, col2 = st.columns(2)
    with col1:
        t = day_f.groupby("temp_group", observed=True)["cnt"].mean()
        order = ["Dingin (<10°C)", "Sejuk (10-20°C)", "Nyaman (20-25°C)", "Hangat (25-30°C)", "Panas (>30°C)"]
        t = t.reindex([o for o in order if o in t.index])
        fig, ax = plt.subplots(figsize=(7, 4.5))
        bars = ax.bar(t.index, t.values, color=highlight_colors(t.values))
        label_bars(ax, bars, t.values)
        ax.set_title("Rata-rata penyewaan per kelompok suhu", fontweight="bold")
        ax.set_ylabel("Rata-rata penyewaan per hari")
        ax.tick_params(axis="x", labelsize=8)
        ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: fmt(v)))
        st.pyplot(fig)
    with col2:
        demand = (pd.crosstab(day_f["season"], day_f["demand_level"], normalize="index") * 100)
        demand = demand.reindex([s for s in SEASON_ORDER if s in demand.index])
        demand = demand[[c for c in ["Low", "Medium", "High"] if c in demand.columns]]
        fig, ax = plt.subplots(figsize=(7, 4.5))
        sns.heatmap(demand, annot=True, fmt=".0f", cmap="Blues", cbar_kws={"label": "% hari"}, ax=ax)
        ax.set_title("Distribusi tingkat permintaan harian per musim (%)", fontweight="bold")
        ax.set_xlabel("Tingkat permintaan (Low ≤ Q1, High > Q3)")
        ax.set_ylabel("")
        st.pyplot(fig)

st.divider()
st.caption("Sumber data: Fanaee-T & Gama (2013), Capital Bikeshare System, Washington D.C")