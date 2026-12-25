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
# Instagram badge. left offset leaves room for the sidebar's open button.
AVATAR = "data:image/jpeg;base64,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"
st.markdown(
    "<style>.ig{position:fixed;top:.55rem;left:3.5rem;z-index:1000000;display:flex;align-items:center;gap:.55rem;"
    "padding:.25rem .9rem .25rem .25rem;border-radius:999px;background:rgba(20,17,45,.92);"
    "border:1px solid #7c5cff;text-decoration:none!important;transition:transform .15s}"
    ".ig:hover{transform:scale(1.04)}"
    ".ig img{width:2.3rem;height:2.3rem;border-radius:50%;border:2px solid #e1306c}"
    ".ig span{color:#fff;font-weight:600;font-size:.9rem}</style>"
    f"<a class='ig' href='https://www.instagram.com/analyst_shubhi/' target='_blank' rel='noopener noreferrer'>"
    f"<img src='{AVATAR}' alt='Analyst Shubhi'><span>@analyst_shubhi</span></a>",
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
