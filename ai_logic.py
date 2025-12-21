from database import get_connection
from datetime import date
def analyze_student_performance(student_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    # Subject-wise averages
    cur.execute("""
        SELECT subject,
               ROUND(AVG((marks_obtained / max_marks) * 100), 2) AS avg
        FROM marks
        WHERE student_id = %s
        GROUP BY subject
    """, (student_id,))
    subjects = cur.fetchall()

    # Overall average
    overall_avg = round(
        sum(s["avg"] for s in subjects) / len(subjects), 2
    ) if subjects else 0

    # Percentile (simplified)
    cur.execute("""
        SELECT ROUND(
            SUM(CASE WHEN avg_marks < %s THEN 1 ELSE 0 END) /
            COUNT(*) * 100, 2
        ) AS percentile
        FROM (
            SELECT student_id,
                   AVG((marks_obtained / max_marks) * 100) AS avg_marks
            FROM marks
            GROUP BY student_id
        ) t
    """, (overall_avg,))
    percentile = cur.fetchone()["percentile"] or 0

    strong, weak = [], []

    for s in subjects:
        if s["avg"] >= 85:
            strong.append(s)
        elif s["avg"] < 60:
            weak.append(s)

    conn.close()

    return {
        "overall_avg": overall_avg,
        "percentile": percentile,
        "strong_subjects": strong,
        "weak_subjects": weak,
        "all_subjects": subjects
    }

def get_exam_wise_marks(student_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT exam_name,
               subject,
               marks_obtained,
               max_marks,
               ROUND((marks_obtained / max_marks) * 100, 2) AS percentage
        FROM marks
        WHERE student_id = %s
        ORDER BY exam_name
    """, (student_id,))

    rows = cur.fetchall()
    conn.close()

    exams = {}
    for r in rows:
        exam = r["exam_name"]
        if exam not in exams:
            exams[exam] = []

        exams[exam].append({
            "subject": r["subject"],
            "marks": r["marks_obtained"],
            "max": r["max_marks"],
            "percentage": r["percentage"]
        })

    return exams



def get_monthly_attendance(student_id: int, year: int, month: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT attendance_date, status, reason
        FROM attendance
        WHERE student_id = %s
          AND YEAR(attendance_date) = %s
          AND MONTH(attendance_date) = %s
    """, (student_id, year, month))

    rows = cur.fetchall()
    conn.close()

    attendance = {}
    for r in rows:
        attendance[r["attendance_date"].day] = {
            "status": r["status"],
            "reason": r["reason"]
        }

    return attendance

from database import get_connection

# ------------------------------------
# Average marks + class percentile
# ------------------------------------
def get_avg_and_percentile(student_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    # Student average
    cur.execute("""
        SELECT ROUND(AVG((marks_obtained / max_marks) * 100), 2) AS avg
        FROM marks
        WHERE student_id = %s
    """, (student_id,))
    avg = cur.fetchone()["avg"] or 0

    # Class percentiles
    cur.execute("""
        SELECT student_id,
               ROUND(AVG((marks_obtained / max_marks) * 100), 2) AS avg
        FROM marks
        GROUP BY student_id
        ORDER BY avg
    """)
    rows = cur.fetchall()

    scores = [r["avg"] for r in rows]
    student_avg = avg

    percentile = (
        sum(1 for s in scores if s <= student_avg) / len(scores) * 100
        if scores else 0
    )

    cur.close()
    conn.close()

    return avg, round(percentile, 1)



# ------------------------------------
# AI-ish subject analysis
# ------------------------------------
def analyze_subjects(student_id: int, threshold=75):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT
            subject,
            ROUND(AVG((marks_obtained / max_marks) * 100), 2) AS avg
        FROM marks
        WHERE student_id = %s
        GROUP BY subject
    """, (student_id,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    strong = [r for r in rows if r["avg"] >= threshold]
    weak = [r for r in rows if r["avg"] < threshold]

    return strong, weak



# ------------------------------------
# Exam-wise marks
# ------------------------------------

def get_exam_wise_marks(student_id: int):
    """
    Returns:
    {
        "Unit Test 1": [
            {"subject": "Maths", "percent": 78.0},
            {"subject": "Science", "percent": 82.5}
        ],
        "Mid Term": [...]
    }
    """

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT
            exam_name,
            subject,
            ROUND((marks_obtained / max_marks) * 100, 2) AS percent
        FROM marks
        WHERE student_id = %s
        ORDER BY exam_name, subject
    """, (student_id,))

    rows = cur.fetchall()
    cur.close()
    conn.close()

    exam_map = {}
    for r in rows:
        exam = r["exam_name"] or "General"
        exam_map.setdefault(exam, []).append({
            "subject": r["subject"],
            "percent": r["percent"]
        })

    return exam_map


# ------------------------------------
# Monthly attendance (calendar)
# ------------------------------------
def get_monthly_attendance(student_id: int, year: int, month: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT DAY(attendance_date) AS day,
               status
        FROM attendance
        WHERE student_id = %s
          AND YEAR(attendance_date) = %s
          AND MONTH(attendance_date) = %s
    """, (student_id, year, month))

    rows = cur.fetchall()
    conn.close()

    attendance = {}
    for r in rows:
        attendance[r["day"]] = {
            "status": r["status"]
        }

    return attendance

def analyze_student_performance(student_id):
    avg_marks, percentile = get_avg_and_percentile(student_id)
    strong_subjects, weak_subjects = analyze_subjects(student_id)

    labels = [s["subject"] for s in strong_subjects + weak_subjects]
    values = [s["avg"] for s in strong_subjects + weak_subjects]

    return {
        "avg_marks": avg_marks,
        "percentile": percentile,
        "strong_subjects": strong_subjects,
        "weak_subjects": weak_subjects,
        "chart_labels": labels,
        "chart_values": values
    }
