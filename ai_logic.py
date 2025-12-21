from database import get_connection
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.cluster import KMeans


# -------------------------------------------------
# BASIC METRICS
# -------------------------------------------------

def get_avg_and_percentile(student_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    # Student average
    cur.execute("""
        SELECT ROUND(AVG((marks_obtained / max_marks) * 100), 2) AS avg
        FROM marks WHERE student_id=%s
    """, (student_id,))
    avg = cur.fetchone()["avg"] or 0

    # Class averages
    cur.execute("""
        SELECT student_id,
               AVG((marks_obtained / max_marks) * 100) AS avg
        FROM marks
        GROUP BY student_id
    """)
    rows = cur.fetchall()
    scores = [r["avg"] for r in rows if r["avg"] is not None]

    percentile = (
        sum(1 for s in scores if s <= avg) / len(scores) * 100
        if scores else 0
    )

    cur.close()
    conn.close()

    return round(avg, 2), round(percentile, 1)


def analyze_subjects(student_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT subject,
               ROUND(AVG((marks_obtained / max_marks) * 100), 2) AS avg
        FROM marks
        WHERE student_id=%s
        GROUP BY subject
    """, (student_id,))
    rows = cur.fetchall()

    cur.close()
    conn.close()

    strong = [r for r in rows if r["avg"] >= 75]
    weak = [r for r in rows if r["avg"] < 75]

    return strong, weak


# -------------------------------------------------
# STUDY PLAN (RULE-BASED AI)
# -------------------------------------------------
def generate_study_plan(student_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT subject,
               ROUND(AVG(marks_obtained / max_marks * 100), 1) AS avg
        FROM marks
        WHERE student_id = %s
        GROUP BY subject
    """, (student_id,))

    subjects = cur.fetchall()
    conn.close()

    plan = []

    for s in subjects:
        avg = float(s["avg"])

        if avg < 60:
            priority = "High"
            daily_time = "60–90 minutes"
        elif avg < 75:
            priority = "Medium"
            daily_time = "30–45 minutes"
        else:
            priority = "Low"
            daily_time = "15–20 minutes"

        plan.append({
            "subject": s["subject"],
            "average": avg,
            "priority": priority,
            "daily_time": daily_time
        })

    return plan



# -------------------------------------------------
# FINAL SCORE PREDICTION (ML)
# -------------------------------------------------

def predict_final_score(student_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("""
        SELECT exam_name,
               AVG(marks_obtained / max_marks * 100) AS avg
        FROM marks
        WHERE student_id=%s
        GROUP BY exam_name
        ORDER BY FIELD(exam_name,'UT1','Mid Term','UT2','Final')
    """, (student_id,))
    rows = cur.fetchall()

    exam_map = {"UT1": 1, "Mid Term": 2, "UT2": 3}
    X, y = [], []

    for r in rows:
        if r["exam_name"] in exam_map:
            X.append([exam_map[r["exam_name"]]])
            y.append(float(r["avg"]))

    if len(X) < 2:
        return None

    model = LinearRegression()
    model.fit(X, y)

    predicted = model.predict([[4]])[0]
    cur.close()
    conn.close()

    return round(float(predicted), 1)


# -------------------------------------------------
# LEARNING TYPE CLUSTERING (ML)
# -------------------------------------------------

def get_student_features(student_id: int):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    # Avg marks
    cur.execute("""
        SELECT AVG(marks_obtained / max_marks * 100) AS avg
        FROM marks WHERE student_id=%s
    """, (student_id,))
    avg = cur.fetchone()["avg"] or 0

    # Attendance %
    cur.execute("""
        SELECT SUM(status='PRESENT') / COUNT(*) * 100 AS attendance
        FROM attendance WHERE student_id=%s
    """, (student_id,))
    attendance = cur.fetchone()["attendance"] or 0

    # Consistency (std deviation)
    cur.execute("""
        SELECT marks_obtained / max_marks * 100 AS percent
        FROM marks WHERE student_id=%s
    """, (student_id,))
    scores = [float(r["percent"]) for r in cur.fetchall()]
    consistency = np.std(scores) if scores else 0

    cur.close()
    conn.close()

    return [avg, attendance, consistency]


def interpret_learning_type(features):
    avg, attendance, consistency = features

    if avg > 75 and attendance > 85:
        return "High Performer"
    elif attendance < 70:
        return "Irregular Learner"
    else:
        return "Needs Academic Support"


# -------------------------------------------------
# 🔥 MASTER AI FUNCTION (USED BY ROUTES)
# -------------------------------------------------

def analyze_student_performance(student_id: int):
    avg_marks, percentile = get_avg_and_percentile(student_id)
    strong_subjects, weak_subjects = analyze_subjects(student_id)

    labels = [s["subject"] for s in strong_subjects + weak_subjects]
    values = [s["avg"] for s in strong_subjects + weak_subjects]

    study_plan = generate_study_plan(student_id)
    predicted_final = predict_final_score(student_id)

    features = get_student_features(student_id)
    learning_type = interpret_learning_type(features)

    return {
        "avg_marks": avg_marks,
        "percentile": percentile,
        "strong_subjects": strong_subjects,
        "weak_subjects": weak_subjects,
        "chart_labels": labels,
        "chart_values": values,
        "study_plan": study_plan,
        "predicted_final": predicted_final,
        "learning_type": learning_type
    }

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