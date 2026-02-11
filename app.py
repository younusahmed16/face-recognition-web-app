import cv2
import face_recognition
import os
import numpy as np
import time
import threading
from flask import Flask, Response, render_template

app = Flask(__name__)

# ================= CONFIG =================
RECOGNITION_INTERVAL = 1.0
FACE_THRESHOLD = 0.45

# ================= LOAD KNOWN FACES =================
known_face_encodings = []
known_face_names = []

KNOWN_FACES_DIR = "known_faces"
print("🔹 Loading known faces...")

for file in os.listdir(KNOWN_FACES_DIR):
    if file.lower().endswith((".jpg", ".jpeg", ".png")):
        path = os.path.join(KNOWN_FACES_DIR, file)
        image = face_recognition.load_image_file(path)
        encodings = face_recognition.face_encodings(image)

        if encodings:
            known_face_encodings.append(encodings[0])
            known_face_names.append(os.path.splitext(file)[0])
            print("   Loaded:", file)

# ================= CAMERA =================
camera = cv2.VideoCapture(0, cv2.CAP_MSMF)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
camera.set(cv2.CAP_PROP_FPS, 30)
camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

latest_frame = None
frame_lock = threading.Lock()

# ================= CAMERA THREAD =================
def camera_reader():
    global latest_frame
    while True:
        success, frame = camera.read()
        if success:
            with frame_lock:
                latest_frame = frame

threading.Thread(target=camera_reader, daemon=True).start()

# ================= STREAM (LIVE FACE RECOGNITION) =================
def generate_frames():
    process_every_n_frames = 10   # 🔥 main lag fix
    frame_count = 0

    face_locations = []
    face_names = []

    while True:
        with frame_lock:
            frame = latest_frame.copy() if latest_frame is not None else None

        if frame is None:
            continue

        frame_count += 1

        # 🔹 PROCESS FACE RECOGNITION OCCASIONALLY
        if frame_count % process_every_n_frames == 0:

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            face_locations = face_recognition.face_locations(
                rgb_frame,
                model="hog"   # use "cnn" ONLY if GPU available
            )

            face_encodings = face_recognition.face_encodings(
                rgb_frame, face_locations
            )

            face_names = []

            for face_encoding in face_encodings:
                name = "Unknown"

                if known_face_encodings:
                    distances = face_recognition.face_distance(
                        known_face_encodings, face_encoding
                    )
                    best_match = np.argmin(distances)

                    if distances[best_match] < FACE_THRESHOLD:
                        name = known_face_names[best_match]

                face_names.append(name)

        # 🔹 DRAW LAST KNOWN RESULTS (FAST)
        for (top, right, bottom, left), name in zip(face_locations, face_names):

            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)

            cv2.rectangle(
                frame,
                (left, top - 30),
                (right, top),
                (0, 255, 0),
                cv2.FILLED
            )

            cv2.putText(
                frame,
                name,
                (left + 6, top - 6),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 0),
                2
            )

        success, buffer = cv2.imencode(
            ".jpg", frame,
            [cv2.IMWRITE_JPEG_QUALITY, 50]
        )
        if not success:
            continue

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buffer.tobytes()
            + b"\r\n"
        )


# ================= ROUTES =================
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/video")
def video():
    return Response(
        generate_frames(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )

# ================= MAIN =================
if __name__ == "__main__":
    print("🚀 LIVE FACE RECOGNITION SYSTEM RUNNING")
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        threaded=True,
        use_reloader=False
    )
