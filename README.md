# Face Attendance System

A Flask web app that recognises registered people through a webcam and records their attendance once per day.

**Built with:** Python, Flask, OpenCV (Haar cascade and LBPH), SQLite, JavaScript

## How it works

1. The browser sends a camera frame to Flask.
2. A Haar cascade finds the face. Frames with no face or several faces are rejected.
3. The face is cropped, resized to 200x200 and contrast-balanced.
4. LBPH returns the closest person and a distance. **A lower distance is a better match.**
5. Above the threshold (70 by default), the person is treated as unknown.
6. Otherwise attendance is saved. A database rule allows one record per person per day.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000, register a person, then go to the Attendance page and press **Start**.

Set the `MATCH_THRESHOLD` environment variable to change the threshold. Lower is stricter.

## Test it

```bash
python -m unittest discover tests
```

## Measure accuracy

Put photos in `dataset/<person name>/`, with permission from everyone in them, then run:

```bash
python evaluate.py dataset
```

The script tests only on images that were not used for training. It reports the number of people and images, wrong matches, unknowns and accuracy.

## Limitations

- **No liveness check:** a printed photo may fool it, so it isn't suitable for security.
- LBPH is sensitive to lighting, pose and glasses.
- It has no login and runs only on your own computer. Don't expose it to the internet.

## Privacy

Face photos and attendance stay in `data/`, which Git ignores. Get each person's permission first. Deleting a person also removes their face data and attendance.
