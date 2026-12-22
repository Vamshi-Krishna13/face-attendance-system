"""These tests use patterns instead of real faces, so no personal data is stored."""
import io
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1]))
from app import create_app
from database import Database
from evaluate import evaluate


class WholeImageDetector:
    """Treats the whole image as one face. A black image has no face."""

    def find_faces(self, gray):
        return [cv2.resize(gray, (200, 200))] if gray.any() else []


def pattern(kind, seed=0):
    y, x = np.mgrid[0:200, 0:200]
    base = {"a": np.sin(x / 6), "b": np.sin(y / 15) * np.sin(x / 15)}[kind]
    noise = np.random.default_rng(seed).normal(0, 3, (200, 200))
    image = np.clip(128 + base * 80 + noise, 1, 255).astype(np.uint8)
    return cv2.imencode(".png", image)[1].tobytes()


def upload(data):
    return {"image": (io.BytesIO(data), "face.png")}


class AppTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.client = create_app(self.folder, WholeImageDetector()).test_client()

    def register(self, student_id, name, kind):
        person = self.client.post("/api/people", json={"student_id": student_id, "name": name}).json["id"]
        for seed in range(4):
            r = self.client.post(f"/api/people/{person}/samples", data=upload(pattern(kind, seed)))
            self.assertEqual(r.status_code, 201)
        self.client.post("/api/train")
        return person

    def recognise(self, data):
        return self.client.post("/api/recognise", data=upload(data))

    def test_recognises_and_marks_only_once(self):
        self.register("1", "Asha", "a")
        self.register("2", "Ben", "b")
        first = self.recognise(pattern("b", 99)).json
        self.assertEqual((first["status"], first["name"]), ("marked", "Ben"))
        self.assertEqual(self.recognise(pattern("b", 98)).json["status"], "already_marked")
        self.assertEqual(len(self.client.get("/api/attendance").json), 1)

    def test_unknown_person_is_not_marked(self):
        self.register("1", "Asha", "a")
        self.assertEqual(self.recognise(pattern("b")).json["status"], "unknown")
        self.assertEqual(self.client.get("/api/attendance").json, [])

    def test_bad_requests(self):
        self.assertEqual(self.recognise(b"not an image").status_code, 400)
        self.assertEqual(self.client.post("/api/people", json={}).status_code, 400)
        self.assertEqual(self.client.get("/api/attendance?day=today").status_code, 400)
        self.register("1", "Asha", "a")
        again = self.client.post("/api/people", json={"student_id": "1", "name": "X"})
        self.assertEqual(again.status_code, 409)

    def test_other_websites_are_blocked(self):
        r = self.client.post("/api/train", headers={"Origin": "https://evil.example"})
        self.assertEqual(r.status_code, 403)

    def test_delete_removes_face_data(self):
        person = self.register("1", "Asha", "a")
        self.assertEqual(self.client.delete(f"/api/people/{person}").status_code, 204)
        self.assertEqual(Database(self.folder / "attendance.db").samples(), [])
        self.assertEqual(self.recognise(pattern("a")).json["status"], "unknown")

    def test_csv_export(self):
        self.register("1", "=1+1", "a")
        self.recognise(pattern("a", 50))
        self.assertIn("'=1+1", self.client.get("/attendance.csv").text)

    def test_evaluation_uses_separate_test_images(self):
        for kind in "ab":
            folder = self.folder / "dataset" / kind
            folder.mkdir(parents=True)
            for seed in range(5):
                (folder / f"{seed}.png").write_bytes(pattern(kind, seed))
        result = evaluate(self.folder / "dataset", WholeImageDetector())
        self.assertEqual((result["training images"], result["test images"]), (8, 2))
        self.assertEqual(result["accuracy"], "100.0%")


if __name__ == "__main__":
    unittest.main()
