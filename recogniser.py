"""Face detection (Haar cascade) and recognition (LBPH)."""
from pathlib import Path

import cv2
import numpy as np

FACE_SIZE = (200, 200)
CASCADE = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"


def decode_image(data):
    """Turn uploaded JPEG or PNG bytes into a grayscale image."""
    if not data:
        raise ValueError("No image was received")
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError("The file is not a valid image")
    return image


class FaceDetector:
    def __init__(self, cascade_path=CASCADE):
        self.cascade = cv2.CascadeClassifier(str(cascade_path))
        if self.cascade.empty():
            raise RuntimeError(f"Could not load the Haar cascade: {cascade_path}")

    def find_faces(self, gray):
        """Return each face as a 200x200 image with balanced contrast."""
        boxes = self.cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80)
        )
        return [
            cv2.resize(cv2.equalizeHist(gray[y:y + h, x:x + w]), FACE_SIZE)
            for x, y, w, h in boxes
        ]


class FaceRecogniser:
    """LBPH gives a distance: a LOWER number means a BETTER match."""

    def __init__(self, threshold=70.0):
        self.threshold = threshold
        self.model = None

    def train(self, faces, labels):
        if not faces:
            self.model = None
            return
        self.model = cv2.face.LBPHFaceRecognizer_create()
        self.model.train(faces, np.array(labels, dtype=np.int32))

    def identify(self, face):
        """Return (label, distance). The label is None for an unknown person."""
        if self.model is None:
            return None, None
        label, distance = self.model.predict(face)
        return (label if distance <= self.threshold else None), distance
