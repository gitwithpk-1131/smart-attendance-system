"""
Handles face dataset capture during student registration, and building
face encodings from the captured images.

Uses the `face_recognition` library (built on dlib) as specified in the
project's tech stack. This module requires `face_recognition` and
`dlib` to be installed -- see README for setup notes, since dlib
requires a C++ build toolchain on some platforms.
"""

import os
import pickle
import cv2
import numpy as np

from config import DATASET_DIR, ENCODINGS_FILE, SAMPLES_PER_STUDENT

try:
    import face_recognition
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False


def capture_face_samples(student_id: str, camera_index: int = 0,
                          num_samples: int = SAMPLES_PER_STUDENT) -> int:
    """
    Opens the webcam and captures `num_samples` face images for the given
    student, saving them to dataset/<student_id>/. Returns the number of
    images actually captured.

    Uses OpenCV's Haar cascade for fast face detection during capture
    (separate from face_recognition's more accurate but slower detector,
    which is used later for encoding) -- this keeps the live capture
    loop responsive.
    """
    student_dir = os.path.join(DATASET_DIR, student_id)
    os.makedirs(student_dir, exist_ok=True)

    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    cam = cv2.VideoCapture(camera_index)
    if not cam.isOpened():
        raise RuntimeError(f"Could not open camera index {camera_index}")

    count = 0
    try:
        while count < num_samples:
            ok, frame = cam.read()
            if not ok:
                break

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

            for (x, y, w, h) in faces:
                face_img = frame[y:y + h, x:x + w]
                img_path = os.path.join(student_dir, f"{student_id}_{count}.jpg")
                cv2.imwrite(img_path, face_img)
                count += 1

                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                cv2.putText(frame, f"Samples: {count}/{num_samples}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                if count >= num_samples:
                    break

            cv2.imshow("Registering face -- press Q to cancel", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cam.release()
        cv2.destroyAllWindows()

    return count


def build_encodings():
    """
    Rebuilds the known-faces encoding file from every image in the
    dataset directory. Run this after registering new students.
    """
    if not FACE_RECOGNITION_AVAILABLE:
        raise ImportError(
            "The face_recognition library is not installed. "
            "Run: pip install face_recognition"
        )

    known_encodings = []
    known_student_ids = []
    known_names = []

    from database.db_manager import get_student

    for student_id in os.listdir(DATASET_DIR):
        student_dir = os.path.join(DATASET_DIR, student_id)
        if not os.path.isdir(student_dir):
            continue

        student = get_student(student_id)
        name = student["name"] if student else student_id

        for filename in os.listdir(student_dir):
            img_path = os.path.join(student_dir, filename)
            image = face_recognition.load_image_file(img_path)
            encodings = face_recognition.face_encodings(image)
            if encodings:
                known_encodings.append(encodings[0])
                known_student_ids.append(student_id)
                known_names.append(name)

    data = {
        "encodings": known_encodings,
        "student_ids": known_student_ids,
        "names": known_names,
    }
    with open(ENCODINGS_FILE, "wb") as f:
        pickle.dump(data, f)

    return len(known_encodings)


def load_encodings():
    if not os.path.exists(ENCODINGS_FILE):
        return {"encodings": [], "student_ids": [], "names": []}
    with open(ENCODINGS_FILE, "rb") as f:
        return pickle.load(f)
