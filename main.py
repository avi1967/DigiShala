from fastapi import FastAPI, Request, Form, UploadFile, File
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from database import get_connection
from datetime import date, datetime
import calendar
from utils.pdf_generator import generate_study_plan_pdf
from ai_logic import generate_study_plan
from fastapi.responses import FileResponse
import os
from dotenv import load_dotenv
import os

load_dotenv()

from ai_logic import (
    analyze_student_performance,
    get_avg_and_percentile,
    analyze_subjects,
    get_monthly_attendance,
    get_exam_wise_marks
)

from fastapi.staticfiles import StaticFiles
from decimal import Decimal
from fastapi.responses import FileResponse
from ai_logic import generate_study_plan
from utils.pdf_generator import generate_study_plan_pdf


app = FastAPI()
app.add_middleware(SessionMiddleware, secret_key="digishala-secret")
app.mount("/certificates", StaticFiles(directory="certificates"), name="certificates")

templates = Jinja2Templates(directory="templates")

# -------------------------------------------------
# HELPERS
# -------------------------------------------------


def safe_float(x):
    return float(x) if isinstance(x, Decimal) else x
def require_login(request: Request):
    if "user" not in request.session:
        return RedirectResponse("/", 302)
    return None



def sidebar_context(request: Request, active_page: str):
    user = request.session["user"]

    unread_alerts = 0
    if user["role"] == "PARENT":
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT COUNT(*) AS count
            FROM alerts
            WHERE student_id=%s AND parent_response IS NULL
        """, (user["student_id"],))
        unread_alerts = cur.fetchone()["count"]
        conn.close()

    return {
        "session": request.session,
        "role": user["role"].lower(),
        "active_page": active_page,
        "unread_alerts": unread_alerts
    }

# -------------------------------------------------
# AUTH
# -------------------------------------------------

@app.get("/")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT u.id, u.username, u.role,
               s.id AS student_id, s.full_name AS student_name
        FROM users u
        LEFT JOIN students s ON u.student_id = s.id
        WHERE u.username=%s AND u.password=%s
    """, (username, password))

    user = cur.fetchone()
    conn.close()

    if not user:
        return RedirectResponse("/", 302)

    request.session["user"] = user

    return RedirectResponse(
        "/teacher/dashboard" if user["role"] == "TEACHER" else "/parent/dashboard",
        302
    )


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", 302)

# -------------------------------------------------
# TEACHER ROUTES
# -------------------------------------------------


@app.get("/teacher/dashboard")
def teacher_dashboard(request: Request):
    if "user" not in request.session:
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    today = date.today()

    # Total students
    cur.execute("SELECT COUNT(*) AS total FROM students WHERE status='ACTIVE'")
    total_students = cur.fetchone()["total"]

    # Absentees today
    cur.execute("""
        SELECT COUNT(*) AS absent
        FROM attendance
        WHERE attendance_date=%s AND status='ABSENT'
    """, (today,))
    absentees_today = cur.fetchone()["absent"]

    # Average class marks
    cur.execute("""
        SELECT ROUND(AVG((marks_obtained/max_marks)*100),1) AS avg_marks
        FROM marks
    """)
    avg_class_marks = cur.fetchone()["avg_marks"] or 0

    # Pending appointment requests
    cur.execute("""
        SELECT COUNT(*) AS pending
        FROM appointments
        WHERE status='PENDING'
    """)
    pending_tasks = cur.fetchone()["pending"]

    # Upcoming assessments (next 7 days)
    cur.execute("""
        SELECT DISTINCT subject, assessment_date
        FROM marks
        WHERE assessment_date >= %s
        ORDER BY assessment_date
        LIMIT 5
    """, (today,))
    upcoming_exams = cur.fetchall()

    conn.close()

    return templates.TemplateResponse(
        "teacher/dashboard.html",
        {
            "request": request,
            "total_students": total_students,
            "absentees_today": absentees_today,
            "avg_class_marks": avg_class_marks,
            "pending_tasks": pending_tasks,
            "upcoming_exams": upcoming_exams,
            **sidebar_context(request, "dashboard")
        }
    )

@app.get("/teacher/attendance")
def teacher_attendance(
    request: Request,
    student_id: int | None = None,
    month: int | None = None,
    year: int | None = None
):
    # ---------- AUTH ----------
    if "user" not in request.session or request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    # ---------- STUDENTS ----------
    cur.execute("""
        SELECT id, full_name
        FROM students
        WHERE status='ACTIVE'
        ORDER BY full_name
    """)
    students = cur.fetchall()

    if not students:
        cur.close()
        conn.close()
        return templates.TemplateResponse(
            "teacher/attendance.html",
            {"request": request, "students": []}
        )

    # Default student
    if not student_id:
        student_id = students[0]["id"]

    cur.execute("""
        SELECT id, full_name
        FROM students
        WHERE id=%s
    """, (student_id,))
    student = cur.fetchone()

    # ---------- MONTH / YEAR ----------
    today = date.today()
    year = year or today.year
    month = month or today.month

    # Handle overflow (Prev / Next)
    if month < 1:
        month = 12
        year -= 1
    elif month > 12:
        month = 1
        year += 1

    days_in_month = calendar.monthrange(year, month)[1]
    month_name = calendar.month_name[month]

    # ---------- ATTENDANCE ----------
    cur.execute("""
        SELECT attendance_date, status, reason
        FROM attendance
        WHERE student_id=%s
          AND YEAR(attendance_date)=%s
          AND MONTH(attendance_date)=%s
    """, (student_id, year, month))

    attendance = {}
    for row in cur.fetchall():
        day = row["attendance_date"].day
        attendance[day] = {
            "status": row["status"],
            "reason": row["reason"]
        }

    cur.close()
    conn.close()

    return templates.TemplateResponse(
        "teacher/attendance.html",
        {
            "request": request,
            "students": students,
            "student": student,
            "attendance": attendance,
            "year": year,
            "month": month,
            "month_name": month_name,
            "days_in_month": days_in_month,
            **sidebar_context(request, "attendance")
        }
    )

@app.post("/teacher/attendance/mark")
def mark_attendance(
    request: Request,
    student_id: int = Form(...),
    date_str: str = Form(...),
    status: str = Form(...)
):
    if request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    attendance_date = datetime.strptime(date_str, "%Y-%m-%d").date()

    conn = get_connection()
    cur = conn.cursor()

    # Save attendance WITHOUT reason
    cur.execute("""
        INSERT INTO attendance (student_id, attendance_date, status)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE status=%s
    """, (student_id, attendance_date, status, status))

    # Auto alert parent if ABSENT
    if status == "ABSENT":
        cur.execute("""
            INSERT INTO alerts (student_id, message, date)
            VALUES (%s, %s, CURDATE())
        """, (
            student_id,
            f"Student marked absent on {attendance_date}. Please provide a reason."
        ))

    conn.commit()
    cur.close()
    conn.close()

    return RedirectResponse(
        f"/teacher/attendance?student_id={student_id}"
        f"&month={attendance_date.month}"
        f"&year={attendance_date.year}",
        302
    )



@app.get("/teacher/performance")
def teacher_performance(
    request: Request,
    student_id: int | None = None
):
    # ---------- AUTH ----------
    if "user" not in request.session or request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    # ---------- STUDENT LIST ----------
    cur.execute("""
        SELECT s.id,
               s.full_name,
               s.admission_number,
               ROUND(AVG(m.marks_obtained / m.max_marks * 100), 1) AS avg_marks
        FROM students s
        LEFT JOIN marks m ON s.id = m.student_id
        WHERE s.status='ACTIVE'
        GROUP BY s.id
        ORDER BY s.full_name
    """)
    students = cur.fetchall()

    for s in students:
        s["avg_marks"] = safe_float(s["avg_marks"]) if s["avg_marks"] else 0

    if not students:
        cur.close()
        conn.close()
        return templates.TemplateResponse(
            "teacher/performance.html",
            {"request": request, **sidebar_context(request, "performance")}
        )

    if not student_id:
        student_id = students[0]["id"]

    # ---------- SELECTED STUDENT ----------
    cur.execute("SELECT * FROM students WHERE id=%s", (student_id,))
    selected_student = cur.fetchone()

    # ---------- SUBJECT AVERAGES ----------
    cur.execute("""
        SELECT subject,
               ROUND(AVG(marks_obtained / max_marks * 100), 1) AS avg
        FROM marks
        WHERE student_id=%s
        GROUP BY subject
    """, (student_id,))
    subjects = cur.fetchall()

    for s in subjects:
        s["avg"] = safe_float(s["avg"])

    chart_labels = [s["subject"] for s in subjects]
    chart_values = [s["avg"] for s in subjects]

    strong_subjects = [s for s in subjects if s["avg"] >= 75]
    weak_subjects = [s for s in subjects if s["avg"] < 60]

    avg_marks = round(sum(chart_values) / len(chart_values), 1) if chart_values else 0
    subjects_count = len(subjects)

    # ---------- EXAM-WISE BREAKDOWN ----------
    cur.execute("""
        SELECT exam_name,
               subject,
               ROUND(marks_obtained / max_marks * 100, 1) AS percent
        FROM marks
        WHERE student_id=%s
        ORDER BY exam_name
    """, (student_id,))
    rows = cur.fetchall()

    exam_breakdown = {}
    for r in rows:
        r["percent"] = safe_float(r["percent"])
        exam_breakdown.setdefault(r["exam_name"], []).append(r)

    # ---------- PERFORMANCE TREND ----------
    cur.execute("""
        SELECT exam_name,
               ROUND(AVG(marks_obtained / max_marks * 100), 1) AS avg
        FROM marks
        WHERE student_id=%s
        GROUP BY exam_name
        ORDER BY FIELD(exam_name,'UT1','Mid Term','UT2','Final')
    """, (student_id,))
    trend = cur.fetchall()

    trend_labels = [t["exam_name"] for t in trend]
    trend_values = [safe_float(t["avg"]) for t in trend]

    cur.close()
    conn.close()

    # =====================================================
    # 🤖 AI ANALYSIS (NOT HARDCODED)
    # =====================================================
    ai_result = analyze_student_performance(student_id)

    """
    ai_result MUST return:
    {
        "learning_type": "Visual / Analytical / Practice-Oriented",
        "study_plan": [ "string", "string", ... ],
        "predicted_final": float
    }
    """

    # ---------- RENDER ----------
    return templates.TemplateResponse(
        "teacher/performance.html",
        {
            "request": request,
            "students": students,
            "selected_student": selected_student,

            # normal analytics
            "avg_marks": avg_marks,
            "subjects_count": subjects_count,
            "chart_labels": chart_labels,
            "chart_values": chart_values,
            "strong_subjects": strong_subjects,
            "weak_subjects": weak_subjects,
            "exam_breakdown": exam_breakdown,
            "trend_labels": trend_labels,
            "trend_values": trend_values,

            # 🤖 AI OUTPUTS
            "learning_type": ai_result["learning_type"],
            "study_plan": ai_result["study_plan"],
            "predicted_final": ai_result["predicted_final"],

            **sidebar_context(request, "performance")
        }
    )


@app.get("/teacher/study-plan/{student_id}")
def teacher_download_study_plan(
    request: Request,
    student_id: int
):
    if "user" not in request.session or request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT full_name FROM students WHERE id=%s", (student_id,))
    student = cur.fetchone()
    conn.close()

    if not student:
        return RedirectResponse("/teacher/performance", 302)

    study_plan = generate_study_plan(student_id)

    pdf_path = generate_study_plan_pdf(
        student_name=student["full_name"],
        study_plan=study_plan
    )

    return FileResponse(
        pdf_path,
        filename=f"{student['full_name']}_Study_Plan.pdf",
        media_type="application/pdf"
    )






@app.get("/teacher/certificates")
def teacher_certificates(request: Request, student_id: int | None = None):
    if "user" not in request.session or request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    # students + certificate count
    cur.execute("""
        SELECT s.id, s.full_name, s.admission_number,
               COUNT(c.id) AS cert_count
        FROM students s
        LEFT JOIN certificates c ON s.id = c.student_id
        WHERE s.status='ACTIVE'
        GROUP BY s.id
        ORDER BY s.full_name
    """)
    students = cur.fetchall()

    if not student_id and students:
        student_id = students[0]["id"]

    cur.execute("SELECT * FROM students WHERE id=%s", (student_id,))
    student = cur.fetchone()

    cur.execute("""
        SELECT * FROM certificates
        WHERE student_id=%s
        ORDER BY issued_date DESC
    """, (student_id,))
    certificates = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse(
        "teacher/certificates.html",
        {
            "request": request,
            "students": students,
            "student": student,
            "certificates": certificates,
            **sidebar_context(request, "certificates")
        }
    )

@app.post("/teacher/certificates/upload")
def upload_certificate(
    request: Request,
    student_id: int = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    issued_date: date = Form(...),
    file: UploadFile = File(...)
):
    if request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    os.makedirs("uploads/certificates", exist_ok=True)

    filename = f"{student_id}_{int(datetime.now().timestamp())}_{file.filename}"
    file_path = f"uploads/certificates/{filename}"

    with open(file_path, "wb") as f:
        f.write(file.file.read())

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO certificates
        (student_id, title, description, file_name, issued_date)
        VALUES (%s, %s, %s, %s, %s)
    """, (student_id, title, description, filename, issued_date))

    conn.commit()
    cur.close()
    conn.close()

    return RedirectResponse(f"/teacher/certificates?student_id={student_id}", 302)


@app.get("/teacher/appointment")
def teacher_appointment(request: Request):
    if "user" not in request.session or request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT a.*, s.full_name
        FROM appointments a
        JOIN students s ON a.student_id = s.id
        ORDER BY a.datetime DESC
    """)
    appointments = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse(
        "teacher/appointment.html",
        {
            "request": request,
            "appointments": appointments,
            **sidebar_context(request, "appointment")
        }
    )

@app.post("/teacher/appointment/update")
def update_appointment(
    request: Request,
    appointment_id: int = Form(...),
    status: str = Form(...)
):
    if request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE appointments SET status=%s WHERE id=%s
    """, (status, appointment_id))
    conn.commit()
    cur.close()
    conn.close()

    return RedirectResponse("/teacher/appointment", 302)


# -------------------------------------------------
# PARENT DASHBOARD
# -------------------------------------------------

@app.get("/parent/dashboard")
def parent_dashboard(request: Request):
    if require_login(request):
        return require_login(request)

    student_id = request.session["user"]["student_id"]

    today = date.today()
    year = int(request.query_params.get("year", today.year))
    month = int(request.query_params.get("month", today.month))

    attendance = get_monthly_attendance(student_id, year, month)
    avg_marks, percentile = get_avg_and_percentile(student_id)
    strong_subjects, weak_subjects = analyze_subjects(student_id)
    exam_marks = get_exam_wise_marks(student_id)

    chart_labels = [s["subject"] for s in strong_subjects + weak_subjects]
    chart_values = [s["avg"] for s in strong_subjects + weak_subjects]

    return templates.TemplateResponse(
        "parent/dashboard.html",
        {
            "request": request,
            **sidebar_context(request, "dashboard"),
            "attendance": attendance,
            "year": year,
            "month": today.strftime("%B"),
            "month_num": month,
            "avg_marks": avg_marks,
            "percentile": percentile,
            "strong_subjects": strong_subjects,
            "weak_subjects": weak_subjects,
            "exam_marks": exam_marks,
            "chart_labels": chart_labels,
            "chart_values": chart_values,
        }
    )

# -------------------------------------------------
# PARENT PAGES
# -------------------------------------------------
@app.get("/parent/alerts")
def parent_alerts(request: Request):
    if "user" not in request.session or request.session["user"]["role"] != "PARENT":
        return RedirectResponse("/", 302)

    student_id = request.session["user"]["student_id"]

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT id, date, message, parent_response
        FROM alerts
        WHERE student_id=%s
        ORDER BY date DESC
    """, (student_id,))

    alerts = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse(
        "parent/alerts.html",
        {
            "request": request,
            "alerts": alerts,
            **sidebar_context(request, "alerts")
        }
    )


@app.post("/parent/alerts/respond")
def parent_alert_response(
    request: Request,
    alert_id: int = Form(...),
    response: str = Form(...)
):
    if request.session["user"]["role"] != "PARENT":
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    # Save parent response
    cur.execute("""
        UPDATE alerts
        SET parent_response=%s
        WHERE id=%s
    """, (response, alert_id))

    # Fetch alert info
    cur.execute("""
        SELECT student_id, date
        FROM alerts
        WHERE id=%s
    """, (alert_id,))
    alert = cur.fetchone()

    # Update attendance reason
    cur.execute("""
        UPDATE attendance
        SET reason=%s
        WHERE student_id=%s
          AND attendance_date=%s
    """, (
        response,
        alert["student_id"],
        alert["date"]
    ))

    conn.commit()
    cur.close()
    conn.close()

    return RedirectResponse("/parent/alerts", 302)


@app.get("/parent/appointment")
def parent_appointment(request: Request):
    if "user" not in request.session or request.session["user"]["role"] != "PARENT":
        return RedirectResponse("/", 302)

    student_id = request.session["user"]["student_id"]

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT *
        FROM appointments
        WHERE student_id = %s
        ORDER BY datetime DESC
    """, (student_id,))
    appointments = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse(
        "parent/appointment.html",
        {
            "request": request,
            "appointments": appointments,
            **sidebar_context(request, "appointment")
        }
    )

@app.post("/parent/appointment")
def create_appointment(
    request: Request,
    datetime: str = Form(...),
    purpose: str = Form(...)
):
    if request.session["user"]["role"] != "PARENT":
        return RedirectResponse("/", 302)

    student_id = request.session["user"]["student_id"]

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO appointments (student_id, teacher, datetime, purpose, status)
        VALUES (%s, %s, %s, %s, 'PENDING')
    """, (
        student_id,
        "Class Teacher",
        datetime,
        purpose
    ))

    conn.commit()
    cur.close()
    conn.close()

    return RedirectResponse("/parent/appointment", 302)


@app.get("/parent/appointment/sent")
def appointment_sent(request: Request):
    return templates.TemplateResponse(
        "parent/appointment_sent.html",
        {"request": request, **sidebar_context(request, "appointment")}
    )

@app.get("/parent/performance")
def parent_performance(request: Request):
    # ---------- AUTH ----------
    if "user" not in request.session or request.session["user"]["role"] != "PARENT":
        return RedirectResponse("/", 302)

    student_id = request.session["user"]["student_id"]

    # ---------- AI ANALYSIS ----------
    """
    analyze_student_performance(student_id) should return:
    {
        avg_marks,
        percentile,
        strong_subjects,
        weak_subjects,
        chart_labels,
        chart_values,
        predicted_final,
        learning_type,
        study_plan
    }
    """
    analysis = analyze_student_performance(student_id)

    # ---------- SAFETY NORMALIZATION ----------
    # (prevents Decimal / None issues in templates & charts)

    analysis["avg_marks"] = float(analysis.get("avg_marks", 0))
    predicted = analysis.get("predicted_final")

    analysis["predicted_final"] = (
        round(float(predicted), 1)
        if predicted is not None
        else None
    )
    analysis["percentile"] = analysis.get("percentile", "—")

    analysis["chart_labels"] = analysis.get("chart_labels", [])
    analysis["chart_values"] = [
        float(v) for v in analysis.get("chart_values", [])
    ]

    analysis["strong_subjects"] = analysis.get("strong_subjects", [])
    analysis["weak_subjects"] = analysis.get("weak_subjects", [])

    analysis["study_plan"] = analysis.get("study_plan", [])
    analysis["learning_type"] = analysis.get("learning_type", "Undetermined")

    # ---------- RENDER ----------
    return templates.TemplateResponse(
        "parent/performance.html",
        {
            "request": request,
            **sidebar_context(request, "performance"),
            **analysis
        }
    )

@app.get("/parent/study-plan/download")
def download_study_plan(request: Request):
    if "user" not in request.session or request.session["user"]["role"] != "PARENT":
        return RedirectResponse("/", 302)

    student_id = request.session["user"]["student_id"]

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT full_name FROM students WHERE id=%s", (student_id,))
    student = cur.fetchone()
    conn.close()

    study_plan = generate_study_plan(student_id)

    pdf_path = generate_study_plan_pdf(
        student_name=student["full_name"],
        study_plan=study_plan
    )

    return FileResponse(
        pdf_path,
        filename="AI_Study_Plan.pdf",
        media_type="application/pdf"
    )




@app.get("/parent/certificates")
def parent_certificates(request: Request):
    if "user" not in request.session or request.session["user"]["role"] != "PARENT":
        return RedirectResponse("/", 302)

    student_id = request.session["user"]["student_id"]

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT * FROM certificates
        WHERE student_id=%s
        ORDER BY issued_date DESC
    """, (student_id,))
    certificates = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse(
        "parent/certificates.html",
        {
            "request": request,
            "certificates": certificates,
            **sidebar_context(request, "certificates")
        }
    )


# -------------------------------------------------
# BULLETIN BOARD (SHARED)
# -------------------------------------------------
@app.get("/{role}/bulletin")
def bulletin(role: str, request: Request):
    if "user" not in request.session:
        return RedirectResponse("/", 302)

    role = role.lower()
    user_role = request.session["user"]["role"].lower()

    # Prevent role spoofing
    if role != user_role:
        return RedirectResponse("/", 302)

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT title, content, file, created_by, created_at
        FROM bulletin
        ORDER BY created_at DESC
    """)
    posts = cur.fetchall()

    cur.close()
    conn.close()

    return templates.TemplateResponse(
        "bulletin.html",
        {
            "request": request,
            "bulletins": posts,
            "role": role,
            **sidebar_context(request, "bulletin")
        }
    )


@app.post("/teacher/bulletin")
def create_bulletin(
    request: Request,
    title: str = Form(...),
    content: str = Form(...),
    file: UploadFile = File(None)
):
    if "user" not in request.session or request.session["user"]["role"] != "TEACHER":
        return RedirectResponse("/", 302)

    filename = None

    if file and file.filename:
        os.makedirs("uploads", exist_ok=True)

        filename = file.filename
        with open(f"uploads/{filename}", "wb") as f:
            f.write(file.file.read())

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO bulletin (title, content, file, created_by, created_at)
        VALUES (%s, %s, %s, %s, CURDATE())
    """, (
        title,
        content,
        filename,
        request.session["user"]["username"]
    ))

    conn.commit()
    cur.close()
    conn.close()

    return RedirectResponse("/teacher/bulletin", 302)