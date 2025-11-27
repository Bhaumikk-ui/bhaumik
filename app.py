import datetime as dt
import requests

import yfinance as yf
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------
# PAGE CONFIG
# ----------------------------------------------------
st.set_page_config(
    page_title="India Financial Market Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("📊 India Financial Market Dashboard")
st.caption("Live Indian indices, charts & business news – powered by Yahoo Finance & NewsAPI")

# ----------------------------------------------------
# CONSTANTS
# ----------------------------------------------------
INDICES = {
    "Nifty 50": "^NSEI",
    "Sensex": "^BSESN",
    "Bank Nifty": "^NSEBANK",
    "Nifty IT": "^CNXIT",
}

NEWS_API_KEY = st.secrets.get("NEWS_API_KEY", None)  # Add in Streamlit secrets


# ----------------------------------------------------
# HELPER FUNCTIONS
# ----------------------------------------------------
@st.cache_data(ttl=600)
def get_history(ticker: str, start: dt.date, end: dt.date):
    """Download historical data for an index from Yahoo Finance."""
    df = yf.download(ticker, start=start, end=end)
    if df.empty:
        return None
    return df


@st.cache_data(ttl=300)
def get_latest_quote(ticker: str):
    """Get the latest quote (today's OHLC) for an index."""
    hist = yf.Ticker(ticker).history(period="1d")
    if hist.empty:
        return None
    row = hist.iloc[-1]
    return {
        "last": float(row["Close"]),
        "open": float(row["Open"]),
        "high": float(row["High"]),
        "low": float(row["Low"]),
    }


@st.cache_data(ttl=600)
def fetch_india_business_news(page_size: int = 10):
    """Fetch India business/market news using NewsAPI."""
    if not NEWS_API_KEY:
        return None

    url = (
        "https://newsapi.org/v2/top-headlines?"
        "country=in&category=business&"
        f"pageSize={page_size}&apiKey={NEWS_API_KEY}"
    )
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if data.get("status") != "ok":
            return None
        return data.get("articles", [])
    except Exception:
        return None


def make_price_chart(df, title: str):
    """Create a Plotly line chart for Close price."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["Close"],
            mode="lines",
            name="Close",
        )
    )
    fig.update_layout(
        title=title,
        xaxis_title="Date",
        yaxis_title="Index Level",
        height=350,
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig


# ----------------------------------------------------
# SIDEBAR – CONTROLS
# ----------------------------------------------------
st.sidebar.header("⚙️ Controls")

default_start = dt.date(2021, 1, 1)
start_date = st.sidebar.date_input("Start date", value=default_start)
end_date = st.sidebar.date_input("End date", value=dt.date.today())

if start_date >= end_date:
    st.sidebar.error("Start date must be before end date.")

selected_indices = st.sidebar.multiselect(
    "Select indices to view",
    list(INDICES.keys()),
    default=["Nifty 50", "Sensex", "Bank Nifty"],
)

show_news = st.sidebar.checkbox("Show business & market news", value=True)

st.sidebar.markdown("---")
st.sidebar.caption("Data: Yahoo Finance (indices) & NewsAPI (news)")


# ----------------------------------------------------
# TOP SECTION – LIVE INDEX SNAPSHOT
# ----------------------------------------------------
st.subheader("📈 Live Index Snapshot")

if not selected_indices:
    st.info("Select at least one index from the sidebar to view data.")
else:
    cols = st.columns(len(selected_indices))
    for col, name in zip(cols, selected_indices):
        ticker = INDICES[name]
        quote = get_latest_quote(ticker)
        with col:
            st.markdown(f"**{name}**")
            if quote:
                change = quote["last"] - quote["open"]
                pct_change = (change / quote["open"]) * 100 if quote["open"] else 0
                arrow = "🔺" if change >= 0 else "🔻"
                st.metric(
                    label="Last Price",
                    value=f"{quote['last']:.2f}",
                    delta=f"{arrow} {change:.2f} ({pct_change:.2f}%)",
                )
                st.caption(f"High: {quote['high']:.2f}  •  Low: {quote['low']:.2f}")
            else:
                st.write("_No data available_")

# ----------------------------------------------------
# MIDDLE SECTION – CHARTS
# ----------------------------------------------------
st.markdown("---")
st.subheader("📉 Index Charts")

if start_date < end_date and selected_indices:
    for name in selected_indices:
        ticker = INDICES[name]
        df = get_history(ticker, start_date, end_date)
        if df is None:
            st.warning(f"No data for {name} in the selected period.")
            continue
        fig = make_price_chart(df, f"{name} – Close Price")
        st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Adjust the date range or select indices to see charts.")

# ----------------------------------------------------
# NEWS SECTION
# ----------------------------------------------------
st.markdown("---")
st.subheader("📰 India Business & Market News")

if show_news:
    if NEWS_API_KEY is None:
        st.warning(
            "NEWS_API_KEY is not set in Streamlit secrets. "
            "Sign up at newsapi.org and add it to use the news feature."
        )
    else:
        articles = fetch_india_business_news(page_size=8)
        if not articles:
            st.info("No news available right now or API limit reached.")
        else:
            for art in articles:
                title = art.get("title")
                url = art.get("url")
                source = art.get("source", {}).get("name", "")
                desc = art.get("description", "")

                if title and url:
                    st.markdown(f"**[{title}]({url})**")
                if source:
                    st.caption(f"Source: {source}")
                if desc:
                    st.write(desc)
                st.markdown("---")
else:
    st.caption("Enable news in the sidebar to view latest headlines.")
