"""Flask web app for the face attendance system."""
import csv
import io
import os
import sqlite3
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit

import cv2
from flask import Flask, Response, abort, jsonify, render_template, request

from database import Database
from recogniser import FaceDetector, FaceRecogniser, decode_image

BASE = Path(__file__).parent


def create_app(data_dir=None, detector=None):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
    data_dir = Path(data_dir or os.environ.get("DATA_DIR", BASE / "data"))
    data_dir.mkdir(parents=True, exist_ok=True)

    db = Database(data_dir / "attendance.db")
    detector = detector or FaceDetector()
    recogniser = FaceRecogniser(float(os.environ.get("MATCH_THRESHOLD", 70)))

    def retrain():
        samples = db.samples()
        recogniser.train([decode_image(face) for _, face in samples], [p for p, _ in samples])

    retrain()

    def single_face():
        upload = request.files.get("image")
        faces = detector.find_faces(decode_image(upload.read() if upload else b""))
        if len(faces) != 1:
            raise ValueError("No face found" if not faces else "Only one person at a time, please")
        return faces[0]

    def chosen_day():
        try:
            return date.fromisoformat(request.args.get("day") or date.today().isoformat()).isoformat()
        except ValueError:
            abort(400, "Use the date format YYYY-MM-DD")

    @app.before_request
    def block_other_sites():
        origin = request.headers.get("Origin")
        if request.method != "GET" and origin and urlsplit(origin).netloc != request.host:
            abort(403)

    @app.errorhandler(ValueError)
    def bad_input(error):
        return jsonify(error=str(error)), 400

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/register")
    def register():
        return render_template("register.html")

    @app.get("/api/people")
    def list_people():
        return jsonify(db.people())

    @app.post("/api/people")
    def add_person():
        body = request.get_json(silent=True)
        body = body if isinstance(body, dict) else {}
        student_id, name = (str(body.get(k) or "").strip() for k in ("student_id", "name"))
        if not student_id or not name or len(student_id) > 30 or len(name) > 80:
            raise ValueError("Enter a student ID (up to 30 characters) and a name (up to 80)")
        try:
            return jsonify(id=db.add_person(student_id, name)), 201
        except sqlite3.IntegrityError:
            return jsonify(error="This student ID is already registered"), 409

    @app.delete("/api/people/<int:person_id>")
    def delete_person(person_id):
        if not db.delete_person(person_id):
            return jsonify(error="Person not found"), 404
        retrain()
        return "", 204

    @app.post("/api/people/<int:person_id>/samples")
    def add_sample(person_id):
        if not db.person(person_id):
            return jsonify(error="Person not found"), 404
        _, png = cv2.imencode(".png", single_face())
        return jsonify(samples=db.add_sample(person_id, png.tobytes())), 201

    @app.post("/api/train")
    def train():
        retrain()
        return jsonify(samples=len(db.samples()))

    @app.post("/api/recognise")
    def recognise():
        person_id, distance = recogniser.identify(single_face())
        person = db.person(person_id) if person_id is not None else None
        if not person:
            return jsonify(status="unknown", distance=distance)
        new = db.mark(person_id, datetime.now())
        return jsonify(status="marked" if new else "already_marked", name=person["name"],
                       distance=round(distance, 1))

    @app.get("/api/attendance")
    def attendance():
        return jsonify(db.attendance(chosen_day()))

    @app.get("/attendance.csv")
    def export():
        def safe(text):  # stops spreadsheet apps running a name as a formula
            return "'" + text if text[:1] in "=+-@\t\r" else text

        day, output = chosen_day(), io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Student ID", "Name", "Date", "Time"])
        for row in db.attendance(day):
            writer.writerow([safe(row["student_id"]), safe(row["name"]), row["day"], row["time"]])
        return Response(output.getvalue(), mimetype="text/csv", headers={
            "Content-Disposition": f"attachment; filename=attendance-{day}.csv"})

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
