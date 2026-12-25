import urllib.request
import json
import re
import threading
from pathlib import Path

import duckdb
import streamlit as st

HERE = Path(__file__).parent
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
SETUP = (HERE / "setup.sql").read_text(encoding="utf-8")
def concept_of(sql):
    s = sql.upper()
    for name, mark in (("CTEs", "WITH RECURSIVE"), ("Window and partition", "OVER ("), ("Joins", "JOIN"),
                       ("Subqueries", "(SELECT"), ("Aggregate functions", "COUNT("), ("Aggregate functions", "AVG("),
                       ("Aggregate functions", "_AGG"), ("Aggregate functions", "PERCENTILE")):
        if mark in s:
            return name
    return "Selects"


CONCEPTS = [concept_of(q[2]) for q in QUESTIONS]
THEORY = set()
for line in (HERE / "concepts.txt").read_text(encoding="utf-8").splitlines():
    if line.startswith("# "):
        concept = line[2:].lstrip("*")
        if line[2] == "*":
            THEORY.add(concept)
    elif line:
        lvl, text, answer = line.split("|", 2)
        QUESTIONS.append([{"E": "Easy", "M": "Medium", "H": "Hard"}[lvl], text, answer])
        CONCEPTS.append(concept)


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
    order = re.search(r"ORDER BY ([^()]+?)(?: LIMIT \d+)?(?: OFFSET \d+)?;$", answer)
    return a == b if order else True


def numbers(text):
    return {int(n) for n in text.split(",") if n.isdigit() and int(n) < len(QUESTIONS)}


def go(i):
    st.session_state.cur = i


from urllib.parse import quote

# Original background: soft colour glows over a faint database-table grid.
BACKGROUND = quote("""<svg xmlns='http://www.w3.org/2000/svg' width='1600' height='1000' preserveAspectRatio='xMidYMid slice'>
<defs><radialGradient id='a'><stop stop-color='#6d4aff' stop-opacity='.55'/><stop offset='1' stop-color='#6d4aff' stop-opacity='0'/></radialGradient>
<radialGradient id='b'><stop stop-color='#12b5b0' stop-opacity='.4'/><stop offset='1' stop-color='#12b5b0' stop-opacity='0'/></radialGradient>
<pattern id='g' width='160' height='40' patternUnits='userSpaceOnUse'><path d='M160 0H0V40' fill='none' stroke='#fff' stroke-opacity='.05'/></pattern></defs>
<rect width='100%' height='100%' fill='#0d0b1f'/><rect width='100%' height='100%' fill='url(#g)'/>
<circle cx='1250' cy='150' r='620' fill='url(#a)'/><circle cx='250' cy='900' r='600' fill='url(#b)'/></svg>""")

CSS = f"""<style>
.stApp {{background: url("data:image/svg+xml,{BACKGROUND}") center/cover fixed;}}
[data-testid="stHeader"] {{background: transparent;}}
[data-testid="stSidebar"] {{background: rgba(20,17,45,.88);}}
.hero {{text-align:center; padding:3rem 0 1.5rem;}}
.hero h1 {{font-size:clamp(2.2rem,5vw,3.8rem); line-height:1.1;}}
.hero p {{font-size:1.15rem; opacity:.8;}}
[data-testid="stVerticalBlockBorderWrapper"] {{border-radius:14px;}}
</style>"""


def enter(i):
    st.session_state.cur = i
    st.session_state.view = "practice"


def home():
    st.session_state.view = "home"
    st.query_params.clear()


def landing():
    st.markdown("<div class='hero'><h1>Get ready for your SQL interview</h1>"
                "<p>Write a query, run it, and check your answer in the browser.</p></div>", unsafe_allow_html=True)
    solved = st.session_state.solved
    todo = next((n for n in range(len(QUESTIONS)) if n not in solved), 0)
    _, middle, _ = st.columns([2, 1, 2])
    middle.button("Continue practising" if solved else "Start practising", type="primary",
                  on_click=enter, args=(todo,), use_container_width=True)
    st.write("")
    about = {"Easy": "Select, filter, sort and count.", "Medium": "Joins, grouping and subqueries.",
             "Hard": "Window functions and recursion."}
    for col, (lvl, text) in zip(st.columns(3), about.items()):
        ids = [n for n, q in enumerate(QUESTIONS) if q[0] == lvl]
        with col.container(border=True):
            st.subheader(f"{ICONS[lvl]} {lvl}")
            st.write(text)
            st.caption(f"{len(solved & set(ids))} of {len(ids)} solved")
            st.button(f"Practise {lvl.lower()}", key=f"level{lvl}", on_click=enter, args=(ids[0],),
                      use_container_width=True)


def count_visit():
    """Adds 1 to the shared visit counter once per browser session and returns the total."""
    if "visits" not in st.session_state:
        try:
            url = "https://abacus.jasoncameron.dev/hit/praharsha05-sqlearn/visits"
            request = urllib.request.Request(url, headers={"User-Agent": "SQLearn"})
            with urllib.request.urlopen(request, timeout=3) as response:
                st.session_state.visits = json.load(response)["value"]
        except Exception as error:  # the app must still load if the counter is down
            print(f"Visit counter failed: {error}", flush=True)
            st.session_state.visits = None
    return st.session_state.visits


st.set_page_config(page_title="Query Desk: SQL interview practice", page_icon="🗃️", layout="wide")
visits = count_visit()
state = st.session_state
if "cur" not in state:
    start = st.query_params.get("q", "0")
    state.cur = min(numbers(start), default=0)
    state.solved = numbers(st.query_params.get("solved", ""))
    state.drafts = {}
    state.view = "practice" if "q" in st.query_params else "home"

st.markdown(CSS, unsafe_allow_html=True)
st.markdown(
    "<a href='https://www.instagram.com/analyst_shubhi/' target='_blank' rel='noopener noreferrer' "
    "style='position:fixed;top:1rem;left:3.5rem;z-index:1000000;font-weight:600;text-decoration:none'>"
    "📸 @analyst_shubhi</a>",
    unsafe_allow_html=True,
)
if state.view == "home":
    landing()
    if visits is not None:
        st.caption(f"👀 {visits:,} visits")
    st.stop()

with st.sidebar:
    st.title("Query Desk")
    st.button("Home", on_click=home)
    progress = st.empty()
    level = st.radio("Level", ["All", *ICONS], horizontal=True)
    topic = st.selectbox("Concept", ["All", *dict.fromkeys(CONCEPTS)])
    term = st.text_input("Search").lower()
    shown = [i for i, (lvl, text, _) in enumerate(QUESTIONS) if level in ("All", lvl) and topic in ("All", CONCEPTS[i]) and term in text.lower()]
    question_list = st.container(height=420)

if shown and state.cur not in shown:
    state.cur = shown[0]
i = state.cur
lvl, text, answer = QUESTIONS[i]

st.caption(f"{ICONS[lvl]} {lvl} · {CONCEPTS[i]} · Question {i + 1} of {len(QUESTIONS)}")
st.header(text)

if CONCEPTS[i] in THEORY:
    st.text_area("Say or write your answer first", key=f"sql{i}")
    if st.toggle("Show model answer", key=f"show{i}"):
        st.info(answer)
        if st.button("I got this right", type="primary"):
            state.solved.add(i)
else:
    left, right = st.columns([3, 2], gap="large")
    with right:
        schema, solution = st.tabs(["Tables", "Solution"])
        with schema:
            names = ("employees", "departments", "customers", "products", "orders", "order_items", "logins")
            used = [n for n in names if re.search(rf"\b{n}\b", answer, re.I)]
            for name in used or names:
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
