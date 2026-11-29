import streamlit as st, sqlite3, pandas as pd, agent
st.title("Ops Risk Agent"); st.caption("Decision support on replayed BPIC 2014 data, not live monitoring.")
as_of = st.date_input("Monitoring date", pd.Timestamp("2014-02-20"), min_value=pd.Timestamp("2013-11-01"), max_value=pd.Timestamp("2014-03-15"))
q = st.text_input("Ask the agent", "Give me today's operational risk briefing.")
if st.button("Run") and q:
    with st.spinner("Agent is working..."):
        rep, calls, mode = agent.run(q, str(as_of))
    st.caption(f"mode: {mode} | tools called: {[c['tool'] for c in calls]}"); st.text(rep)
with st.expander("Past runs (database)"):
    try: st.dataframe(pd.read_sql("SELECT ts, as_of, mode, question, tools FROM runs ORDER BY id DESC LIMIT 20", sqlite3.connect(agent.DB)))
    except Exception: st.write("No runs yet.")
