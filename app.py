import json
import re
import threading
from pathlib import Path

import duckdb
import streamlit as st

HERE = Path(__file__).parent
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
SETUP = (HERE / "setup.sql").read_text(encoding="utf-8")
ICONS = {"Easy": "🟢", "Medium": "🟠", "Hard": "🔴"}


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
        if sql.lstrip().upper().startswith("DELETE") or re.search(r"^\s*DELETE\b", sql, re.I | re.M):
            con.execute("SELECT * FROM employees ORDER BY id")
        names = [c[0] for c in con.description or []]
        return names, con.fetchmany(500) if names else []
    finally:
        timer.cancel()
        con.close()


def table(result):
    names, rows = result
    seen, unique = {}, []
    for n in names:  # keep both columns when two share a name
        seen[n] = seen.get(n, 0) + 1
        unique.append(n if seen[n] == 1 else f"{n} ({seen[n]})")
    if rows:
        st.dataframe([dict(zip(unique, r)) for r in rows], hide_index=True, use_container_width=True)
        st.caption(f"{len(rows)} row(s)")
    else:
        st.info("Done. No rows to show.")


def matches_answer(mine, theirs, answer):
    """Same values and column order. Row order counts only for sorting questions."""
    def clean(rows):
        return [repr(tuple(round(float(v), 6) if type(v).__name__ in ("float", "Decimal") else v for v in r)) for r in rows]
    a, b = clean(mine[1]), clean(theirs[1])
    if sorted(a) != sorted(b):
        return False
    order = re.search(r"ORDER BY (\w+)(?: DESC)?(?: LIMIT \d+)?;$", answer)
    if not order:
        return True
    col = order.group(1)
    if col in mine[0] and col in theirs[0]:
        x, y = mine[0].index(col), theirs[0].index(col)
        return [r[x] for r in mine[1]] == [r[y] for r in theirs[1]]
    return a == b


def numbers(text):
    return {int(n) for n in text.split(",") if n.isdigit() and int(n) < len(QUESTIONS)}


def go(i):
    st.session_state.cur = i


st.set_page_config(page_title="Query Desk: SQL interview practice", page_icon="🗃️", layout="wide")
state = st.session_state
if "cur" not in state:
    start = st.query_params.get("q", "0")
    state.cur = min(numbers(start), default=0)
    state.solved = numbers(st.query_params.get("solved", ""))
    state.drafts = {}

with st.sidebar:
    st.title("Query Desk")
    progress = st.empty()
    level = st.radio("Level", ["All", *ICONS], horizontal=True)
    term = st.text_input("Search").lower()
    shown = [i for i, (lvl, text, _) in enumerate(QUESTIONS) if level in ("All", lvl) and term in text.lower()]
    question_list = st.container(height=420)

if shown and state.cur not in shown:
    state.cur = shown[0]
i = state.cur
lvl, text, answer = QUESTIONS[i]

st.caption(f"{ICONS[lvl]} {lvl} · Question {i + 1} of {len(QUESTIONS)}")
st.header(text)

left, right = st.columns([3, 2], gap="large")
with right:
    schema, solution = st.tabs(["Tables", "Solution"])
    with schema:
        for name in ("employees", "departments"):
            st.markdown(f"**{name}**")
            table(run_sql(f"SELECT * FROM {name}"))
    with solution:
        if st.toggle("Show answer", key=f"show{i}"):
            st.code(answer, language="sql")

with left:
    key = f"sql{i}"
    if key not in state:
        state[key] = state.drafts.get(i, "")
    sql = st.text_area("Your query", key=key, height=220, max_chars=5000, placeholder="SELECT ...")
    state.drafts[i] = sql
    run_col, check_col = st.columns(2)
    run = run_col.button("Run query", use_container_width=True)
    check = check_col.button("Submit answer", type="primary", use_container_width=True)
    if run or check:
        if not sql.strip():
            st.warning("Type a query first.")
        else:
            try:
                result = run_sql(sql)
                if check:
                    if matches_answer(result, run_sql(answer), answer):
                        state.solved.add(i)
                        st.success("Correct. Marked as solved.")
                    else:
                        st.error("Not quite. Check the rows and the column order.")
                table(result)
            except Exception as e:
                st.error(str(e))
    before, after = st.columns(2)
    if shown:
        pos = shown.index(i)
        before.button("Previous", on_click=go, args=(shown[pos - 1],), disabled=pos == 0, use_container_width=True)
        after.button("Next", on_click=go, args=(shown[(pos + 1) % len(shown)],), use_container_width=True)

# Sidebar list and progress are drawn last so a new solve shows at once.
progress.progress(len(state.solved) / len(QUESTIONS), text=f"{len(state.solved)} of {len(QUESTIONS)} solved")
with question_list:
    if not shown:
        st.info("No matches. Try another level or search.")
    for n in shown:
        mark = "✅" if n in state.solved else ICONS[QUESTIONS[n][0]]
        st.button(f"{mark} {n + 1}. {QUESTIONS[n][1]}", key=f"nav{n}", on_click=go, args=(n,),
                  type="primary" if n == i else "secondary", use_container_width=True)

st.query_params.update(q=str(i), solved=",".join(map(str, sorted(state.solved))))
