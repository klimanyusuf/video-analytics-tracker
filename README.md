# video-analytics-tracker

Multi-object tracking and line-crossing counts for single-camera video. Detections come in per frame, so this project does not depend on a detector model. Plug in YOLO, RT-DETR or any detector that outputs boxes.

## What it does

- **Association** matches each new detection to the track whose constant-velocity prediction overlaps it most (greedy IoU). Velocity comes from the last matched motion.
- **Lifecycle.** A track is tentative until seen in two frames, so a one-frame false detection never appears as an object. An occluded track is kept for up to `max_age` frames and retired after that.
- **Line counting.** An object is counted when its centroid crosses a virtual line. It is counted once, even if it crosses back.

## Run

```bash
pip install -r requirements.txt
pytest -q   # 10 tests
```

## Tests cover

- IoU against known values
- ID stability for a moving object, and for two objects moving past each other
- one-frame false detections not being reported
- an object surviving two occluded frames with the same ID
- retirement after `max_age`
- line crossing counted once, including a crossing back
- objects that never cross not being counted

## Limits

- **Greedy association.** Hungarian matching or appearance embeddings handle crowds and crossing paths better. Greedy IoU can swap IDs when objects overlap heavily. `mot-evaluation-toolkit` in this portfolio measures that switching.
- **Constant velocity.** A Kalman filter with a proper covariance would handle acceleration and noisy boxes better. An abrupt reversal breaks the prediction, so the object gets a new ID. The line-crossing rule is tested on a trail directly to keep that limit separate from the counting logic.
- **Single camera.** Re-identifying a person across cameras needs an appearance model and a spatial prior. It is not included.
- **No detector.** Throughput and accuracy depend on the detector you plug in.
