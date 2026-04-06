import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from src.database import get_latest_buzz_scores, get_buzz_history, get_recent_mentions, get_alerts_today

# Page config
st.set_page_config(
    page_title="Buzz Scanner",
    page_icon="📡",
    layout="wide"
)


def get_sentiment_color(score):
    # Return color based on sentiment score
    if score > 0.2:
        return "green"
    elif score < -0.2:
        return "red"
    else:
        return "gray"


def get_sentiment_label(score):
    # Return label based on sentiment score
    if score > 0.2:
        return "🟢 Positive"
    elif score < -0.2:
        return "🔴 Negative"
    else:
        return "🟡 Neutral"


def run_dashboard():
    # Main dashboard function — renders entire Streamlit UI
    st.title("📡 Buzz Scanner")
    st.caption("Real-time stock sentiment tracker — powered by FinBERT")

    # Auto refresh every 5 minutes
    st.markdown(
        """
        <meta http-equiv="refresh" content="300">
        """,
        unsafe_allow_html=True
    )

    # Fetch data
    buzz_scores = get_latest_buzz_scores(limit=20)
    alerts_today = get_alerts_today()
    mentions = get_recent_mentions(limit=50)

    # ── TOP METRIC CARDS ──
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="Tickers Tracked",
            value=25
        )

    with col2:
        st.metric(
            label="Alerts Today",
            value=alerts_today
        )

    with col3:
        st.metric(
            label="Last Updated",
            value=datetime.now().strftime("%I:%M %p")
        )

    with col4:
        top_ticker = buzz_scores[0]["ticker"] if buzz_scores else "N/A"
        st.metric(
            label="Top Buzzing Stock",
            value=top_ticker
        )

    st.divider()

    # ── MAIN BUZZ CHART ──
    st.subheader("Top 10 Buzz Scores")

    if buzz_scores:
        df = pd.DataFrame(buzz_scores[:10])
        df["color"] = df["avg_sentiment"].apply(
            lambda x: "Positive" if x > 0.2 else ("Negative" if x < -0.2 else "Neutral")
        )

        color_map = {
            "Positive": "#22c55e",
            "Negative": "#ef4444",
            "Neutral":  "#94a3b8"
        }

        fig = px.bar(
            df,
            x="buzz_score",
            y="ticker",
            orientation="h",
            color="color",
            color_discrete_map=color_map,
            labels={"buzz_score": "Buzz Score", "ticker": "Ticker"},
            height=400
        )
        fig.update_layout(
            showlegend=True,
            legend_title="Sentiment",
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(autorange="reversed")
        )
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No buzz data yet — pipeline is running. Check back in a few minutes.")

    st.divider()

    # ── BUZZ HISTORY CHART ──
    st.subheader("Buzz Score Over Time")

    if buzz_scores:
        ticker_list = [r["ticker"] for r in buzz_scores]
        selected_ticker = st.selectbox("Select ticker", ticker_list)

        history = get_buzz_history(selected_ticker, hours=24)

        if history:
            df_history = pd.DataFrame(history)
            df_history["timestamp"] = pd.to_datetime(df_history["timestamp"])

            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(
                x=df_history["timestamp"],
                y=df_history["buzz_score"],
                mode="lines+markers",
                name=selected_ticker,
                line=dict(color="#6366f1", width=2),
                marker=dict(size=6)
            ))
            fig2.update_layout(
                xaxis_title="Time",
                yaxis_title="Buzz Score",
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                height=300
            )
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info(f"No history yet for {selected_ticker} — data builds up over time.")
    else:
        st.info("No tickers available yet.")

    st.divider()

    # ── RECENT MENTIONS FEED ──
    st.subheader("Recent Mentions Feed")

    if mentions:
        for mention in mentions[:20]:
            with st.container():
                col_a, col_b, col_c = st.columns([1, 2, 7])
                with col_a:
                    st.markdown(f"**{mention['ticker']}**")
                with col_b:
                    sentiment_score = mention.get("sentiment", 0)
                    st.markdown(get_sentiment_label(sentiment_score))
                with col_c:
                    snippet = mention.get("text_snippet", "")[:150]
                    source = mention.get("source", "")
                    st.caption(f"[{source}] {snippet}...")
            st.divider()
    else:
        st.info("No mentions yet — waiting for first pipeline run.")

    # ── SIDEBAR WATCHLIST ──
    with st.sidebar:
        st.header("📋 Watchlist")
        st.caption("Stocks being tracked")

        indian = ["RELIANCE","TCS","HDFCBANK","INFY","WIPRO",
                  "ICICIBANK","SBIN","BAJFINANCE","ADANIENT",
                  "HINDUNILVR","TATAMOTORS","MARUTI","ZOMATO","PAYTM","NYKAA"]

        us = ["AAPL","TSLA","GOOGL","MSFT","NVDA",
              "AMZN","META","AMD","PLTR","RIVN"]

        st.subheader("🇮🇳 Indian")
        for t in indian:
            st.markdown(f"• {t}")

        st.subheader("🇺🇸 US")
        for t in us:
            st.markdown(f"• {t}")


if __name__ == "__main__":
    run_dashboard()