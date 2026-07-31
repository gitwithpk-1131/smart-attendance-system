# Smart Attendance System using Face Recognition

An automated attendance management system that records attendance using
facial recognition technology, reducing manual effort, preventing proxy
attendance, and improving record management.

## Problem Statement

Conventional attendance systems rely on manual registers or ID
verification, making them susceptible to human errors, proxy
attendance, and inefficient record management. This project implements
an automated, secure, real-time face recognition-based attendance
solution.

## Features

- Face registration and facial dataset creation (webcam capture)
- Real-time face detection and recognition via live camera feed
- Automated attendance recording with duplicate-attendance prevention
- Student attendance history management
- Administrative dashboard showing today's attendance and stats
- Attendance report generation and export (CSV and PDF)
- Secure, user-friendly web interface

## Tech Stack

- **Python** -- core language
- **OpenCV** -- webcam capture, Haar cascade face detection during registration
- **face_recognition** (built on dlib) -- face encoding and recognition
- **Flask** -- backend web application and routing
- **NumPy** -- encoding comparison
- **SQLite** -- student and attendance record storage
- **HTML / CSS / JavaScript** -- frontend interface
- **ReportLab** -- PDF report generation

## Project Structure

```
smart-attendance-system/
├── app.py                          # Flask app and all routes
├── config.py                       # Paths and tunable constants
├── requirements.txt
├── database/
│   └── db_manager.py                # SQLite: students + attendance
├── face_recognition_module/
│   ├── face_detector.py             # Dataset capture + encoding build
│   └── recognizer.py                # Real-time recognition + attendance marking
├── utils/
│   └── report_generator.py          # CSV/PDF export
├── templates/
│   ├── base.html
│   ├── index.html                    # Dashboard
│   ├── register.html
│   ├── students.html                 # Admin: student list + capture/remove
│   ├── attendance.html                # Live camera feed page
│   └── reports.html
├── static/css/style.css
├── dataset/                          # Captured face images (per student, gitignored)
├── encodings/                        # known_faces.pkl (gitignored, generated)
└── attendance.db                     # SQLite DB (gitignored, generated)
```

## Setup & Run Locally

**This app requires a webcam and must run on your local machine, not a
headless server.**

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### A note on installing `face_recognition` / `dlib`

`dlib` compiles native code and needs a C++ build toolchain. This is
the step most likely to need extra setup:

- **Windows**: Install [CMake](https://cmake.org/download/) and
  "Desktop development with C++" via the
  [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)
  before running `pip install dlib`.
- **Mac**: `brew install cmake` first.
- **Linux**: `sudo apt install cmake build-essential` first.

If `dlib` still fails to build, an easier path is:
```bash
pip install cmake
pip install dlib
pip install face_recognition
```
installed as separate steps in that order, rather than all at once via
`requirements.txt`.

### Running the app

```bash
python app.py
```

Then open `http://localhost:5000`.

## Usage Workflow

1. **Register a student** -- go to *Register*, enter their ID and name.
2. **Capture their face** -- go to *Students*, click *Capture Faces* next
   to their name. This opens your webcam and saves ~20 face samples.
   Press `Q` to stop early if needed.
3. **Rebuild encodings** -- after capturing faces for all students,
   click *Rebuild Encodings* on the Students page. This processes every
   captured image into a face encoding used for recognition.
4. **Take attendance** -- go to *Take Attendance*. The live camera feed
   will box and label recognized faces in green, automatically marking
   them present (duplicate marks within the same minute are ignored).
   Unrecognized faces are boxed in red.
5. **Download reports** -- go to *Reports* to export today's attendance,
   a custom date range, or a single student's history as CSV or PDF.

## Design Notes

- **Duplicate prevention**: a student recognized repeatedly across
  video frames is only marked present once per configurable time
  window (`DUPLICATE_WINDOW_MINUTES` in `config.py`), not once per frame.
- **Recognition tolerance**: `RECOGNITION_TOLERANCE` in `config.py`
  controls match strictness. Lower values reduce false positives but
  may miss valid matches in poor lighting -- tune this for your
  environment.
- **Graceful degradation**: every route that depends on
  `face_recognition` checks for its availability first and shows a
  clear error message rather than crashing, so the rest of the app
  (dashboard, student management, reports) remains usable even before
  face recognition dependencies are fully installed.

## Disclaimer

Facial recognition accuracy depends on lighting, camera quality, and
face angle. This project is intended as an educational demonstration
of computer vision and attendance automation, not a production-grade
biometric security system.
