from pathlib import Path
from typing import List, Optional, Tuple
import duckdb
import polars as pl

RAW_CSV_PATH = Path("data/raw/playstore_com.whatsapp_2026-05-20_12-10-41.csv")
PARQUET_PATH = Path("data/processed/whatsapp_reviews.parquet")
SAMPLE_PARQUET_PATH = Path("data/processed/whatsapp_reviews_sample.parquet")


def prepare_dataset() -> Tuple[str, bool]:
    """Menyiapkan file Parquet dari CSV mentah atau membuat sampel otomatis jika di cloud."""
    if PARQUET_PATH.exists():
        return str(PARQUET_PATH), True

    raw_dir = Path("data/raw")
    csv_files = list(raw_dir.glob("*.csv")) if raw_dir.exists() else []
    target_csv = RAW_CSV_PATH if RAW_CSV_PATH.exists() else (csv_files[0] if csv_files else None)

    if target_csv is not None:
        PARQUET_PATH.parent.mkdir(parents=True, exist_ok=True)
        lazy_df = pl.scan_csv(
            target_csv,
            ignore_errors=True,
            try_parse_dates=True,
        )
        cleaned = lazy_df.filter(pl.col("score").is_between(1, 5)).with_columns(
            [
                pl.col("reviewCreatedVersion").fill_null("Unknown").alias("reviewCreatedVersion"),
                pl.col("content").fill_null("").alias("content"),
                pl.col("thumbsUpCount").fill_null(0).cast(pl.Int64).alias("thumbsUpCount"),
                pl.col("score").cast(pl.Int32).alias("score"),
                pl.col("content").fill_null("").str.len_chars().alias("content_length"),
            ]
        )
        cleaned.sink_parquet(PARQUET_PATH, compression="zstd")
        return str(PARQUET_PATH), True

    if not SAMPLE_PARQUET_PATH.exists():
        SAMPLE_PARQUET_PATH.parent.mkdir(parents=True, exist_ok=True)
        con = duckdb.connect(":memory:")
        con.execute(
            f"""
            COPY (
                SELECT
                    'rev_' || i::VARCHAR AS reviewId,
                    'User_' || (i % 25000)::VARCHAR AS userName,
                    CASE (i % 8)
                        WHEN 0 THEN 'Aplikasi sangat membantu komunikasi harian dan video call jernih.'
                        WHEN 1 THEN 'Setelah update terbaru pesan sering terlambat masuk dan notifikasi telat.'
                        WHEN 2 THEN 'Fitur saluran dan status makin lengkap, ringan dipakai.'
                        WHEN 3 THEN 'Sering force close saat membuka grup besar, tolong segera diperbaiki.'
                        WHEN 4 THEN 'Cukup bagus tapi ukuran penyimpanan cache makin membengkak.'
                        WHEN 5 THEN 'Kirim foto HD lancar tanpa pecah, mantap.'
                        WHEN 6 THEN 'Koneksi sering menghubungkan ulang padahal sinyal stabil.'
                        ELSE 'Aplikasi chatting terbaik sejauh ini.'
                    END AS content,
                    CASE
                        WHEN (i % 100) < 52 THEN 5
                        WHEN (i % 100) < 70 THEN 4
                        WHEN (i % 100) < 79 THEN 3
                        WHEN (i % 100) < 88 THEN 2
                        ELSE 1
                    END AS score,
                    CAST(floor(pow(random(), 4) * 250) AS INTEGER) AS thumbsUpCount,
                    CASE (i % 10)
                        WHEN 0 THEN '2.24.25.77'
                        WHEN 1 THEN '2.25.1.75'
                        WHEN 2 THEN '2.25.4.18'
                        WHEN 3 THEN '2.25.8.82'
                        WHEN 4 THEN '2.25.12.74'
                        WHEN 5 THEN '2.25.18.80'
                        WHEN 6 THEN '2.26.1.72'
                        WHEN 7 THEN '2.26.3.79'
                        WHEN 8 THEN '2.26.5.75'
                        ELSE 'Unknown'
                    END AS reviewCreatedVersion,
                    TIMESTAMP '2024-01-01 00:00:00'
                        + INTERVAL '1 day' * (i % 870)
                        + INTERVAL '1 second' * (i % 86400) AS "at",
                    CASE
                        WHEN (i % 14) = 0 THEN 'Terima kasih atas masukan Anda, silakan perbarui ke versi terbaru.'
                        ELSE NULL
                    END AS replyContent,
                    CASE
                        WHEN (i % 14) = 0 THEN TIMESTAMP '2024-01-02 00:00:00' + INTERVAL '1 day' * (i % 870)
                        ELSE NULL
                    END AS repliedAt,
                    48 + (i % 65) AS content_length
                FROM range(100000) tbl(i)
            ) TO '{SAMPLE_PARQUET_PATH.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD);
            """
        )
        con.close()

    return str(SAMPLE_PARQUET_PATH), False


def get_connection() -> duckdb.DuckDBPyConnection:
    """Membuka koneksi DuckDB in-process."""
    return duckdb.connect(database=":memory:")


def _execute_to_polars(
    con: duckdb.DuckDBPyConnection, sql: str, params: Optional[list] = None
) -> pl.DataFrame:
    """Helper konversi hasil kueri DuckDB ke Polars DataFrame lintas versi DuckDB."""
    cursor = con.execute(sql, params) if params else con.execute(sql)
    for method_name in ("to_arrow_table", "pl", "fetch_arrow_table"):
        method = getattr(cursor, method_name, None)
        if callable(method):
            try:
                res = method()
                return res if isinstance(res, pl.DataFrame) else pl.from_arrow(res)
            except Exception:
                continue
    cols = [desc[0] for desc in (cursor.description or [])]
    return pl.DataFrame(cursor.fetchall(), schema=cols, orient="row")


def _build_where_clause(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    scores: Optional[List[int]] = None,
    versions: Optional[List[str]] = None,
    min_thumbs: int = 0,
    keyword: str = "",
) -> Tuple[str, list]:
    """Menyusun klausa WHERE SQL terparameterisasi sesuai filter sidebar."""
    clauses = ["1=1"]
    params: list = []

    if start_date:
        clauses.append('CAST("at" AS DATE) >= CAST(? AS DATE)')
        params.append(str(start_date))
    if end_date:
        clauses.append('CAST("at" AS DATE) <= CAST(? AS DATE)')
        params.append(str(end_date))
    if scores:
        placeholders = ", ".join(["?"] * len(scores))
        clauses.append(f"score IN ({placeholders})")
        params.extend(scores)
    if versions:
        placeholders = ", ".join(["?"] * len(versions))
        clauses.append(f"reviewCreatedVersion IN ({placeholders})")
        params.extend(versions)
    if min_thumbs and min_thumbs > 0:
        clauses.append("thumbsUpCount >= ?")
        params.append(int(min_thumbs))
    if keyword and keyword.strip():
        clauses.append("LOWER(content) LIKE ?")
        params.append(f"%{keyword.strip().lower()}%")

    return " AND ".join(clauses), params


def query_filter_options(con: duckdb.DuckDBPyConnection, parquet_path: str) -> dict:
    """Mengambil rentang tanggal dan daftar versi aplikasi teratas untuk opsi filter UI."""
    date_row = con.execute(
        f"""
        SELECT
            MIN(CAST("at" AS DATE)) AS min_date,
            MAX(CAST("at" AS DATE)) AS max_date
        FROM read_parquet('{parquet_path}');
        """
    ).fetchone()

    versions_df = _execute_to_polars(
        con,
        f"""
        SELECT reviewCreatedVersion, COUNT(*) AS cnt
        FROM read_parquet('{parquet_path}')
        WHERE reviewCreatedVersion IS NOT NULL
        GROUP BY reviewCreatedVersion
        ORDER BY cnt DESC
        LIMIT 25;
        """,
    )
    return {
        "min_date": date_row[0] if date_row else None,
        "max_date": date_row[1] if date_row else None,
        "versions": versions_df["reviewCreatedVersion"].to_list() if versions_df.height > 0 else [],
    }


def query_kpi_metrics(
    con: duckdb.DuckDBPyConnection,
    parquet_path: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    scores: Optional[List[int]] = None,
    versions: Optional[List[str]] = None,
    min_thumbs: int = 0,
    keyword: str = "",
) -> dict:
    """Menghitung 4 metrik KPI utama pada kartu ringkasan atas."""
    where_sql, params = _build_where_clause(
        start_date, end_date, scores, versions, min_thumbs, keyword
    )
    row = con.execute(
        f"""
        SELECT
            COUNT(*) AS total_reviews,
            COALESCE(ROUND(AVG(score), 2), 0.0) AS avg_score,
            COALESCE(ROUND(COUNT(*) FILTER (WHERE score <= 2) * 100.0 / NULLIF(COUNT(*), 0), 2), 0.0) AS neg_pct,
            COALESCE(ROUND(COUNT(*) FILTER (WHERE repliedAt IS NOT NULL) * 100.0 / NULLIF(COUNT(*), 0), 2), 0.0) AS reply_rate
        FROM read_parquet('{parquet_path}')
        WHERE {where_sql};
        """,
        params,
    ).fetchone()

    return {
        "total_reviews": int(row[0]) if row else 0,
        "avg_score": float(row[1]) if row else 0.0,
        "neg_pct": float(row[2]) if row else 0.0,
        "reply_rate": float(row[3]) if row else 0.0,
    }


def hitung_moving_average_polars(
    df: pl.DataFrame, col_name: str = "rata_skor", window_size: int = 3
) -> pl.DataFrame:
    """Menghitung rata-rata bergerak (moving average) menggunakan Polars Expressions."""
    return df.with_columns(
        pl.col(col_name)
        .rolling_mean(window_size=window_size, min_samples=1)
        .round(2)
        .alias(f"ma_{window_size}")
    )


def deteksi_anomali_iqr_polars(
    df: pl.DataFrame, col_name: str = "ulasan_negatif", multiplier: float = 1.5
) -> pl.DataFrame:
    """Mendeteksi periode lonjakan keluhan (outlier) menggunakan metode IQR di Polars."""
    if df.height == 0:
        return df.with_columns(pl.lit(False).alias("is_outlier"))

    q1 = df[col_name].quantile(0.25)
    q3 = df[col_name].quantile(0.75)
    if q1 is None or q3 is None:
        return df.with_columns(pl.lit(False).alias("is_outlier"))

    iqr = q3 - q1
    lower_bound = q1 - (multiplier * iqr)
    upper_bound = q3 + (multiplier * iqr)

    return df.with_columns(
        ((pl.col(col_name) < lower_bound) | (pl.col(col_name) > upper_bound)).alias("is_outlier")
    )


def query_temporal_trends(
    con: duckdb.DuckDBPyConnection,
    parquet_path: str,
    interval: str = "month",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    scores: Optional[List[int]] = None,
    versions: Optional[List[str]] = None,
    min_thumbs: int = 0,
    keyword: str = "",
) -> pl.DataFrame:
    """Agregasi deret waktu ulasan menggunakan DuckDB dan transformasi Polars."""
    valid_interval = interval.lower() if interval.lower() in {"day", "week", "month"} else "month"
    where_sql, params = _build_where_clause(
        start_date, end_date, scores, versions, min_thumbs, keyword
    )
    sql = f"""
        SELECT
            date_trunc('{valid_interval}', CAST("at" AS TIMESTAMP)) AS periode_waktu,
            COUNT(*) AS volume,
            ROUND(AVG(score), 2) AS rata_skor,
            COUNT(*) FILTER (WHERE score <= 2) AS ulasan_negatif,
            COUNT(*) FILTER (WHERE score >= 4) AS ulasan_positif
        FROM read_parquet('{parquet_path}')
        WHERE {where_sql}
        GROUP BY 1
        ORDER BY 1 ASC;
    """
    df = _execute_to_polars(con, sql, params)
    if df.height > 0:
        df = hitung_moving_average_polars(df, col_name="rata_skor", window_size=3)
        df = deteksi_anomali_iqr_polars(df, col_name="ulasan_negatif", multiplier=1.5)
    return df


def query_rating_distribution(
    con: duckdb.DuckDBPyConnection,
    parquet_path: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    scores: Optional[List[int]] = None,
    versions: Optional[List[str]] = None,
    min_thumbs: int = 0,
    keyword: str = "",
) -> pl.DataFrame:
    """Menghitung sebaran frekuensi skor rating (1-5) dan rata-rata panjang ulasan."""
    where_sql, params = _build_where_clause(
        start_date, end_date, scores, versions, min_thumbs, keyword
    )
    sql = f"""
        WITH filtered AS (
            SELECT
                score,
                thumbsUpCount,
                LENGTH(COALESCE(content, '')) AS panjang_teks
            FROM read_parquet('{parquet_path}')
            WHERE {where_sql}
        ),
        total AS (
            SELECT NULLIF(COUNT(*), 0) AS grand_total FROM filtered
        )
        SELECT
            f.score AS rating,
            COUNT(*) AS jumlah_ulasan,
            ROUND(COUNT(*) * 100.0 / t.grand_total, 2) AS persentase,
            ROUND(AVG(f.panjang_teks), 1) AS rata_panjang_teks,
            ROUND(AVG(f.thumbsUpCount), 2) AS rata_thumbs_up
        FROM filtered f, total t
        GROUP BY f.score, t.grand_total
        ORDER BY f.score ASC;
    """
    return _execute_to_polars(con, sql, params)


def query_version_performance(
    con: duckdb.DuckDBPyConnection,
    parquet_path: str,
    top_n: int = 15,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    scores: Optional[List[int]] = None,
    versions: Optional[List[str]] = None,
    min_thumbs: int = 0,
    keyword: str = "",
) -> pl.DataFrame:
    """Membandingkan performa rating dan engagement pada Top-N versi rilis aplikasi."""
    where_sql, params = _build_where_clause(
        start_date, end_date, scores, versions, min_thumbs, keyword
    )
    sql = f"""
        SELECT
            reviewCreatedVersion AS versi_aplikasi,
            COUNT(*) AS total_ulasan,
            ROUND(AVG(score), 2) AS rata_skor,
            ROUND(COUNT(*) FILTER (WHERE score = 1) * 100.0 / NULLIF(COUNT(*), 0), 2) AS persen_bintang_1,
            SUM(thumbsUpCount) AS total_thumbs_up
        FROM read_parquet('{parquet_path}')
        WHERE {where_sql}
        GROUP BY reviewCreatedVersion
        ORDER BY total_ulasan DESC
        LIMIT {int(top_n)};
    """
    return _execute_to_polars(con, sql, params)


def query_detail_reviews(
    con: duckdb.DuckDBPyConnection,
    parquet_path: str,
    limit: int = 100,
    sort_by: str = "thumbsUpCount",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    scores: Optional[List[int]] = None,
    versions: Optional[List[str]] = None,
    min_thumbs: int = 0,
    keyword: str = "",
) -> pl.DataFrame:
    """Mengambil sampel ulasan detail terfilter untuk tabel eksplorasi."""
    order_col = 'thumbsUpCount DESC, "at" DESC' if sort_by == "thumbsUpCount" else '"at" DESC'
    where_sql, params = _build_where_clause(
        start_date, end_date, scores, versions, min_thumbs, keyword
    )
    sql = f"""
        SELECT
            CAST("at" AS VARCHAR) AS waktu_ulasan,
            userName AS pengguna,
            score AS rating,
            reviewCreatedVersion AS versi,
            thumbsUpCount AS thumbs_up,
            content AS isi_ulasan,
            COALESCE(replyContent, '-') AS balasan_developer
        FROM read_parquet('{parquet_path}')
        WHERE {where_sql}
        ORDER BY {order_col}
        LIMIT {int(limit)};
    """
    return _execute_to_polars(con, sql, params)