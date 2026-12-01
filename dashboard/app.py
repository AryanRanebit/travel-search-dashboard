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

role = st.sidebar.selectbox("Role", list(ROLES))

h = analysis.headline(con, role)
c1, c2, c3 = st.columns(3)
c1.metric("Searches", f"{h['searches']:,}")
c2.metric("With a price", f"{h['priced']:,}")
c3.metric("Avg price per traveller", f"INR {h['avg_price_per_traveller']:,.0f}")

st.subheader("Searches per day")
st.plotly_chart(px.line(analysis.daily_searches(con, role), x="day", y="searches"),
                use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Top destinations")
    st.plotly_chart(px.bar(analysis.top_destinations(con, role), x="destination", y="searches"),
                    use_container_width=True)
with right:
    st.subheader("Average price per traveller")
    st.plotly_chart(px.bar(analysis.avg_price_by_destination(con, role),
                           x="destination", y="avg_price_per_traveller"),
                    use_container_width=True)

st.subheader("Lead time")
st.dataframe(analysis.lead_time_buckets(con, role), use_container_width=True)

st.subheader("Source comparison")
st.dataframe(analysis.source_quality_dashboard(con, role), use_container_width=True)
