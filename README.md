# BubbleScope

BubbleScope is a local research prototype for extracting vapor-plug and liquid-slug
behaviour from fixed-camera two-phase-flow videos. It ships with an OpenCV analysis
engine, annotated-video output, time-series metrics, CSV/JSON export, and a
minimal browser dashboard.

> Important: two short videos are enough to prove the pipeline, but not enough
> to claim a trained or publication-ready deep-learning model. The current
> detector is deliberately presented as a reproducible classical-CV baseline.

## Recommended research approach

### Phase 1 — measurable baseline (implemented)

1. Read video metadata and sample the experiment over time.
2. Calibrate a continuous centreline through the visible left leg, U-bend and
   right leg; explicitly exclude clamps and opaque fittings.
3. Sample only the tube interior and estimate its temporal median intensity.
4. Build a time-versus-tube-position map, fill short temporal gaps, and remove
   one-frame reflection/compression flashes before measuring any bubble.
5. Approximate each region as a tube-confined capsule to measure length, projected
   area, equivalent diameter, aspect ratio, circularity and plug morphology.
6. Associate centreline positions between frames with global distance assignment to estimate
   trajectories, velocity and direction reversals.
7. Export annotated MP4, frame-level CSV, complete JSON and dashboard charts.

The measurements are in pixels and pixels/second unless `mm / px` calibration is
entered. Physical results should never be inferred without a scale reference.

### Phase 2 — build the ground truth

- Sample frames by experiment, operating condition, lighting and flow regime;
  do not randomly split adjacent frames across train and test sets.
- Use **SAM 2** as an annotation accelerator, then have a domain expert correct
  masks and assign event labels (vapor plug, coalescence,
  breakup, occlusion).
- Version masks and metadata with CVAT or Label Studio. Store tube diameter,
  frame rate, fluid, temperature/heat input and camera scale per experiment.
- Keep entire unseen videos as the final test set to prevent temporal leakage.

### Phase 3 — train after the larger dataset arrives

Recommended first model: **YOLO11-seg**, fine-tuned from pretrained weights. It
is fast, straightforward to deploy, and yields instance masks needed for shape
metrics. If boundary accuracy proves more important than speed, compare it with
Mask R-CNN or Mask2Former. SAM 2 should initially remain the annotation tool,
not the only production detector.

To create reviewable labels from a video without drawing every mask manually:

```powershell
python tools\generate_pseudo_labels.py Videos\sample.mp4 artifacts\pseudo_labels\sample --every 15
```

The exporter writes YOLO vapor-plug polygons, 16-bit instance masks, phase masks
(`1=liquid_slug`, `2=vapor_plug`, `255=ignore`) and a confidence-based review
manifest. Pseudo-labels may seed training only after review; the validation and
test sets must remain independently hand-corrected.

Tracking can progress from the current assignment tracker to ByteTrack or BoT-
SORT. For persistent identity through occlusion, evaluate a segmentation-aware
tracker. Flow-regime classification should use mask-derived temporal features or
a small temporal model only after reliable per-frame instances exist.

### Phase 4 — scientific validation

Report segmentation IoU/Dice and boundary F1, object precision/recall, diameter
MAE, velocity MAE, track continuity/IDF1 and event-class F1. Validate against
manual measurements and calibration targets. Bootstrap confidence intervals by
video, not by frame.

## Tech stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| Vision baseline | Python, OpenCV, NumPy, SciPy | preprocessing, segmentation, morphology, geometry, assignment tracking |
| Training roadmap | PyTorch, Ultralytics YOLO11-seg | instance segmentation after expert labels exist |
| Annotation | SAM 2 + CVAT/Label Studio | fast mask creation and expert correction |
| API | FastAPI, Uvicorn | upload, analysis jobs, result serving |
| Frontend | semantic HTML, modern CSS, vanilla JS Canvas | responsive local dashboard without a build step |
| Data | MP4, CSV, JSON | reproducible and portable experiment outputs |
| Later experiment tracking | MLflow or Weights & Biases, DVC | dataset/model lineage and metrics |

## Run locally

```powershell
python -m pip install -r requirements.txt
.\run.ps1
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Choose a supplied sample,
optionally enter calibration, and click **Analyse selected video**.

Generated files are written to `artifacts/results/<job-id>/`:

- `annotated.mp4` — tube-only bubble segments and track IDs
- `metrics.csv` — one row per frame
- `analysis.json` — summary, time series and object detections

## Project structure

```text
app/
  tube_analyzer.py   tube-constrained vision pipeline and tracking
  main.py            FastAPI service
frontend/
  index.html         research dashboard
  styles.css         responsive visual system
  app.js             upload, job polling, charts and exports
tools/
  generate_pseudo_labels.py  reviewable vapor/liquid pseudo-label exporter
  profile_videos.py  metadata/contact-sheet utility
Videos/              supplied source footage
artifacts/            generated profiles and results
```

## Known limitations of the initial samples

- The centreline and clamp exclusions are calibrated to the supplied fixed view;
  a new camera position requires recalibration.
- Persistent time–tube segments describe visually distinct phase regions, but are not
  guaranteed thermodynamic phase boundaries without expert labels.
- Pixel geometry needs expert masks; physical geometry also needs a scale and
  lens calibration.
- Compact versus elongated vapor plug is currently a transparent geometric
  heuristic (elongation and length), not a learned flow-regime label.

