# First research session

1. Start `neurophase app`. Welcome explains accepted formats, output location and research scope.
2. In EEG Dataset Laboratory generate synthetic EEG, or inspect and load an authorized EDF/FIF/BrainVision header. Inspect import previews metadata before loading. Downloads occur only when requested.
3. Review channel types, coordinates, annotations and flagged channels in Recording Quality Inspection. Missing montage produces channel-weight plots rather than fabricated scalp geometry.
4. Configure and run preprocessing. Discover and back-fit states. Interactive pages are exploratory whole-recording previews; changed settings take effect when their action button is pressed.
5. For task analysis, configure Event and Trial Laboratory. Inspect annotation meanings and baseline placement; exclusions are deliberate and visible.
6. Save the complete pipeline in Experiment Manager. New experiments use isolated preprocessing and a chronological gap. Background progress reports actual stages. Refresh status; cancel at a stage/batch boundary when needed. Avoid duplicate submissions while a job runs. Repeated completed runs receive distinct IDs for reproducibility.
7. Read Scientific Reports, compare order-one and more complex held-out scores, and retain negative results. Download PDF, CSV, JSON, Markdown and figures from the experiment folder. Local arrays contain EEG and are not anonymized exports.
8. Reopen saved configuration to resume from the source; use numerical reproduction to compare outputs. Old configurations retain legacy preprocessing. Reopening does not pretend intermediate computed state has been restored.
9. Aggregate outcomes within participant before paired comparisons. Missing pairs and multiplicity matter; trials and feature windows are not independent participants.
10. Recover interrupted jobs only after their owner process exits. Explicitly remove selected experiment outputs under retention controls when allowed by your protocol; original sources remain.

Insufficient data is an error to investigate, not a reason to lower thresholds blindly. Examine trial exclusions, clean intervals, selected events, model history and source quality. For short events, continuous predictions may be unavailable; use descriptive trial APIs with an explicit limitation. Never infer individual clinical status.
