# Bubble segmentation annotation guide

## What to label

Use **instance segmentation masks**, not only bounding boxes. Every visible
vapour plug gets its own mask and instance ID.

Core annotation class:

1. `vapor_plug` — any compact, deformed or elongated vapour region. Record a
   morphology attribute such as `compact` or `elongated`; do not call an
   elongated vapour plug a liquid slug.

Inside the valid tube mask, derive `liquid_slug` as the complement of all
`vapor_plug` masks. Outside-tube pixels and fully hidden tube sections are
`ignore`. This matches the two-phase interpretation used in this project and
avoids manually drawing the liquid background in every frame.

Optional event attributes should be recorded separately rather than made into
mask classes: `coalescing`, `breaking`, `partly_occluded`, `uncertain`.

Do not label glass reflections, tube walls, clamps, wires or background objects.
Where a clamp fully hides the tube, mark an ignore region instead of guessing the
bubble boundary. Partly visible plugs may be labelled with an `occluded`
attribute, following one consistent rule across the dataset.

## How many images

- **200–300 masks:** annotation and pipeline pilot; not a final accuracy claim.
- **800–1,500 representative frames:** useful first trained segmentation model.
- **3,000+ diverse frames:** a stronger target once the professor provides the
  larger experiment set.

Diversity matters more than consecutive frames. Sample different experiments,
operating conditions, lighting, tube locations, bubble sizes, velocities, flow
regimes and difficult reflection cases. Use SAM 2 to propose masks, but require a
human to correct every mask before it becomes ground truth. The included
`tools/generate_pseudo_labels.py` script can create the first proposals and a
review manifest; high-confidence proposals are still pseudo-labels until they
pass review.

## Dataset split

Split by complete source video or experiment, never randomly by adjacent frame:

- 70% training videos
- 15% validation videos
- 15% completely unseen test videos

This prevents temporal leakage, where nearly identical neighboring frames appear
in both training and test data and produce misleadingly high accuracy.

## Recommended model sequence

1. Annotate in CVAT or Label Studio, optionally using SAM 2 assistance.
2. Fine-tune YOLO11-seg as the fast instance-segmentation baseline.
3. Compare with Mask R-CNN/Mask2Former if boundary quality is insufficient.
4. Track accepted masks with ByteTrack/BoT-SORT or a mask-aware tracker.
5. Compute physical features only from validated masks and calibrated pixels.
6. Use active learning: label the frames where the model is least confident or
   disagrees most with the current OpenCV baseline.

## Metrics required before claiming accuracy

- Mask mAP50–95 and Dice/IoU
- Boundary F1 score
- Object precision, recall and missed-bubble rate
- Vapor-plug-count mean absolute error per frame
- Diameter/area/length error against manual measurements
- Velocity error and tracking IDF1
- Separate scores for small bubbles, slugs, bends, reflections and occlusions

There is no meaningful single “perfect accuracy” number. Define acceptance
thresholds with the professor for the measurements that the research conclusion
actually depends on.
