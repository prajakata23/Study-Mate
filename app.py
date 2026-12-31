import streamlit as st

st.set_page_config(
    page_title="StudyMate",
    page_icon="studymate.png"
)
import streamlit as st
import sqlite3
import hashlib
from datetime import date, datetime

DB_NAME = "studymate.db"

st.set_page_config(page_title="StudyMate", page_icon="📚", layout="wide")

def connect():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    con = connect()
    cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        task TEXT NOT NULL,
        due_date TEXT,
        done INTEGER DEFAULT 0
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        day TEXT NOT NULL,
        subject TEXT NOT NULL,
        time TEXT NOT NULL
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        body TEXT NOT NULL
    )""")
    cur.execute("""CREATE TABLE IF NOT EXISTS exams (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        exam_date TEXT NOT NULL
    )""")
    con.commit()
    con.close()

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def run_query(query, params=(), fetch=False):
    con = connect()
    cur = con.cursor()
    cur.execute(query, params)
    result = cur.fetchall() if fetch else cur.lastrowid
    con.commit()
    con.close()
    return result

init_db()

if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "username" not in st.session_state:
    st.session_state.username = ""

st.title("📚 StudyMate")
st.caption("Your simple student planner — organize your day, assignments, notes and exams.")

if st.session_state.user_id is None:
    st.subheader("Welcome to StudyMate")
    login_tab, signup_tab = st.tabs(["Login", "Create account"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)
        if submitted:
            rows = run_query(
                "SELECT id, username FROM users WHERE username=? AND password_hash=?",
                (username.strip(), hash_password(password)), True
            )
            if rows:
                st.session_state.user_id = rows[0][0]
                st.session_state.username = rows[0][1]
                st.rerun()
            else:
                st.error("Username or password is incorrect.")

    with signup_tab:
        with st.form("signup_form"):
            new_username = st.text_input("Choose a username")
            new_password = st.text_input("Create a password", type="password")
            confirm_password = st.text_input("Confirm password", type="password")
            create = st.form_submit_button("Create account", use_container_width=True)
        if create:
            if not new_username.strip() or not new_password:
                st.warning("Please enter both username and password.")
            elif len(new_password) < 6:
                st.warning("Password must be at least 6 characters.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    run_query(
                        "INSERT INTO users(username, password_hash) VALUES (?, ?)",
                        (new_username.strip(), hash_password(new_password))
                    )
                    st.success("Account created! Please open the Login tab.")
                except sqlite3.IntegrityError:
                    st.error("That username is already taken.")
    st.info("Tip: This demo stores data in a local SQLite database on the computer/server running the app.")
    st.stop()

uid = st.session_state.user_id
with st.sidebar:
    st.success(f"Logged in as {st.session_state.username}")
    page = st.radio("Menu", ["Dashboard", "Assignments & To-Do", "Timetable", "Study Notes", "Exam Countdown"])
    if st.button("Logout", use_container_width=True):
        st.session_state.user_id = None
        st.session_state.username = ""
        st.rerun()

if page == "Dashboard":
    st.header("Your Dashboard 🏡")
    tasks = run_query("SELECT task, due_date, done FROM tasks WHERE user_id=? ORDER BY done, due_date", (uid,), True)
    total = len(tasks)
    completed = sum(1 for t in tasks if t[2] == 1)
    pending = total - completed
    c1, c2, c3 = st.columns(3)
    c1.metric("Total tasks", total)
    c2.metric("Completed", completed)
    c3.metric("Pending", pending)

    st.subheader("Upcoming assignments")
    upcoming = [t for t in tasks if t[2] == 0]
    if upcoming:
        for task, due, done in upcoming[:5]:
            st.write(f"📝 **{task}**" + (f" — Due: {due}" if due else ""))
    else:
        st.success("No pending tasks. Great work!")

    st.subheader("Your study tip")
    st.info("Study in small focused sessions and take short breaks. Keep your tasks updated!")

elif page == "Assignments & To-Do":
    st.header("Assignments & To-Do ✅")
    with st.form("add_task", clear_on_submit=True):
        task_name = st.text_input("Task or assignment name")
        due = st.date_input("Due date", value=date.today())
        add = st.form_submit_button("Add task")
    if add:
        if task_name.strip():
            run_query("INSERT INTO tasks(user_id, task, due_date) VALUES (?, ?, ?)",
                      (uid, task_name.strip(), due.isoformat()))
            st.success("Task added.")
            st.rerun()
        else:
            st.warning("Please enter a task name.")

    rows = run_query("SELECT id, task, due_date, done FROM tasks WHERE user_id=? ORDER BY done, due_date", (uid,), True)
    if not rows:
        st.info("Your task list is empty. Add your first task above.")
    for task_id, task, due, done in rows:
        col1, col2, col3 = st.columns([5, 2, 1])
        label = f"~~{task}~~" if done else task
        col1.write(label)
        col2.write(due or "No due date")
        if col3.button("Undo" if done else "Done", key=f"done_{task_id}"):
            run_query("UPDATE tasks SET done=? WHERE id=? AND user_id=?", (0 if done else 1, task_id, uid))
            st.rerun()
        if st.button("Delete", key=f"delete_task_{task_id}"):
            run_query("DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, uid))
            st.rerun()

elif page == "Timetable":
    st.header("Weekly Timetable 🗓️")
    with st.form("add_period", clear_on_submit=True):
        day = st.selectbox("Day", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"])
        subject = st.text_input("Subject")
        time = st.text_input("Time (example: 10:00 AM - 11:00 AM)")
        add_period = st.form_submit_button("Add to timetable")
    if add_period:
        if subject.strip() and time.strip():
            run_query("INSERT INTO timetable(user_id, day, subject, time) VALUES (?, ?, ?, ?)",
                      (uid, day, subject.strip(), time.strip()))
            st.success("Timetable entry added.")
            st.rerun()
        else:
            st.warning("Please enter subject and time.")
    entries = run_query("SELECT id, day, subject, time FROM timetable WHERE user_id=? ORDER BY CASE day WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3 WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 ELSE 7 END, time", (uid,), True)
    if entries:
        for entry_id, day, subject, time in entries:
            a, b, c = st.columns([2, 3, 3])
            a.write(f"**{day}**")
            b.write(subject)
            c.write(time)
            if st.button("Delete", key=f"del_period_{entry_id}"):
                run_query("DELETE FROM timetable WHERE id=? AND user_id=?", (entry_id, uid))
                st.rerun()
    else:
        st.info("No timetable entries yet.")

elif page == "Study Notes":
    st.header("Study Notes 🗒️")
    with st.form("add_note", clear_on_submit=True):
        title = st.text_input("Note title")
        body = st.text_area("Write your note here", height=140)
        save = st.form_submit_button("Save note")
    if save:
        if title.strip() and body.strip():
            run_query("INSERT INTO notes(user_id, title, body) VALUES (?, ?, ?)", (uid, title.strip(), body.strip()))
            st.success("Note saved.")
            st.rerun()
        else:
            st.warning("Please enter a title and note.")
    notes = run_query("SELECT id, title, body FROM notes WHERE user_id=? ORDER BY id DESC", (uid,), True)
    for note_id, title, body in notes:
        with st.expander(title):
            st.write(body)
            if st.button("Delete note", key=f"delete_note_{note_id}"):
                run_query("DELETE FROM notes WHERE id=? AND user_id=?", (note_id, uid))
                st.rerun()
    if not notes:
        st.info("No notes saved yet.")

elif page == "Exam Countdown":
    st.header("Exam Countdown ⏳")
    with st.form("add_exam", clear_on_submit=True):
        subject = st.text_input("Exam / subject name")
        exam_day = st.date_input("Exam date", min_value=date.today())
        add_exam = st.form_submit_button("Add exam")
    if add_exam:
        if subject.strip():
            run_query("INSERT INTO exams(user_id, subject, exam_date) VALUES (?, ?, ?)",
                      (uid, subject.strip(), exam_day.isoformat()))
            st.success("Exam added.")
            st.rerun()
        else:
            st.warning("Please enter the subject name.")
    exams = run_query("SELECT id, subject, exam_date FROM exams WHERE user_id=? ORDER BY exam_date", (uid,), True)
    if exams:
        for exam_id, subject, exam_day in exams:
            days_left = (date.fromisoformat(exam_day) - date.today()).days
            a, b, c = st.columns([3, 2, 1])
            a.write(f"**{subject}**")
            b.metric("Days left", max(days_left, 0), delta="Today!" if days_left == 0 else None)
            if c.button("Delete", key=f"delete_exam_{exam_id}"):
                run_query("DELETE FROM exams WHERE id=? AND user_id=?", (exam_id, uid))
                st.rerun()
    else:
        st.info("No exams added yet.")

st.divider()
st.caption("StudyMate • Made with Python and Streamlit")
