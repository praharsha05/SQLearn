```python
import json
import re
import threading
from pathlib import Path
from urllib.parse import quote

import duckdb
import streamlit as st

HERE = Path(__file__).parent
QUESTIONS = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
SETUP = (HERE / "setup.sql").read_text(encoding="utf-8")


def concept_of(sql):
    s = sql.upper()
    for name, mark in (
        ("CTEs", "WITH RECURSIVE"),
        ("Window and partition", "OVER ("),
        ("Joins", "JOIN"),
        ("Subqueries", "(SELECT"),
        ("Aggregate functions", "COUNT("),
        ("Aggregate functions", "AVG("),
        ("Aggregate functions", "_AGG"),
        ("Aggregate functions", "PERCENTILE")
    ):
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
        QUESTIONS.append([
            {"E": "Easy", "M": "Medium", "H": "Hard"}[lvl],
            text,
            answer
        ])
        CONCEPTS.append(concept)


ICONS = {
    "Easy": "🟢",
    "Medium": "🟠",
    "Hard": "🔴"
}


def run_sql(sql):
    """Run SQL on a fresh in-memory database. Visitors get no file or network access."""
    con = duckdb.connect(config={
        "memory_limit": "128MB",
        "threads": 1
    })

    timer = threading.Timer(5, con.interrupt)

    try:
        con.execute(SETUP)
        con.execute("SET enable_external_access=false")
        con.execute("SET lock_configuration=true")

        timer.start()
        con.execute(sql)

        if sql.lstrip().upper().startswith("DELETE") or re.search(
            r"^\s*DELETE\b", sql, re.I | re.M
        ):
            con.execute("SELECT * FROM employees ORDER BY id")

        names = [c[0] for c in con.description or []]

        return names, con.fetchmany(500) if names else []

    finally:
        timer.cancel()
        con.close()


def table(result):
    names, rows = result

    seen, unique = {}, []

    for n in names:
        seen[n] = seen.get(n, 0) + 1
        unique.append(
            n if seen[n] == 1 else f"{n} ({seen[n]})"
        )

    if rows:
        st.dataframe(
            [dict(zip(unique, r)) for r in rows],
            hide_index=True,
            use_container_width=True
        )
        st.caption(f"{len(rows)} row(s)")
    else:
        st.info("Done. No rows to show.")


def matches_answer(mine, theirs, answer):
    """Same values and column order. Row order counts only for sorting questions."""

    def clean(rows):
        return [
            repr(tuple(
                round(float(v), 6)
                if type(v).__name__ in ("float", "Decimal")
                else v
                for v in r
            ))
            for r in rows
        ]

    a, b = clean(mine[1]), clean(theirs[1])

    if sorted(a) != sorted(b):
        return False

    order = re.search(
        r"ORDER BY ([^()]+?)(?: LIMIT \d+)?(?: OFFSET \d+)?;$",
        answer
    )

    return a == b if order else True


def numbers(text):
    return {
        int(n)
        for n in text.split(",")
        if n.isdigit() and int(n) < len(QUESTIONS)
    }


def go(i):
    st.session_state.cur = i


BACKGROUND = quote("""<svg xmlns='http://www.w3.org/2000/svg'
width='1600' height='1000' preserveAspectRatio='xMidYMid slice'>
<defs>
<radialGradient id='a'>
<stop stop-color='#6d4aff' stop-opacity='.55'/>
<stop offset='1' stop-color='#6d4aff' stop-opacity='0'/>
</radialGradient>
<radialGradient id='b'>
<stop stop-color='#12b5b0' stop-opacity='.4'/>
<stop offset='1' stop-color='#12b5b0' stop-opacity='0'/>
</radialGradient>
<pattern id='g' width='160' height='40' patternUnits='userSpaceOnUse'>
<path d='M160 0H0V40' fill='none' stroke='#fff' stroke-opacity='.05'/>
</pattern>
</defs>
<rect width='100%' height='100%' fill='#0d0b1f'/>
<rect width='100%' height='100%' fill='url(#g)'/>
<circle cx='1250' cy='150' r='620' fill='url(#a)'/>
<circle cx='250' cy='900' r='600' fill='url(#b)'/>
</svg>""")

CSS = f"""
<style>

.stApp {{
    background: url("data:image/svg+xml,{BACKGROUND}") center/cover fixed;
}}

[data-testid="stHeader"] {{
    background: transparent;
}}

[data-testid="stSidebar"] {{
    background: rgba(20,17,45,.88);
}}

.hero {{
    text-align: center;
    padding: 3rem 0 1.5rem;
}}

.hero h1 {{
    font-size: clamp(2.2rem,5vw,3.8rem);
    line-height: 1.1;
}}

.hero p {{
    font-size: 1.15rem;
    opacity: .8;
}}

[data-testid="stVerticalBlockBorderWrapper"] {{
    border-radius: 14px;
}}

.instagram-link {{
    display: flex;
    justify-content: flex-end;
    padding: 8px 15px;
}}

.instagram-link a {{
    color: #E1306C !important;
    text-decoration: none !important;
    font-weight: 700;
    font-size: 15px;
    transition: opacity 0.2s ease;
}}

.instagram-link a:hover {{
    opacity: 0.75;
}}

</style>
"""


def enter(i):
    st.session_state.cur = i
    st.session_state.view = "practice"


def home():
    st.session_state.view = "home"
    st.query_params.clear()


def landing():

    st.markdown(
        """
        <div class='hero'>
            <h1>Get ready for your SQL interview</h1>
            <p>Write a query, run it, and check your answer in the browser.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    solved = st.session_state.solved

    todo = next(
        (n for n in range(len(QUESTIONS)) if n not in solved),
        0
    )

    _, middle, _ = st.columns([2, 1, 2])

    middle.button(
        "Continue practising" if solved else "Start practising",
        type="primary",
        on_click=enter,
        args=(todo,),
        use_container_width=True
    )

    st.write("")

    about = {
        "Easy": "Select, filter, sort and count.",
        "Medium": "Joins, grouping and subqueries.",
        "Hard": "Window functions and recursion."
    }

    for col, (lvl, text) in zip(st.columns(3), about.items()):

        ids = [
            n for n, q in enumerate(QUESTIONS)
            if q[0] == lvl
        ]

        with col.container(border=True):

            st.subheader(f"{ICONS[lvl]} {lvl}")
            st.write(text)

            st.caption(
                f"{len(solved & set(ids))} of {len(ids)} solved"
            )

            if ids:
                st.button(
                    f"Practise {lvl.lower()}",
                    key=f"level{lvl}",
                    on_click=enter,
                    args=(ids[0],),
                    use_container_width=True
                )


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Query Desk: SQL interview practice",
    page_icon="🗃️",
    layout="wide"
)

state = st.session_state

if "cur" not in state:

    start = st.query_params.get("q", "0")

    state.cur = min(numbers(start), default=0)
    state.solved = numbers(st.query_params.get("solved", ""))

    state.drafts = {}
    state.view = "practice" if "q" in st.query_params else "home"


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown(CSS, unsafe_allow_html=True)


# --------------------------------------------------
# INSTAGRAM HANDLE - TOP RIGHT
# --------------------------------------------------

st.markdown(
    """
    <div class="instagram-link">
        <a href="https://www.instagram.com/analyst_shubhi/"
           target="_blank"
           rel="noopener noreferrer">
            📸 @analyst_shubhi ↗
        </a>
    </div>
    """,
    unsafe_allow_html=True
)


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

if state.view == "home":

    landing()
    st.stop()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.title("Query Desk")

    st.button("Home", on_click=home)

    progress = st.empty()

    level = st.radio(
        "Level",
        ["All", *ICONS],
        horizontal=True
    )

    topic = st.selectbox(
        "Concept",
        ["All", *dict.fromkeys(CONCEPTS)]
    )

    term = st.text_input("Search").lower()

    shown = [
        i
        for i, (lvl, text, _) in enumerate(QUESTIONS)
        if level in ("All", lvl)
        and topic in ("All", CONCEPTS[i])
        and term in text.lower()
    ]

    question_list = st.container(height=420)


# --------------------------------------------------
# QUESTION DISPLAY
# --------------------------------------------------

if shown and state.cur not in shown:
    state.cur = shown[0]

i = state.cur

lvl, text, answer = QUESTIONS[i]

st.caption(
    f"{ICONS[lvl]} {lvl} · {CONCEPTS[i]} · "
    f"Question {i + 1} of {len(QUESTIONS)}"
)

st.header(text)


# --------------------------------------------------
# THEORY QUESTIONS
# --------------------------------------------------

if CONCEPTS[i] in THEORY:

    st.text_area(
        "Say or write your answer first",
        key=f"sql
