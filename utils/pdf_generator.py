from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import date

def generate_study_plan_pdf(student_name, study_plan):
    filename = f"uploads/study_plan_{student_name.replace(' ', '_')}.pdf"
    c = canvas.Canvas(filename, pagesize=A4)

    text = c.beginText(40, 800)
    text.setFont("Helvetica-Bold", 16)
    text.textLine("AI-Generated Study Plan")
    text.textLine("")

    text.setFont("Helvetica", 11)
    text.textLine(f"Student: {student_name}")
    text.textLine(f"Generated on: {date.today()}")
    text.textLine("")
    text.textLine("--------------------------------------------------")

    for s in study_plan:
        text.textLine("")
        text.textLine(f"Subject: {s['subject']}")
        text.textLine(f"Average Score: {s['average']}%")
        text.textLine(f"Priority Level: {s['priority']}")
        text.textLine(f"Recommended Daily Time: {s['daily_time']}")

    c.drawText(text)
    c.save()

    return filename
