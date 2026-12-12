from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
from typing import Optional
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Customer Shopping Behaviour — Pie & Candlestick",
    page_icon="📊",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent


def locate_csv() -> Optional[Path]:    
    candidates = [
        BASE_DIR / "shopping_behavior_updated (1).csv",
        BASE_DIR / "data" / "shopping_behavior_updated (1).csv",
    ]
    for path in candidates:
        if path.exists():
            return path
    any_csvs = sorted(BASE_DIR.glob("*.csv")) + sorted((BASE_DIR / "data").glob("*.csv")) if (BASE_DIR / "data").exists() else sorted(BASE_DIR.glob("*.csv"))
    return any_csvs[0] if any_csvs else None


@st.cache_data
def load_data(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    df["Age Group"] = pd.cut(
        df["Age"],
        bins=[17, 25, 35, 45, 55, 100],
        labels=["18-25", "26-35", "36-45", "46-55", "56+"],
    ).astype(str)
    return df


def make_candlestick(df: pd.DataFrame, group_col: str, metric_col: str) -> go.Figure:
    grouped = (
        df.groupby(group_col, observed=False)[metric_col]
        .agg(
            low="min",
            open=lambda s: np.percentile(s, 25),
            close=lambda s: np.percentile(s, 50),
            high="max",
            mean="mean",
            count="count",
        )
        .reset_index()
    )

    fig = go.Figure(
        data=[
            go.Candlestick(
                x=grouped[group_col].astype(str),
                open=grouped["open"],
                high=grouped["high"],
                low=grouped["low"],
                close=grouped["close"],
                customdata=np.stack([grouped["mean"], grouped["count"]], axis=-1),
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "High (Max): $%{high:.2f}<br>"
                    "Close (Median): $%{close:.2f}<br>"
                    "Open (Q1): $%{open:.2f}<br>"
                    "Low (Min): $%{low:.2f}<br>"
                    "Mean: $%{customdata[0]:.2f}<br>"
                    "Orders: %{customdata[1]}<extra></extra>"
                ),
            )
        ]
    )
    fig.update_layout(
        title=f"{metric_col} Candlestick by {group_col}",
        xaxis_title=group_col,
        yaxis_title=metric_col,
        xaxis_rangeslider_visible=False,
        height=440,
    )
    return fig


def main() -> None:
    st.title("Customer Shopping Behaviour Analysis")
    st.caption("Powered by `shopping_behavior_updated (1).csv` — Pie & Candlestick view")

    csv_path = locate_csv()
    if csv_path is None:
        st.error("CSV file not found in project folder. Place `shopping_behavior_updated (1).csv` next to `app_csv.py`.")
        st.stop()

    df = load_data(str(csv_path))

    # Sidebar filters
    st.sidebar.header("Filters")
    categories = sorted(df["Category"].dropna().unique().tolist())
    seasons = ["Spring", "Summer", "Fall", "Winter"]
    genders = sorted(df["Gender"].dropna().unique().tolist())
    discounts = sorted(df["Discount Applied"].dropna().unique().tolist())

    sel_cat = st.sidebar.multiselect("Category", categories, default=categories)
    sel_season = st.sidebar.multiselect("Season", seasons, default=seasons)
    sel_gender = st.sidebar.multiselect("Gender", genders, default=genders)
    sel_disc = st.sidebar.multiselect("Discount Applied", discounts, default=discounts)

    filtered = df[
        df["Category"].isin(sel_cat)
        & df["Season"].isin(sel_season)
        & df["Gender"].isin(sel_gender)
        & df["Discount Applied"].isin(sel_disc)
    ].copy()

    st.sidebar.header("Chart Controls")
    pie_dim = st.sidebar.selectbox(
        "Pie Chart Slice By",
        ["Category", "Season", "Gender", "Subscription Status", "Discount Applied", "Payment Method", "Age Group"],
        index=0,
    )
    pie_mode = st.sidebar.radio("Pie Chart Metric", ["Total Spend (USD)", "Number of Purchases"])

    candle_dim = st.sidebar.selectbox(
        "Candlestick Group By",
        ["Season", "Category", "Age Group", "Gender", "Subscription Status", "Discount Applied"],
        index=0,
    )
    candle_metric = st.sidebar.selectbox(
        "Candlestick Numeric Column",
        ["Purchase Amount (USD)", "Review Rating", "Previous Purchases", "Age"],
        index=0,
    )

    # KPIs
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Purchases", f"{len(filtered):,}")
    c2.metric("Total Spend", f"${filtered['Purchase Amount (USD)'].sum():,.0f}")
    c3.metric("Avg. Spend", f"${filtered['Purchase Amount (USD)'].mean():.2f}")
    c4.metric("Avg. Rating", f"{filtered['Review Rating'].mean():.2f} / 5.0")

    left, right = st.columns([1, 1.25])

    with left:
        st.subheader("Pie Chart")
        if pie_mode == "Total Spend (USD)":
            pie_df = (
                filtered.groupby(pie_dim, as_index=False)["Purchase Amount (USD)"]
                .sum()
                .sort_values("Purchase Amount (USD)", ascending=False)
            )
            fig_pie = px.pie(
                pie_df,
                names=pie_dim,
                values="Purchase Amount (USD)",
                title=f"Spend Share by {pie_dim}",
            )
        else:
            pie_df = filtered[pie_dim].value_counts().reset_index()
            pie_df.columns = [pie_dim, "Count"]
            fig_pie = px.pie(
                pie_df,
                names=pie_dim,
                values="Count",
                title=f"Purchase Count Share by {pie_dim}",
            )
        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_pie, use_container_width=True)

    with right:
        st.subheader("Candlestick Chart")
        st.caption("Low = Min | Open = Q1 (25th pct) | Close = Median (50th pct) | High = Max")
        fig_candle = make_candlestick(filtered, candle_dim, candle_metric)
        st.plotly_chart(fig_candle, use_container_width=True)

    with st.expander("View Filtered Rows"):
        st.dataframe(filtered, use_container_width=True)


if __name__ == "__main__":
    main()