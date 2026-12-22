"""Measure recognition accuracy on images the model has NOT been trained on.

Folder layout: dataset/<person name>/<image files>
"""
import argparse
import random
from pathlib import Path

from recogniser import FaceDetector, FaceRecogniser, decode_image


def split(items, test_share, rng):
    """Keep at least one image for training and one for testing."""
    items = items[:]
    rng.shuffle(items)
    count = min(len(items) - 1, max(1, round(len(items) * test_share)))
    return items[count:], items[:count]


def evaluate(dataset, detector, threshold=70.0, test_share=0.2, seed=42):
    rng = random.Random(seed)
    train_faces, train_labels, tests, skipped = [], [], [], 0
    people = sorted(p for p in Path(dataset).iterdir() if p.is_dir())
    used = 0
    for label, folder in enumerate(people):
        faces = []
        for path in sorted(folder.iterdir()):
            try:
                found = detector.find_faces(decode_image(path.read_bytes()))
            except (ValueError, OSError):
                found = []
            if len(found) == 1:
                faces.append(found[0])
            else:
                skipped += 1
        if len(faces) < 2:
            continue
        used += 1
        train, test = split(faces, test_share, rng)
        train_faces += train
        train_labels += [label] * len(train)
        tests += [(face, label) for face in test]
    if used < 2:
        raise ValueError("Need at least 2 people with 2 or more usable images each")

    model = FaceRecogniser(threshold)
    model.train(train_faces, train_labels)
    results = [(model.identify(face)[0], label) for face, label in tests]
    correct = sum(found == label for found, label in results)
    unknown = sum(found is None for found, _ in results)
    return {
        "people": used, "training images": len(train_faces), "test images": len(tests),
        "skipped images (not exactly one face)": skipped, "correct": correct,
        "wrong person": len(tests) - correct - unknown, "marked unknown": unknown,
        "accuracy": f"{correct / len(tests):.1%}",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset")
    parser.add_argument("--threshold", type=float, default=70.0)
    args = parser.parse_args()
    for name, value in evaluate(args.dataset, FaceDetector(), args.threshold).items():
        print(f"{name}: {value}")
