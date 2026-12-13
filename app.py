import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from src.queries import (
    get_connection,
    prepare_dataset,
    query_detail_reviews,
    query_filter_options,
    query_kpi_metrics,
    query_rating_distribution,
    query_temporal_trends,
    query_version_performance,
)

# Konfigurasi Halaman Streamlit
st.set_page_config(
    page_title="Dashboard Analitik Ulasan WhatsApp (5M Rows)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def init_dataset():
    """Menyiapkan path file Parquet dan mengambil metadata filter awal."""
    parquet_path, is_full = prepare_dataset()
    con = get_connection()
    try:
        options = query_filter_options(con, parquet_path)
    finally:
        con.close()
    return parquet_path, is_full, options


@st.cache_data(show_spinner=False)
def cached_kpi(parquet_path, start_date, end_date, scores, versions, min_thumbs, keyword):
    con = get_connection()
    try:
        return query_kpi_metrics(
            con, parquet_path, start_date, end_date, scores, versions, min_thumbs, keyword
        )
    finally:
        con.close()


@st.cache_data(show_spinner=False)
def cached_temporal(
    parquet_path, interval, start_date, end_date, scores, versions, min_thumbs, keyword
):
    con = get_connection()
    try:
        return query_temporal_trends(
            con, parquet_path, interval, start_date, end_date, scores, versions, min_thumbs, keyword
        ).to_pandas()
    finally:
        con.close()


@st.cache_data(show_spinner=False)
def cached_distribution(
    parquet_path, start_date, end_date, scores, versions, min_thumbs, keyword
):
    con = get_connection()
    try:
        return query_rating_distribution(
            con, parquet_path, start_date, end_date, scores, versions, min_thumbs, keyword
        ).to_pandas()
    finally:
        con.close()


@st.cache_data(show_spinner=False)
def cached_versions(
    parquet_path, top_n, start_date, end_date, scores, versions, min_thumbs, keyword
):
    con = get_connection()
    try:
        return query_version_performance(
            con, parquet_path, top_n, start_date, end_date, scores, versions, min_thumbs, keyword
        ).to_pandas()
    finally:
        con.close()


@st.cache_data(show_spinner=False)
def cached_details(
    parquet_path, limit, sort_by, start_date, end_date, scores, versions, min_thumbs, keyword
):
    con = get_connection()
    try:
        return query_detail_reviews(
            con, parquet_path, limit, sort_by, start_date, end_date, scores, versions, min_thumbs, keyword
        ).to_pandas()
    finally:
        con.close()


# Inisialisasi Data
parquet_path, is_full_dataset, filter_opts = init_dataset()

# Header Utama
st.title("📊 Dashboard Analitik Ulasan WhatsApp Messenger")
st.markdown(
    "Eksplorasi interaktif sentimen pengguna, dinamika rating, dan performa versi rilis aplikasi "
    "menggunakan **DuckDB**, **Polars**, dan **Streamlit**."
)

if is_full_dataset:
    st.success("Mode Dataset Penuh aktif (membaca file Parquet hasil konversi dataset Kaggle).")
else:
    st.info(
        "Mode Dataset Sampel Cloud aktif (100.000 baris simulasi terstruktur untuk lingkungan deployment)."
    )

# --- Sidebar Filters ---
st.sidebar.header("🔍 Filter Eksplorasi")

min_date = filter_opts["min_date"]
max_date = filter_opts["max_date"]

if min_date and max_date:
    date_range = st.sidebar.date_input(
        "Rentang Tanggal Ulasan:",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, (tuple, list)):
        start_date = str(date_range[0]) if len(date_range) >= 1 else str(min_date)
        end_date = str(date_range[1]) if len(date_range) >= 2 else start_date
    else:
        start_date = end_date = str(date_range)
else:
    start_date, end_date = None, None

selected_scores = st.sidebar.multiselect(
    "Skor Rating (Bintang 1–5):",
    options=[1, 2, 3, 4, 5],
    default=[1, 2, 3, 4, 5],
)

selected_versions = st.sidebar.multiselect(
    "Filter Versi Aplikasi (Top 25):",
    options=filter_opts["versions"],
    default=[],
    help="Kosongkan untuk menampilkan seluruh versi aplikasi.",
)

min_thumbs = st.sidebar.slider(
    "Minimum Dukungan (Thumbs Up):",
    min_value=0,
    max_value=100,
    value=0,
    step=5,
)

keyword_search = st.sidebar.text_input(
    "Cari Kata Kunci Ulasan:",
    placeholder="Contoh: error, video call, notifikasi...",
)

st.sidebar.divider()
granularity_label = st.sidebar.radio(
    "Agregasi Waktu Tren:",
    options=["Bulanan", "Mingguan", "Harian"],
    index=0,
    horizontal=True,
)
interval_map = {"Bulanan": "month", "Mingguan": "week", "Harian": "day"}
selected_interval = interval_map[granularity_label]

# --- KPI Metric Cards ---
kpi = cached_kpi(
    parquet_path,
    start_date,
    end_date,
    selected_scores,
    selected_versions,
    min_thumbs,
    keyword_search,
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Ulasan Terfilter", f"{kpi['total_reviews']:,}")
col2.metric("Rata-rata Skor Rating", f"{kpi['avg_score']:.2f} / 5.00")
col3.metric("Proporsi Ulasan Negatif (1–2★)", f"{kpi['neg_pct']:.2f}%")
col4.metric("Tingkat Respons Developer", f"{kpi['reply_rate']:.2f}%")

st.divider()

if kpi["total_reviews"] == 0:
    st.warning("Tidak ada ulasan yang cocok dengan kombinasi filter saat ini. Coba longgarkan filter.")
    st.stop()

# --- Tabs Visualisasi ---
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📈 Tren Temporal & Anomali",
        "📊 Distribusi Rating",
        "🚀 Performa Versi Aplikasi",
        "📋 Eksplorasi Ulasan Detail",
    ]
)

with tab1:
    st.subheader(f"Dinamika Volume & Rata-rata Rating ({granularity_label})")
    df_temp = cached_temporal(
        parquet_path,
        selected_interval,
        start_date,
        end_date,
        selected_scores,
        selected_versions,
        min_thumbs,
        keyword_search,
    )

    if not df_temp.empty:
        fig_temp = make_subplots(specs=[[{"secondary_y": True}]])
        fig_temp.add_trace(
            go.Bar(
                x=df_temp["periode_waktu"],
                y=df_temp["volume"],
                name="Volume Ulasan",
                marker_color="rgba(147, 197, 253, 0.55)",
            ),
            secondary_y=False,
        )
        fig_temp.add_trace(
            go.Scatter(
                x=df_temp["periode_waktu"],
                y=df_temp["rata_skor"],
                mode="lines+markers",
                name="Rata-rata Skor",
                line=dict(color="#1d4ed8", width=2),
            ),
            secondary_y=True,
        )
        fig_temp.add_trace(
            go.Scatter(
                x=df_temp["periode_waktu"],
                y=df_temp["ma_3"],
                mode="lines",
                name="Moving Average (3 Periode)",
                line=dict(color="#16a34a", width=2.5, dash="dash"),
            ),
            secondary_y=True,
        )
        fig_temp.update_layout(
            template="plotly_white",
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(rangeslider=dict(visible=True)),
        )
        fig_temp.update_yaxes(title_text="Jumlah Ulasan", secondary_y=False)
        fig_temp.update_yaxes(title_text="Skor Rating (1–5)", range=[1, 5.2], secondary_y=True)
        st.plotly_chart(fig_temp, use_container_width=True)

        outliers = df_temp[df_temp["is_outlier"]]
        if not outliers.empty:
            st.warning(
                f"Terdeteksi **{len(outliers)} periode anomali** dengan lonjakan ulasan negatif "
                f"di atas batas normal (metode IQR)."
            )
            st.dataframe(
                outliers[["periode_waktu", "volume", "ulasan_negatif", "rata_skor"]],
                use_container_width=True,
            )

with tab2:
    st.subheader("Sebaran Skor Rating & Karakteristik Panjang Ulasan")
    df_dist = cached_distribution(
        parquet_path,
        start_date,
        end_date,
        selected_scores,
        selected_versions,
        min_thumbs,
        keyword_search,
    )

    if not df_dist.empty:
        c_left, c_right = st.columns(2)
        with c_left:
            fig_bar = px.bar(
                df_dist,
                x="rating",
                y="jumlah_ulasan",
                text="persentase",
                color="rating",
                color_continuous_scale="RdYlGn",
                labels={"rating": "Skor Bintang", "jumlah_ulasan": "Jumlah Ulasan"},
                title="Proporsi Jumlah Ulasan per Skor Rating",
                template="plotly_white",
            )
            fig_bar.update_traces(texttemplate="%{text}%", textposition="outside")
            fig_bar.update_layout(coloraxis_showscale=False)
            st.plotly_chart(fig_bar, use_container_width=True)

        with c_right:
            fig_len = px.bar(
                df_dist,
                x="rating",
                y="rata_panjang_teks",
                color="rata_thumbs_up",
                color_continuous_scale="Blues",
                labels={
                    "rating": "Skor Bintang",
                    "rata_panjang_teks": "Rata-rata Panjang Karakter",
                    "rata_thumbs_up": "Rata-rata Thumbs Up",
                },
                title="Rata-rata Panjang Teks & Engagement per Rating",
                template="plotly_white",
            )
            st.plotly_chart(fig_len, use_container_width=True)

with tab3:
    st.subheader("Perbandingan Kualitas Antar Versi Rilis Aplikasi")
    top_n_ver = st.slider("Jumlah Versi Teraktif yang Ditampilkan:", 5, 25, 15)
    df_ver = cached_versions(
        parquet_path,
        top_n_ver,
        start_date,
        end_date,
        selected_scores,
        selected_versions,
        min_thumbs,
        keyword_search,
    )

    if not df_ver.empty:
        fig_ver = px.bar(
            df_ver.sort_values("total_ulasan", ascending=True),
            x="total_ulasan",
            y="versi_aplikasi",
            orientation="h",
            color="rata_skor",
            color_continuous_scale="RdYlGn",
            range_color=[1, 5],
            hover_data=["persen_bintang_1", "total_thumbs_up"],
            labels={
                "total_ulasan": "Total Ulasan",
                "versi_aplikasi": "Versi Aplikasi",
                "rata_skor": "Rata-rata Skor",
            },
            title=f"Top {top_n_ver} Versi Aplikasi Berdasarkan Volume Ulasan & Rata-rata Skor",
            template="plotly_white",
        )
        st.plotly_chart(fig_ver, use_container_width=True)

with tab4:
    st.subheader("Sampel Ulasan Pengguna Terfilter")
    c_sort, c_lim = st.columns([2, 1])
    sort_choice = c_sort.selectbox(
        "Urutkan Berdasarkan:",
        options=["thumbsUpCount", "at"],
        format_func=lambda x: "Paling Banyak Disetujui (Thumbs Up)" if x == "thumbsUpCount" else "Terbaru",
    )
    limit_rows = c_lim.selectbox("Jumlah Baris:", options=[50, 100, 250], index=1)

    df_detail = cached_details(
        parquet_path,
        limit_rows,
        sort_choice,
        start_date,
        end_date,
        selected_scores,
        selected_versions,
        min_thumbs,
        keyword_search,
    )
    st.dataframe(df_detail, use_container_width=True)

    csv_bytes = df_detail.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Unduh Ringkasan Ulasan (CSV)",
        data=csv_bytes,
        file_name="ringkasan_ulasan_whatsapp.csv",
        mime="text/csv",
    )