"""Streamlit dashboard over the DuckDB model.  Run: python -m streamlit run dashboard/app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import plotly.express as px
import streamlit as st

from src import analysis
from src.access import ROLES
from src.loader import DB_PATH, connect
from src.pipeline import run

st.set_page_config(page_title="Travel search dashboard", layout="wide")

if not DB_PATH.exists():
    with st.spinner("Building synthetic data and the DuckDB model..."):
        run()

con = connect(read_only=True)

st.title("Travel search dashboard")
st.caption("All data is synthetic.")

role = st.sidebar.selectbox("Role (demo)", list(ROLES))
st.sidebar.warning(
    "Demo only: the role filter shows row-level scoping. It is not real security. "
    "There is no login and anyone can change the role."
)

h = analysis.headline(con, role)
c1, c2, c3 = st.columns(3)
c1.metric("Searches", f"{h['searches']:,}")
c2.metric("With a price", f"{h['priced']:,}")
c3.metric("Avg price per traveller", f"INR {h['avg_price_per_traveller']:,.0f}")

st.subheader("Searches per day")
fig = px.line(analysis.daily_searches(con, role), x="day", y="searches")
fig.update_xaxes(tickformat="%d %b", dtick=7 * 24 * 3600 * 1000, title="Search date")
fig.update_yaxes(rangemode="tozero")
st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Top destinations")
    top = analysis.top_destinations(con, role)
    fig = px.bar(top, x="destination", y="searches")
    fig.update_xaxes(categoryorder="array", categoryarray=list(top["destination"]))
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Average price per traveller")
    avg = analysis.avg_price_by_destination(con, role)
    fig = px.bar(avg, x="destination", y="avg_price_per_traveller")
    fig.update_xaxes(categoryorder="array", categoryarray=list(avg["destination"]))
    fig.update_yaxes(rangemode="tozero", title="INR per traveller")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Lead time")
st.dataframe(analysis.lead_time_buckets(con, role), use_container_width=True)

st.subheader("Source comparison")
st.dataframe(analysis.source_quality_dashboard(con, role), use_container_width=True)
