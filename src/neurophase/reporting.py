"""Portable scientific Markdown and labelled Matplotlib figures."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mne
import numpy as np

from neurophase import DISCLAIMER


def figures(directory, result, arrays, info):
    directory = Path(directory)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
    n = min(arrays["signal"].shape[1], int(result["sfreq"] * 5))
    t = np.arange(n) / result["sfreq"]
    for i in range(min(4, len(arrays["signal"]))):
        axes[0, 0].plot(
            t, arrays["signal"][i, :n] * 1e6 + i * 50, lw=0.7, label=result["channels"][i]
        )
    axes[0, 0].set(title="Processed EEG", xlabel="Time (s)", ylabel="Voltage + offset (µV)")
    axes[0, 0].legend(fontsize=7)
    axes[0, 1].step(np.arange(len(arrays["labels"])) / result["sfreq"], arrays["labels"], lw=0.5)
    axes[0, 1].set(
        title="Unsmoothed microstates (−1 = excluded)", xlabel="Time (s)", ylabel="State"
    )
    image = axes[1, 0].imshow(
        result["sequence"]["transition_probability"], vmin=0, vmax=1, cmap="Blues"
    )
    axes[1, 0].set(
        title="Clock-sequence transitions (smoothed estimates)",
        xlabel="Next state",
        ylabel="Previous state",
    )
    fig.colorbar(image, ax=axes[1, 0], label="Probability")
    axes[1, 1].hist(result["surrogate"]["null"], bins=25, color="#387e9d")
    axes[1, 1].axvline(result["surrogate"]["observed_cmi_bits"], color="#bb4d39", label="Observed")
    axes[1, 1].set(
        title="First-order surrogate null",
        xlabel="Conditional mutual information (bits)",
        ylabel="Count",
    )
    axes[1, 1].legend()
    fig.suptitle("SYNTHETIC DATA" if result["synthetic"] else "Exploratory EEG research")
    fig.savefig(directory / "analysis.png", dpi=140)
    plt.close(fig)
    maps = arrays["maps"]
    fig, axes = plt.subplots(1, len(maps), figsize=(3 * len(maps), 3))
    locations = np.array([c["loc"][:3] for c in info["chs"]])
    located = np.isfinite(locations).all() and np.all(np.linalg.norm(locations, axis=1) > 0)
    for i, ax in enumerate(np.atleast_1d(axes)):
        if located:
            mne.viz.plot_topomap(maps[i], info, axes=ax, show=False, cmap="RdBu_r")
        else:
            ax.bar(np.arange(len(maps[i])), maps[i])
            ax.set_xlabel("Channel index (montage missing)")
        ax.set_title(f"State {i} · arbitrary polarity")
    fig.tight_layout()
    fig.savefig(directory / "microstates.png", dpi=140)
    plt.close(fig)


def report_markdown(result):
    s = result["surrogate"]
    rows = "\n".join(
        f"| {r['order']} | {r['log_loss_bits']:.5f} | {r['accuracy']:.3f} | {r['n_targets']} |"
        for r in result["models"]
    )
    continuous = "\n".join(
        f"| {r['order']} | {r['mse_standardized']:.5f} | {r['persistence_mse']:.5f} |"
        for r in result["continuous"]
    )
    return f"""# NEUROPHASE scientific report

{"**SYNTHETIC DATA — no biological inference.**" if result["synthetic"] else "**Exploratory single-recording pilot — no population inference.**"}

{DISCLAIMER}

## Design and provenance
Experiment: {result["experiment_id"]}  
Participant: {result["subject"]} (participant count: 1)  
Condition: {result["condition"]}  
Dataset: {result["provenance"].get("dataset", "synthetic")}  
Input checksums and software versions: metadata.json. Configuration: config.json. Software: {result.get("neurophase", "2.0.0")}. Protocol: {result.get("protocol", "1.0")}. Selection: {result.get("analysis_selection", "whole_recording")}. See config.json for exact event and preprocessing settings.

## Quality and preprocessing
{result["excluded_samples"]} / {result["samples"]} samples excluded by explicit artifact mask or short-segment rule. No transitions span exclusions. All operations and QC warnings are in metadata.json. Channels retained: {len(result["channels"])}; sampling: {result["sfreq"]} Hz. Original inputs were preserved.

## Microstates
K={result["config"]["k"]}; {result["config"]["n_init"]} starts. Training GEV={result["clustering"]["train_gev"]:.5f}; held-out GEV={result["clustering"]["heldout_gev"]:.5f}. Templates fitted to training GFP peaks only. K sensitivity is saved in results.json. Template indices have no canonical anatomical identity. Smoothed and unsmoothed labels are both saved.

![Maps](microstates.png)
![EEG, labels, transitions and null](analysis.png)

## Neural grammar
Sequence mode for inference: **{result["config"]["mode"]}**, unsmoothed. Descriptive dwell times refer to clock mode; edge durations are censored. CMI statistic: I(S[t];S[t−2]|S[t−1]). Observed: {s["observed_cmi_bits"]:.6f} bits. Mean fitted first-order null: {s["null_mean_bits"]:.6f} bits. Excess: {s["effect_bits"]:.6f} bits. Upper-tail Monte Carlo p={s["p_value"]:.6f}, B={s["count"]}. Monte Carlo tail-probability uncertainty: {s["monte_carlo_tail_probability_ci"]}. Null 95% interval: {s["null_interval_95"]}; this is not an effect confidence interval.

This {"rejects" if s["p_value"] <= 0.05 else "does not reject"} the fitted homogeneous first-order null at unadjusted 0.05 for this recording. Population confirmation is **not performed**. Multiplicity must be applied across a study's prespecified family. Parameter estimation and stationarity assumptions make this an approximate parametric bootstrap. Non-geometric dwell times, artifacts and nonstationarity can cause rejection without demonstrating neural memory.

## Held-out prediction
Chronological split with gap, independent histories, identical target samples across orders. No participant-held-out claim.

| History order | Log loss (bits/target) | Accuracy | Targets |
|---|---|---|---|
{rows}

## Continuous cross-check
Window log bandpower, training-only scaling, ridge regression. These squared errors cannot be directly compared numerically with discrete log loss. Features do not represent hidden cortical states.

| History order | Held-out standardized MSE | Persistence MSE |
|---|---|---|
{continuous}

## Sensitivity and limits
K sensitivity and clock/jump/peak information estimates are in results.json. Smoothing is exploratory and never used for the primary p-value. A single subject cannot support a condition difference or generalisability claim. For task recordings, full-run outcomes include rest/task periods; use event segmentation for task-specific conclusions. Conditional inference does not include uncertainty in template discovery. Raw arrays in local arrays.npz contain recording data: do not share them without authorization. PDF, CSV and JSON reports may also contain participant identifiers; review before sharing.
"""
