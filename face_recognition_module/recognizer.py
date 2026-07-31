"""
Real-time face recognition against the known-faces encoding database,
used to automatically mark attendance from a live camera feed.
"""

import cv2
import numpy as np

from config import RECOGNITION_TOLERANCE
from face_recognition_module.face_detector import load_encodings, FACE_RECOGNITION_AVAILABLE
from database.db_manager import mark_attendance

if FACE_RECOGNITION_AVAILABLE:
    import face_recognition


def recognize_faces_in_frame(frame, known_data):
    """
    Given a BGR video frame and a loaded known-faces dict, returns a list
    of (student_id, name, (top, right, bottom, left)) for every face
    detected in the frame, using "Unknown" for unmatched faces.
    """
    if not FACE_RECOGNITION_AVAILABLE:
        raise ImportError("face_recognition library is not installed.")

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    results = []
    for encoding, location in zip(face_encodings, face_locations):
        student_id, name = "Unknown", "Unknown"

        if known_data["encodings"]:
            distances = face_recognition.face_distance(known_data["encodings"], encoding)
            best_match_idx = int(np.argmin(distances))
            if distances[best_match_idx] <= RECOGNITION_TOLERANCE:
                student_id = known_data["student_ids"][best_match_idx]
                name = known_data["names"][best_match_idx]

        results.append((student_id, name, location))

    return results


def generate_attendance_stream(camera_index: int = 0):
    """
    Generator that yields MJPEG-encoded frames with recognized faces
    boxed and labeled, marking attendance automatically as students are
    recognized. Intended to be consumed by a Flask streaming route.
    """
    known_data = load_encodings()
    cam = cv2.VideoCapture(camera_index)

    try:
        while True:
            ok, frame = cam.read()
            if not ok:
                break

            recognized = recognize_faces_in_frame(frame, known_data)

            for student_id, name, (top, right, bottom, left) in recognized:
                color = (0, 200, 0) if student_id != "Unknown" else (0, 0, 200)
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                cv2.putText(frame, name, (left, top - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

                if student_id != "Unknown":
                    marked = mark_attendance(student_id, name)
                    if marked:
                        cv2.putText(frame, "Marked present", (left, bottom + 20),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 0), 2)

            ok, buffer = cv2.imencode(".jpg", frame)
            if not ok:
                continue
            frame_bytes = buffer.tobytes()
            yield (b"--frame\r\n"
                   b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n")
    finally:
        cam.release()
