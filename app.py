import json
import threading
from pathlib import Path

import duckdb
import streamlit as st

HERE = Path(__file__).parent
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
SETUP = (HERE / "setup.sql").read_text(encoding="utf-8")


def run_sql(sql):
    """Run SQL on a fresh in-memory database. Visitors get no file or network access."""
    con = duckdb.connect(config={"memory_limit": "128MB", "threads": 1})
    timer = threading.Timer(5, con.interrupt)
    try:
        con.execute(SETUP)
        con.execute("SET enable_external_access=false")
        con.execute("SET lock_configuration=true")
        timer.start()
        con.execute(sql)
        if not con.description:
            return None
        names = [c[0] for c in con.description]
        rows = con.fetchmany(500)
        return [dict(zip(names, row)) for row in rows]
    finally:
        timer.cancel()
        con.close()


st.set_page_config(page_title="Query Desk: SQL interview practice")
st.title("SQL interview practice")

solved = st.session_state.setdefault("solved", set())
st.progress(len(solved) / len(QUESTIONS), text=f"{len(solved)} of {len(QUESTIONS)} solved")

level = st.radio("Level", ["All", "Easy", "Medium", "Hard"], horizontal=True)
term = st.text_input("Search questions and answers").lower()
matches = [
    i for i, (lvl, text, answer) in enumerate(QUESTIONS)
    if level in ("All", lvl) and term in f"{text} {answer}".lower()
]
if not matches:
    st.info("Nothing here yet. Try another level or search.")
    st.stop()

i = st.selectbox("Question", matches, format_func=lambda n: f"{n + 1}. {QUESTIONS[n][1]}")
lvl, text, answer = QUESTIONS[i]
st.subheader(text)
st.caption(lvl)

if st.checkbox("Solved", value=i in solved, key=f"done{i}") != (i in solved):
    solved.symmetric_difference_update({i})
    st.rerun()

with st.expander("Tables and sample data"):
    st.code(SETUP, language="sql")
with st.expander("Show answer"):
    st.code(answer, language="sql")

sql = st.text_area("Your query", key=f"sql{i}", height=180, max_chars=5000)
mine, theirs = st.columns(2)
run_mine = mine.button("Run my query", type="primary")
run_answer = theirs.button("Run the answer")

if run_mine or run_answer:
    query = answer if run_answer else sql
    if not query.strip():
        st.warning("Type a query first.")
    else:
        if query.lstrip().upper().startswith("DELETE"):
            query = query.rstrip().rstrip(";") + ";\nSELECT * FROM employees ORDER BY id;"
        try:
            rows = run_sql(query)
            if rows:
                st.dataframe(rows)
            else:
                st.info("Done. No rows to show.")
        except Exception as e:
            st.error(str(e))
