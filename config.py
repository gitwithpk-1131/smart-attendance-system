"""
Central configuration for the Smart Attendance System.
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_DIR = os.path.join(BASE_DIR, "dataset")
ENCODINGS_DIR = os.path.join(BASE_DIR, "encodings")
ENCODINGS_FILE = os.path.join(ENCODINGS_DIR, "known_faces.pkl")
DB_PATH = os.path.join(BASE_DIR, "attendance.db")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

# Number of face samples to capture per student during registration
SAMPLES_PER_STUDENT = 20

# Recognition tolerance: lower = stricter match (0.6 is face_recognition's
# recommended default; 0.4-0.5 reduces false positives at the cost of
# occasionally missing valid matches under poor lighting)
RECOGNITION_TOLERANCE = 0.5

# Minutes that must pass before the same student can be marked present
# again on the same day (prevents duplicate rows from repeated frames)
DUPLICATE_WINDOW_MINUTES = 1

os.makedirs(DATASET_DIR, exist_ok=True)
os.makedirs(ENCODINGS_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)
