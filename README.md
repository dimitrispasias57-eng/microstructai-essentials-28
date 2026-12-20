# MicroStructAI Essentials 2.8

A guided research interface with its own deployment and a frozen copy of the MicroStructAI v5.2 analysis code. This repository is independent of the existing apps.

### Changes in 2.8

* In Automatic EMBIO, select **Dark regions + bright gaps** to add single-frame dark masks, counts, coverage, median area and mean equivalent diameter. The two masks are detected independently. The 26–360 pixel area filter depends on acquisition scale. The dark detector corrects local shading before watershed and excludes objects touching the crop edge. Low contrast suppresses measurements. Only native recordings also report temporally matched regions. Dark candidates are descriptive image patterns.
* Mean gap diameter and horizontal ξ have separate diagnostic charts. The CSV and workbook retain the measured value alongside each inclusion decision. Orange points mark measured values left out of the selected summary. Each quality check applies to its own measurement.
* In Cell detection and Aggregates, use gradual shading correction for a broad illumination gradient. The editor displays the original and the processed image together. Recreate masks applies a new setting to the same files and resets edits and approvals. The original, local and experimental brightfield options remain available where applicable.
* Run features28_tests.py for synthetic lighting, dark-mask and score-independence checks.

* Automatic EMBIO and RBCA bright gaps check the proposed mask against the original camera plane. The default cleanup can only trim pixels. Turn it off for screening alone. A separated bright population uses an intensity floor. Otherwise local contrast and neighbouring peaks determine support. The screen also checks small fragments and lines covering most of a row or column.
* A suspect fraction of 12% or more prompts review. Severe cases include an empty supported mask, local contrast below 1.6 grayscale levels, loss over 55% without a distinct bright population, persistent axial streaks or over 20% unsupported pixels in screen-only mode. These experimental settings can reject real broad or faint gaps. They do not validate cell counts, texture or PIV.
* Correlation length ξ follows the original horizontal binary correlation at 1/e. The original candidate requires 3–97% gap coverage, at least ten gaps and a usable crossing. The diagnostic display shows measurable excluded values separately from the accepted curve. Summary selection, sparse morphology, hard mask failures and background failures can exclude measurements. Grayscale half-correlation length uses a different threshold and image.
* Area slope now includes fit R² and occupied bins alongside median gap area, area CV and largest gap share. Tracking reports centroid step and speed without bridging excluded frames. Use the illustrated guide for worked examples.
* Approve all masks marks remaining included masks together. Undo bulk approval clears those marks. Each edit needs renewed approval. The history distinguishes individual, bulk and excluded frames. Identity checks for tracks and alignment checks for mask comparisons still apply. Approval never overrides QC.
* Run guard_tests.py with the app dependencies to check cleanup controls, approvals, exclusions and score retention. Only packaged examples and synthetic inputs are used.

Nine tools offer Basic and Advanced views. Switch to Advanced for extra metrics, distributions, per-frame flags and descriptive Pearson and Spearman correlations. PDF reports, Excel workbooks and CSV tables are generated in memory.

Use **Samples** for worked examples or [download the complete collection](web/Samples.zip). Use **Analyze** to process your own files. The **Guide** explains the terms and quality checks.

| Tool | Input |
| --- | --- |
| Single cell | One centred 96 × 96 grayscale DPC crop or an isolated light or dark cell |
| Image structure | One 8-bit grayscale or RGB image up to one million pixels and 8 MiB |
| Compare masks | One original with a hand-drawn reference or two aligned binary masks up to one million pixels and 8 MiB each |
| Dynamic deformation | One image, 3–100 numbered frames or a constant-rate clip. Bright or dark cell tracking starts near the centre. Centred DPC images and supplied masks are also supported. |
| Camera scale | CSV with at least two stage micrometer measurements per axis. Use the same acquisition settings. |
| Camera settings | Complete positive control and optional negative control. Use numbered PNG frames and compare 2–12 candidates. |
| Response time | 5–200 ordered CSV rows starting at zero seconds with an explicit validity flag. Declare the baseline and event. |
| Image quality | Single 8-bit image for exposure and contrast screening. |
| RBC aggregation | A still image, 2–200 ordered images or constant-rate MP4, MOV or AVI, 2–200 frames, up to 32 MiB and 16 million decoded channel pixels |

Uploads go to the server for analysis. Only use authorised, de-identified research files. The app does not intentionally archive uploaded files. Download results before leaving. Visual review is required for new single-cell and structure measurements. Worked examples retain the 2.1 baseline. Editor examples run live on the new interface. Scores can be withheld when quality checks fail. This software is for research and teaching only.

## Samples and attribution

The eight cell images are original-scale grayscale crops with renamed files from [Shrestha et al., erythroSight (2024), FRDR](https://doi.org/10.20383/103.0916), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The other images and recording are synthetic. See the [sample guide](web/Samples/Read%20me.txt) for details.

## Interpretation and checks

White shows the selected mask. RBCA offers central gap analysis and full-field cell detection. Cell detection reports connected regions. Touching cells may merge, and edge fragments can inflate counts. Within-recording indices are exploratory. Quality exclusions remain missing. Shape change alone cannot establish mechanical stiffness. The synthetic timing curve has an event at 5 s and an event-relative half-time of 12.5 s. Correlations reuse frames and may share inputs. They do not establish independent effects. A negative-control false positive blocks the research preset. Test presets on independent recordings and never transfer synthetic settings to a real camera.

## Editing and tracking

Use the brush or eraser on the orange outline. Apply the sensitivity slider to grow or shrink the mask by a selected number of pixel steps. Approve individually or in bulk, then enter your reviewer code. The workbook and mask ZIP include review history. Edits to gap masks switch that entire run to geometry, withholding automated scores and timing. Calibration tools retain independent controls.

The light and dark detectors use a smoothed brightness threshold and a minimum area of 16 pixels (40 in Image structure). The tracker chooses the component nearest the centre, then uses predicted position and area. It warns on ambiguous or missing matches. Manual corrections apply per frame. Exclude uncertain identities to leave gaps. Inputs for analysis should be at most one megapixel per image and 16 million channel pixels per recording. A single cell mask supports up to 200,000 selected pixels.

Run `python checks.py`, `python image_tests.py` and `python studio_tests.py` for offline acceptance. All teachable files are supplied in the sample ZIP.

## RBCA in Essentials 2.8

Choose Aggregates only when individual cells are visible. Enter a representative isolated-cell diameter from the same unscaled field. Otsu thresholding separates the foreground. Distance peaks seed [marker-based watershed](https://scikit-image.org/docs/stable/auto_examples/segmentation/plot_watershed.html) within each connected region. The original component defines contact. Each accepted group of two or more contributes to the count and size statistics. Counts do not establish physical binding. Repeated frames are not independent samples.

The exploratory filters omit border groups and groups containing a fragment outside 0.30–1.80 times nominal cell area. More than 62% foreground or more than 28% unresolved foreground area withholds counts. These thresholds have no clinical validation. The editor previews the first split and recomputes labels after changes. Download the workbook or mask ZIP for individual objects.

Gap analysis supports the original processed grayscale and legacy raw crop. Aggregate analysis adds a local illumination correction. Use Field texture on unresolved dense fields. It reports contrast and spatial correlation in pixels without producing cell counts. Browser compaction for 640 × 480 PNGs converts the central 70% of each dimension to grayscale before sending the crops to Streamlit. Only upload authorized, de-identified material.

Run `python aggregate_tests.py` for the extra acceptance suite. The Groups fixture contains nine synthetic discs sampled at 2 fps.

## Scores and correlations

Open Scores directly or from a completed report. Choose a matching set of still CSVs, one time series or white-on-black PNG masks. The viewer processes these imports in the browser. Use All measures to expand beyond the default report selection. Pearson and Spearman use pairwise available values, average ranks for ties, at least three eligible observations and nonconstant measurements. Withheld frames stay excluded. The optional Pass-only setting filters review rows. Teal is positive, orange negative and grey unavailable. Strength is encoded by saturation. Repeated observations, trends and shared formulas can exaggerate correlations.

Automatic EMBIO and automatic bright gaps use an inclusive 12-bin area histogram with stable integer boundaries for the slope used by PTI and the structural term. AggIndex uses 50% GapScore, 30% PTI and 20% internal structure. Available standalone scores are preserved. GapScore is required and missing PTI or structure can contribute a neutral 50. SASI is separate. Reprocess older recordings before comparing results. Manual gap edits still yield geometry only.

The practice package includes 25 worked reports, 13 Scores examples and 135 files in the download. Additional masks and example CSVs are in the Scores folder of the ZIP. Any synthetic review code belongs to a software fixture.

## Deployment

Streamlit Community Cloud uses the main branch and app.py. Use Python 3.13 and the pinned dependencies in requirements.txt. The app verifies the scientific files against VENDOR_MANIFEST.json on startup.

### Brightfield and motion

[Brightfield rims](REDTELL.md) is optional for outlined cells. For contact counts inspect every bridge. Proximity expands each mask by one or two cross-shaped steps for grouping only and leaves measured areas unchanged.

Under **Explore aggregation → PIV · Motion**, use 2–200 ordered images with a known frame rate or a short constant-rate video. An independent FFT implementation compares 50% overlapping windows using normalized, tapered cross-correlation with parabolic peak refinement. See the [PIV principles](https://openpiv.readthedocs.io/en/stable/src/piv_basics.html). Reject weak and ambiguous peaks, shifts beyond the search limit and low-contrast windows. No rejected displacements are replaced. Results describe apparent pattern motion in the image. Camera drift, changing structure, static artifacts and low acquisition rates can dominate. No independently measured flow reference has been established. Try Motion.mp4 at its native frame rate. The expected speed is 7.21 px/s.

Run flow_tests.py, aggregate_tests.py, studio_tests.py, image_tests.py and checks.py separately with the pinned dependencies.

### Automatic EMBIO

Use consecutive numbered images at the recorded rate (1 fps preset) or one constant-rate clip. The browser prepares a central 448 × 336 grayscale crop of standard 640 × 480 PNGs before upload. For other supported files the server takes the same 70% centre crop. Use native 640 × 480 frames for the additional dense-region analysis. Automatic gap masks are unreviewed. Use the separate Gap analysis tool for manual editing. The gap score uses the original quality controls plus a background screen across the recording. The gap outlines, area and count are descriptive even if scores are withheld. Texture is measured on the grayscale crop and apparent motion uses processed frames. A motion value describes the forward pair from each frame. See the midpoint column for exact timing. Each correlation pairs observations on the same row. The practice sequence demonstrates coverage and motion even when normalized scores fail quality checks.

The evidence ZIP contains binary gap masks and per-window PIV vectors. Use combined_tests.py to compare the combined report with the separate tools on the synthetic clip. Only use authorized de-identified recordings.

### Filtering narrow connections

Gentle (automatically selected for Brightfield rims) uses an interior distance threshold of 10% of cell diameter. Strong uses 18%. A watershed separates substantial interiors across thin links without growing the foreground. Restore the unfiltered mask to undo automatic cuts before review. Synthetic Bridges.png has two thin false links and two broad contacts. Results from the RedTell geometric contact screen are in [the benchmark notes](REDTELL.md).

### Essentials 2.8 · Dense regions and calibration

Choose Automatic EMBIO and try Dense.mp4 at 1 fps. Upload de-identified material only. This app processes one recording at a time. Full-resolution standard PNGs use the browser crop. The dense analysis requires native 640 × 480 with the centre 70% crop. The original measurements remain available at other supported resolutions.

* The automatic region detector corrects illumination and uses marker watershed at three thresholds. Complete 26–360 pixel dark regions must match a similar-sized neighbour within 3.5 pixels, using the median PIV displacement for alignment where available. Weak contrast, poor repeatability, chance matches and large threshold variation can suppress a count. Inspect the marked field and compare the unmarked centre patch. Manual check CSVs are separate and do not alter automatic estimates. Persistent regions may split or merge real aggregates and do not identify cells or adhesion.
* Motion stays in px/s by default. Optional provisional X uses an unverified nominal 2,000 µm width and a 597 px transverse span. It estimates signed horizontal motion only. Do not use the provisional scale for vertical motion, physical speed, area or other optics.
* For measured scales enter X and Y separately or use two independent ruler spans per axis at the same acquisition settings. The ruler stays local and coordinates and distances are sent with the analysis. Repeat differences above 5% or alignment errors above 2% are rejected. Practice-grid.png is for software testing only. An independent translation at known speed is required for physical validation. Camera drift and changes in structure can bias apparent motion.
* Dense.mp4 is synthetic texture moving +3 pixels horizontally and +1 vertically each second. It contains no biological cells. The practice ruler has 50 pixels per simulated 25 µm. For each axis measure two different four-square spans with distance set to 100 µm. Test via the Try dense regions button. The smaller practice clip always uses pixel units.

Run python dense_tests.py for native-resolution motion and scale checks. All computations and hosting use the same free stack as the previous independent application.
