"""
Smart Attendance System using Face Recognition -- Flask application.
"""

import os
from datetime import datetime
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, Response, send_file, jsonify
)

from config import DATASET_DIR
from database.db_manager import (
    init_db, add_student, get_all_students, get_student, delete_student,
    get_attendance_by_date, get_attendance_by_student, get_attendance_range,
    get_dashboard_stats,
)
from utils.report_generator import generate_csv, generate_pdf

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

init_db()


# ---------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------
@app.route("/")
def dashboard():
    stats = get_dashboard_stats()
    today = datetime.now().strftime("%Y-%m-%d")
    today_records = get_attendance_by_date(today)
    return render_template("index.html", stats=stats, today_records=today_records, today=today)


# ---------------------------------------------------------------------
# Student registration
# ---------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        student_id = request.form.get("student_id", "").strip()
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()

        if not student_id or not name:
            flash("Student ID and name are required.", "error")
            return redirect(url_for("register"))

        success = add_student(student_id, name, department)
        if not success:
            flash(f"Student ID '{student_id}' already exists.", "error")
            return redirect(url_for("register"))

        flash(
            f"Student '{name}' registered. Now run the face capture step "
            f"locally (see README) to build their face dataset.",
            "success",
        )
        return redirect(url_for("students"))

    return render_template("register.html")


@app.route("/capture/<student_id>")
def capture_faces(student_id):
    """
    Triggers webcam-based face capture for a registered student.
    This must run on a machine with a physical camera attached --
    it will not work on a headless server.
    """
    from face_recognition_module.face_detector import capture_face_samples, FACE_RECOGNITION_AVAILABLE

    if not FACE_RECOGNITION_AVAILABLE:
        flash("face_recognition library is not installed. See README setup steps.", "error")
        return redirect(url_for("students"))

    student = get_student(student_id)
    if not student:
        flash("Student not found.", "error")
        return redirect(url_for("students"))

    try:
        count = capture_face_samples(student_id)
        flash(f"Captured {count} face samples for {student['name']}.", "success")
    except RuntimeError as e:
        flash(str(e), "error")

    return redirect(url_for("students"))


@app.route("/build-encodings")
def build_encodings_route():
    from face_recognition_module.face_detector import build_encodings, FACE_RECOGNITION_AVAILABLE

    if not FACE_RECOGNITION_AVAILABLE:
        flash("face_recognition library is not installed. See README setup steps.", "error")
        return redirect(url_for("students"))

    try:
        count = build_encodings()
        flash(f"Rebuilt encodings from {count} face images.", "success")
    except Exception as e:
        flash(f"Failed to build encodings: {e}", "error")

    return redirect(url_for("students"))


@app.route("/students")
def students():
    all_students = get_all_students()
    students_with_status = []
    for s in all_students:
        dataset_path = os.path.join(DATASET_DIR, s["student_id"])
        sample_count = len(os.listdir(dataset_path)) if os.path.isdir(dataset_path) else 0
        s["sample_count"] = sample_count
        students_with_status.append(s)
    return render_template("students.html", students=students_with_status)


@app.route("/students/<student_id>/delete", methods=["POST"])
def remove_student(student_id):
    delete_student(student_id)
    flash("Student removed.", "success")
    return redirect(url_for("students"))


# ---------------------------------------------------------------------
# Live attendance (camera feed)
# ---------------------------------------------------------------------
@app.route("/attendance")
def attendance_live():
    return render_template("attendance.html")


@app.route("/video-feed")
def video_feed():
    from face_recognition_module.recognizer import generate_attendance_stream, FACE_RECOGNITION_AVAILABLE

    if not FACE_RECOGNITION_AVAILABLE:
        return "face_recognition library is not installed.", 500

    return Response(
        generate_attendance_stream(),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


# ---------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------
@app.route("/reports")
def reports():
    today = datetime.now().strftime("%Y-%m-%d")
    students_list = get_all_students()
    return render_template("reports.html", today=today, students=students_list)


@app.route("/reports/download")
def download_report():
    report_format = request.args.get("format", "csv")
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    student_id = request.args.get("student_id")

    if student_id:
        records = get_attendance_by_student(student_id)
        title = f"Attendance Report -- {student_id}"
    elif start_date and end_date:
        records = get_attendance_range(start_date, end_date)
        title = f"Attendance Report -- {start_date} to {end_date}"
    else:
        today = datetime.now().strftime("%Y-%m-%d")
        records = get_attendance_by_date(today)
        title = f"Attendance Report -- {today}"

    filename_base = f"attendance_{datetime.now().strftime('%Y%m%d_%H%M')}"

    if report_format == "pdf":
        buffer = generate_pdf(records, title)
        return send_file(buffer, as_attachment=True,
                          download_name=f"{filename_base}.pdf", mimetype="application/pdf")
    else:
        buffer = generate_csv(records)
        return send_file(buffer, as_attachment=True,
                          download_name=f"{filename_base}.csv", mimetype="text/csv")


# ---------------------------------------------------------------------
# API endpoint (used by the dashboard for live stat refresh)
# ---------------------------------------------------------------------
@app.route("/api/stats")
def api_stats():
    return jsonify(get_dashboard_stats())


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
