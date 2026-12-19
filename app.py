import pandas as pd
import streamlit as st
from datasentinel_core.tools import list_tables, profile_table, CHECKS, run_check
from datasentinel_core.fixes import FIXES, propose_fix
from datasentinel_core.agent import run_agent

st.set_page_config(page_title="DataSentinel", page_icon="🛡️", layout="wide")
st.title("🛡️ DataSentinel")
st.caption("AI data reliability agent: checks, explanations, human-approved fixes")

tab_checks, tab_agent, tab_tables = st.tabs(["Checks", "Ask the agent", "Tables"])

with tab_checks:
    if st.button("Run all checks", type="primary"):
        st.session_state.results = [run_check(n) for n in CHECKS]
    results = st.session_state.get("results")
    if results:
        failed = [r for r in results if not r["passed"]]
        c1, c2, c3 = st.columns(3)
        c1.metric("Checks run", len(results))
        c2.metric("Passed", len(results) - len(failed))
        c3.metric("Failed", len(failed))
        st.dataframe(pd.DataFrame([{
            "Status": "✅ Pass" if r["passed"] else "❌ Fail",
            "Check": r["check"],
            "Description": r["description"],
            "Failed rows": r["failed_rows"]} for r in results]),
            hide_index=True, use_container_width=True)
        for r in failed:
            with st.expander(f"❌ {r['check']}: {r['failed_rows']} rows"):
                st.markdown("**Sample row IDs**")
                st.code("\n".join(str(row[0]) for row in r["sample"]))
                if r["check"] in FIXES:
                    fix = propose_fix(r["check"])
                    st.markdown("**Proposed fix (not applied, needs human approval)**")
                    st.info(fix["explanation"])
                    st.code(fix["sql"], language="sql")
                    st.caption(f"Would affect {fix['affected_rows']} rows")

with tab_agent:
    q = st.text_input("Question", "Scan the database for data quality issues.")
    if st.button("Ask"):
        with st.spinner("Agent is investigating..."):
            st.session_state.answer = run_agent(q)
    if "answer" in st.session_state:
        st.markdown(st.session_state.answer)

with tab_tables:
    t = st.selectbox("Table", list_tables())
    if st.button("Profile"):
        p = profile_table(t)
        cols = p.get("columns") if isinstance(p, dict) else None
        if cols:
            if "rows" in p or "row_count" in p:
                st.metric("Rows", p.get("rows", p.get("row_count")))
            st.dataframe(pd.DataFrame.from_dict(cols, orient="index"),
                         use_container_width=True)
        else:
            st.write(p)