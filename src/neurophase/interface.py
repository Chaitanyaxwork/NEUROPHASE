"""Python-only Streamlit workstation; analytical functionality lives in modules."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import mne
import numpy as np
import pandas as pd
import streamlit as st

from neurophase import DISCLAIMER, __version__
from neurophase.config import Config, Preprocessing
from neurophase.continuous import autocorrelation, benchmark, features
from neurophase.data import (
    acquire,
    discover_local,
    discover_remote,
    inspect_recording,
    load_recording,
    synthetic,
)
from neurophase.experiments import Registry, compare_experiments, reproduce
from neurophase.jobs import delete_experiment, recover, submit
from neurophase.microstates import backfit, cluster, peaks, selection
from neurophase.preprocessing import intervals, preprocess
from neurophase.statistics import adjust, compare_participants
from neurophase.surrogates import surrogate_test
from neurophase.syntax import compare_orders, information, segments_from_labels, sequence_statistics

PAGES = [
    "Welcome and Research Overview",
    "EEG Dataset Laboratory",
    "Recording Quality Inspection",
    "Signal Preprocessing Laboratory",
    "Microstate Discovery",
    "Neural-State Sequence Explorer",
    "Markov and Higher-Order Analysis",
    "Surrogate Testing Laboratory",
    "Continuous EEG Analysis",
    "Participant and Condition Comparison",
    "Experiment Manager",
    "Scientific Reports",
    "Settings and Documentation",
    "Event and Trial Laboratory",
]


def clear_analysis():
    for key in (
        "processed",
        "clean",
        "operations",
        "fit",
        "labels",
        "smoothed",
        "peaks",
        "surrogate",
        "preprocessing",
        "event_settings",
    ):
        st.session_state.pop(key, None)


def require(name, message):
    if name not in st.session_state:
        st.info(message)
        st.stop()
    return st.session_state[name]


def show_topomaps(maps, info):
    locations = np.array([c["loc"][:3] for c in info["chs"]])
    if not np.isfinite(locations).all() or np.any(np.linalg.norm(locations, axis=1) == 0):
        st.warning("Montage missing. Showing channel weights without invented scalp locations.")
        st.dataframe(pd.DataFrame(maps.T, index=info.ch_names))
        return
    fig, axes = plt.subplots(1, len(maps), figsize=(3 * len(maps), 3))
    for i, ax in enumerate(np.atleast_1d(axes)):
        mne.viz.plot_topomap(maps[i], info, axes=ax, show=False, cmap="RdBu_r")
        ax.set_title(f"State {i}")
    st.pyplot(fig)
    plt.close(fig)


def main():
    st.set_page_config(page_title="NEUROPHASE · Research Laboratory", page_icon="🧠", layout="wide")
    st.sidebar.title("NEUROPHASE")
    st.sidebar.caption(f"Temporal dynamics laboratory · {__version__}")
    page = st.sidebar.radio("Workspace", PAGES)
    st.sidebar.caption("Local analysis · CPU · No account required")
    st.sidebar.caption("Import → inspect → preprocess → discover → test → save → report")
    root = st.sidebar.text_input("Experiment storage", "results")
    seed = int(st.sidebar.number_input("Random seed", min_value=0, value=2026))
    if st.session_state.get("source") == "synthetic":
        st.warning("SYNTHETIC DATA — demonstration and validation only")
    elif "source" in st.session_state:
        st.caption(f"Recording: {Path(st.session_state.source).name}")
    st.title(page)
    if page in PAGES[3:9]:
        st.caption(
            "Interactive whole-recording preview. For isolated preprocessing and event-aware held-out evaluation, save a complete experiment. Preview parameter changes take effect only when you run that stage."
        )
    try:
        if page == PAGES[0]:
            st.subheader("Investigate the temporal organisation of EEG")
            st.write(
                "Discover recurring spatial patterns, test state-history dependencies against a first-order null, and compare them with continuous EEG dynamics."
            )
            st.info(DISCLAIMER)
            a, b, c = st.columns(3)
            a.metric("01 · Import", "EDF / FIF / VHDR")
            b.metric("02 · Investigate", "States & dynamics")
            c.metric("03 · Reproduce", "PDF / CSV / JSON")
            st.caption(
                f"Your results stay on this computer in: {root}. No upload or account is required."
            )
            st.success(
                "First session: open EEG Dataset Laboratory, generate synthetic EEG, then follow the numbered workflow below. Save a complete experiment in Experiment Manager; export from Scientific Reports."
            )
            st.markdown(
                "1. Load an explicitly synthetic or local recording.\n2. Inspect quality and configure preprocessing.\n3. Discover states, inspect sequences and test temporal models.\n4. Save an immutable experiment and reproduce its results."
            )
            st.write(
                "The primary hypothesis is a question, not a promised result. Rejection may reflect nonstationarity or dwell-time structure as well as higher-order dependence."
            )
        elif page == PAGES[1]:
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Local recordings")
                path = st.text_input("EDF, FIF or BrainVision header path")
                st.caption(
                    "1. Choose a local file. 2. Inspect its channel, sampling and annotation summary. 3. Load it, then review quality before preprocessing. BrainVision companion files must share the header folder."
                )
                if st.button("Inspect import", disabled=not path):
                    _, candidate = load_recording(path)
                    st.json(candidate)
                if st.button("Load recording", disabled=not path):
                    raw, meta = load_recording(path)
                    clear_analysis()
                    st.session_state.update(
                        raw=raw, source=str(Path(path).resolve()), metadata=meta
                    )
                    st.rerun()
                directory = st.text_input("Folder to inspect")
                if st.button("Discover local files", disabled=not directory):
                    st.dataframe(discover_local(directory))
            with col2:
                st.subheader("Synthetic laboratory")
                seconds = st.number_input("Duration (seconds)", 10, 300, 40)
                if st.button("Generate synthetic EEG", type="primary"):
                    raw, _, _ = synthetic(seed, seconds)
                    clear_analysis()
                    st.session_state.update(
                        raw=raw,
                        source="synthetic",
                        synthetic_seconds=seconds,
                        source_seed=seed,
                        metadata={"synthetic": True},
                    )
                    st.rerun()
            with st.expander("Deliberate PhysioNet acquisition"):
                st.caption(
                    "Downloads only after clicking. Dataset v1.0.0 · DOI 10.13026/C28G6P · ODC Attribution 1.0."
                )
                if st.button("Inspect remote subject inventory"):
                    st.json(discover_remote())
                subject = st.text_input("Dataset subject", "S001")
                runs = st.multiselect("Run identifiers", list(range(1, 15)), [1])
                destination = st.text_input("Dataset download folder", "datasets")
                if st.button("Download selected recordings", disabled=not runs):
                    st.write(acquire(subject, runs, destination))
        elif page == PAGES[2]:
            raw = require("raw", "Load a recording in EEG Dataset Laboratory.")
            quality = inspect_recording(raw)
            a, b, c = st.columns(3)
            a.metric("Channels", len(raw.ch_names))
            b.metric("Sampling frequency", f"{raw.info['sfreq']:g} Hz")
            c.metric("Duration", f"{quality['duration_s']:.1f} s")
            for warning in quality["warnings"]:
                st.warning(warning)
            st.dataframe(pd.DataFrame({"channel": quality["channels"], "type": quality["types"]}))
            st.dataframe(quality["annotations"])
            st.json(st.session_state.metadata)
            channels = st.multiselect("Waveform channels", raw.ch_names, raw.ch_names[:3])
            if channels:
                x = raw.get_data(picks=channels)[:, : round(5 * raw.info["sfreq"])] * 1e6
                st.line_chart(
                    pd.DataFrame(
                        x.T, columns=channels, index=np.arange(x.shape[1]) / raw.info["sfreq"]
                    )
                )
                st.caption("First five seconds · time in seconds · amplitude in µV")
        elif page == PAGES[3]:
            raw = require("raw", "Load a recording first.")
            c1, c2, c3 = st.columns(3)
            low = c1.number_input("High-pass (Hz)", 0.1, 40.0, 1.0)
            high = c2.number_input("Low-pass (Hz)", 1.0, 150.0, 40.0)
            resample = c3.number_input(
                "Target sampling rate (Hz)", 20.0, 1000.0, float(raw.info["sfreq"])
            )
            notch = st.multiselect("Notch frequencies (Hz)", [50.0, 60.0, 100.0, 120.0])
            reference = st.selectbox("Reference", ["average", "original"])
            channels = st.multiselect(
                "Retain EEG channels",
                raw.ch_names,
                [
                    n
                    for n, t in zip(raw.ch_names, raw.get_channel_types(), strict=True)
                    if t == "eeg"
                ],
            )
            threshold = st.number_input("Artifact amplitude threshold (µV)", 10.0, 1000.0, 200.0)
            pad = st.number_input("Artifact padding (seconds)", 0.0, 5.0, 1.0)
            with st.expander("Optional ICA — explicit component selection"):
                st.caption(
                    "No automatic component removal. Inspect component meaning independently; selection is recorded."
                )
                components = st.number_input("ICA component count (0 = rank)", 0, 128, 0)
                excluded = st.text_input("ICA components to remove, comma-separated", "")
            if st.button("Apply preprocessing", type="primary"):
                config = Preprocessing(
                    low=low,
                    high=high,
                    resample=resample,
                    notch=notch,
                    reference=reference,
                    channels=channels,
                    artifact_uv=threshold,
                    artifact_pad_s=pad,
                    ica_components=int(components) or None,
                    ica_exclude=[int(v.strip()) for v in excluded.split(",") if v.strip()],
                )
                out, clean, operations = preprocess(raw, config, seed)
                clear_analysis()
                st.session_state.update(
                    processed=out, clean=clean, operations=operations, preprocessing=config
                )
            if "processed" in st.session_state:
                out = st.session_state.processed
                st.metric("Excluded samples", int((~st.session_state.clean).sum()))
                channel = st.selectbox("Compare channel", out.ch_names)
                a, b = st.columns(2)
                for col, signal, name in ((a, raw, "Raw"), (b, out, "Processed")):
                    x = signal.get_data(picks=[channel])[0, : round(5 * signal.info["sfreq"])] * 1e6
                    col.line_chart(
                        pd.DataFrame({name: x}, index=np.arange(len(x)) / signal.info["sfreq"])
                    )
                st.json(st.session_state.operations)
        elif page == PAGES[4]:
            raw = require("processed", "Apply preprocessing first.")
            k = st.slider("Number of states K", 2, 8, 4)
            starts = st.number_input("Random initializations", 2, 100, 10)
            duration = st.slider("Exploratory minimum duration (ms)", 0, 100, 0)
            if st.button("Discover and back-fit states", type="primary"):
                st.session_state.pop("surrogate", None)
                x, clean = raw.get_data(), st.session_state.clean
                split = int(0.6 * len(clean))
                train = clean.copy()
                train[split:] = False
                p = peaks(x, raw.info["sfreq"], clean=train, max_peaks=4000, seed=seed)
                fit = cluster(x[:, p], k, int(starts), seed)
                all_peaks = peaks(x, raw.info["sfreq"], clean=clean)
                labels, smoothed = backfit(
                    fit.maps, x, clean, max(1, round(duration * raw.info["sfreq"] / 1000))
                )
                st.session_state.update(
                    fit=fit,
                    labels=labels,
                    smoothed=smoothed,
                    peaks=all_peaks,
                    k=k,
                    n_init=int(starts),
                    smooth_ms=duration,
                )
            if "fit" in st.session_state:
                fit = st.session_state.fit
                show_topomaps(fit.maps, raw.info)
                st.metric("Training GFP-peak GEV", f"{fit.gev:.3f}")
                st.dataframe({"start_GEV": fit.start_gev, "matched_stability": fit.stability})
                st.caption(
                    "Training uses the first 60%. State numbers are arbitrary; no canonical labels assigned."
                )
                if st.button("Evaluate K=3–6 sensitivity"):
                    x = raw.get_data()
                    split = int(x.shape[1] * 0.6)
                    train, test = st.session_state.clean.copy(), st.session_state.clean.copy()
                    train[split:] = False
                    test[: split + round(raw.info["sfreq"])] = False
                    p = peaks(x, raw.info["sfreq"], clean=train)
                    q = peaks(x, raw.info["sfreq"], clean=test)
                    st.dataframe(selection(x[:, p], x[:, q], n_init=int(starts), seed=seed))
        elif page == PAGES[5]:
            labels = require("labels", "Discover microstates first.")
            raw = st.session_state.processed
            st.line_chart(
                pd.DataFrame(
                    {"unsmoothed": labels, "smoothed": st.session_state.smoothed},
                    index=np.arange(len(labels)) / raw.info["sfreq"],
                )
            )
            st.caption("Seconds on x-axis; −1 means excluded. Smoothed labels are exploratory.")
            stats = sequence_statistics(
                segments_from_labels(labels), st.session_state.k, raw.info["sfreq"]
            )
            st.dataframe(
                pd.DataFrame(
                    {
                        "occupancy": stats["occupancy"],
                        "mean_dwell_s": stats["mean_dwell_s"],
                        "occurrence_per_s": stats["occurrence_per_s"],
                    }
                )
            )
            st.dataframe(stats["transition_probability"])
            mode = st.selectbox("Sequence representation", ["jump", "clock", "peak"])
            seg = segments_from_labels(labels, mode, st.session_state.peaks)
            st.json(information(seg, 2))
            st.download_button(
                "Download labels",
                json.dumps(
                    {"unsmoothed": labels.tolist(), "smoothed": st.session_state.smoothed.tolist()}
                ),
                "labels.json",
                "application/json",
            )
        elif page == PAGES[6]:
            labels = require("labels", "Discover microstates first.")
            mode = st.selectbox("Sequence mode", ["jump", "clock", "peak"])
            order = st.slider("Maximum model order", 1, 6, 4)
            alpha = st.number_input("Additive regularization", 0.01, 10.0, 0.5)
            if st.button("Evaluate held-out models"):
                split = int(len(labels) * 0.6)
                train, test = labels.copy(), labels.copy()
                train[split:] = -1
                test[: split + round(st.session_state.processed.info["sfreq"])] = -1
                rows = compare_orders(
                    segments_from_labels(train, mode, st.session_state.peaks),
                    segments_from_labels(test, mode, st.session_state.peaks),
                    st.session_state.k,
                    order,
                    alpha,
                )
                st.dataframe(rows)
                st.bar_chart(pd.DataFrame(rows).set_index("order")[["log_loss_bits"]])
                st.caption(
                    "Within-recording chronological holdout. Templates and model use training data; no participant generalisation claim."
                )
        elif page == PAGES[7]:
            labels = require("labels", "Discover microstates first.")
            mode = st.selectbox("Sequence mode", ["jump", "clock", "peak"])
            count = st.number_input("Surrogates", 19, 10000, 1000)
            method = st.selectbox("Null model", ["markov", "shuffle"])
            if method == "shuffle":
                st.warning(
                    "Demonstration only: shuffling destroys first-order structure and is unsuitable as the primary higher-order null."
                )
            if st.button("Run surrogate test", type="primary"):
                seg = segments_from_labels(labels, mode, st.session_state.peaks)
                st.session_state.surrogate = surrogate_test(
                    seg, st.session_state.k, int(count), seed, method, mode == "jump"
                )
            if "surrogate" in st.session_state:
                result = st.session_state.surrogate
                fig, ax = plt.subplots()
                ax.hist(result["null"], bins=25)
                ax.axvline(result["observed_cmi_bits"], color="red", label="Observed")
                ax.set(xlabel="Conditional mutual information (bits)", ylabel="Count")
                ax.legend()
                st.pyplot(fig)
                plt.close(fig)
                st.json({k: v for k, v in result.items() if k != "null"})
        elif page == PAGES[8]:
            raw = require("processed", "Apply preprocessing first.")
            window = st.slider("Feature window (seconds)", 0.25, 2.0, 0.5, 0.25)
            order = st.slider("Higher history order", 2, 6, 3)
            if st.button("Evaluate continuous EEG"):
                x = raw.get_data()
                split = int(x.shape[1] * 0.6)
                train, test = st.session_state.clean.copy(), st.session_state.clean.copy()
                train[split:] = False
                test[: split + round(raw.info["sfreq"])] = False
                groups = []
                for mask in (train, test):
                    groups.append(
                        [
                            features(x[:, a:b], raw.info["sfreq"], window, window)[0]
                            for a, b in intervals(mask)
                            if (b - a) / raw.info["sfreq"] >= (order + 2) * window
                        ]
                    )
                st.dataframe(benchmark(groups[0], groups[1], (1, order)))
                st.line_chart(pd.DataFrame(autocorrelation(groups[1][0])))
                st.caption(
                    "Held-out feature autocorrelations by lag and channel-band. Linear prediction of log bandpower; not latent cortical states."
                )
        elif page == PAGES[9]:
            st.write(
                "One outcome per subject and condition. Repeated recordings are averaged within participants. Compare only commensurate configurations and aligned templates for state-specific outcomes."
            )
            uploaded = st.file_uploader(
                "Participant outcomes CSV: subject, condition, value", type=["csv"]
            )
            if uploaded:
                frame = pd.read_csv(uploaded)
                st.dataframe(frame)
                conditions = sorted(frame.condition.unique())
                a = st.selectbox("Condition A", conditions)
                b = st.selectbox("Condition B", conditions, index=min(1, len(conditions) - 1))
                if st.button("Run paired comparison"):
                    if a == b:
                        raise ValueError("Select different conditions")
                    st.json(compare_participants(frame, a, b, seed=seed))
            family = st.text_input("P-value family for correction (comma-separated)")
            correction = st.selectbox("Multiplicity correction", ["holm", "fdr_bh"])
            if st.button("Correct p-values", disabled=not family):
                st.write(adjust([float(v) for v in family.split(",")], correction))
        elif page == PAGES[10]:
            st.write(
                "Saved experiments execute the complete pipeline from source and configuration, with a fresh identifier every time."
            )
            config_file = st.file_uploader("Experiment YAML or JSON", type=["yaml", "yml", "json"])
            count = st.number_input("Saved experiment surrogates", 19, 10000, 1000)
            if st.button(
                "Save complete experiment",
                disabled="source" not in st.session_state and config_file is None,
            ):
                if config_file:
                    import yaml

                    experiment_config = Config.from_dict(yaml.safe_load(config_file.getvalue()))
                else:
                    experiment_config = Config(
                        source=st.session_state.source,
                        seed=st.session_state.get("source_seed", seed),
                        **st.session_state.get("event_settings", {}),
                        k=st.session_state.get("k", 4),
                        n_init=st.session_state.get("n_init", 10),
                        surrogates=int(count),
                        synthetic_seconds=st.session_state.get("synthetic_seconds", 40),
                        smooth_ms=st.session_state.get("smooth_ms", 0),
                        preprocessing=st.session_state.get("preprocessing", Preprocessing()),
                    )
                if st.session_state.get("job") and not st.session_state.job.future.done():
                    st.warning(
                        "An experiment is already running. Wait or cancel before submitting another."
                    )
                else:
                    st.session_state.job = submit(experiment_config, root)
            if st.session_state.get("job"):
                job = st.session_state.job
                st.progress(job.fraction, text=job.stage)
                if not job.future.done():
                    st.caption(
                        "Computation continues while you navigate. Refresh status to view stage progress. Cancellation takes effect at the next stage or surrogate batch."
                    )
                    if st.button("Cancel active experiment"):
                        job.cancel.set()
                    st.button("Refresh job status")
                else:
                    try:
                        identifier, _ = job.future.result()
                        st.success(f"Saved experiment {identifier}")
                    except Exception as exc:
                        st.error(
                            f"Experiment did not complete: {exc}. Review configuration and retry; the failure record is saved."
                        )
            if st.button("Recover interrupted experiments"):
                st.write(recover(root))
            registry = Registry(root)
            rows = registry.list()
            st.dataframe(rows)
            ids = [r["id"] for r in rows if r["status"] == "complete"]
            chosen = st.multiselect("Experiments to compare", ids)
            if chosen:
                st.dataframe(compare_experiments(chosen, root))
            if rows:
                retention_id = st.selectbox(
                    "Retention: experiment to remove", [r["id"] for r in rows]
                )
                confirmed = st.checkbox(
                    "Permanently remove this experiment and its derived outputs; original source files are retained"
                )
                if st.button("Delete selected experiment", disabled=not confirmed):
                    delete_experiment(root, retention_id)
                    st.rerun()
            if ids:
                identifier = st.selectbox("Reproduce or export configuration", ids)
                st.download_button(
                    "Export configuration",
                    (registry.path(identifier) / "config.json").read_text(),
                    "config.json",
                )
                if st.button("Reopen saved configuration"):
                    saved = registry.config(identifier)
                    raw, meta = (
                        (synthetic(saved.seed, saved.synthetic_seconds)[0], {"synthetic": True})
                        if saved.source == "synthetic"
                        else load_recording(saved.source)
                    )
                    clear_analysis()
                    st.session_state.update(
                        raw=raw,
                        source=saved.source,
                        source_seed=saved.seed,
                        metadata=meta,
                        preprocessing=saved.preprocessing,
                        k=saved.k,
                        n_init=saved.n_init,
                        synthetic_seconds=saved.synthetic_seconds,
                        event_settings={
                            k: saved.to_dict()[k]
                            for k in ("events", "event_pre_s", "event_post_s", "baseline")
                        },
                    )
                    st.success(
                        "Source and saved configuration reopened. Saved outputs remain immutable; preprocessing and discovery must be rerun to make a new analysis."
                    )
                if st.button("Re-run and verify numerical equality"):
                    new_id, equal = reproduce(identifier, root)
                    st.write({"new_id": new_id, "numeric_results_equal": equal})
        elif page == PAGES[11]:
            registry = Registry(root)
            ids = [r["id"] for r in registry.list() if r["status"] == "complete"]
            if not ids:
                st.info("Save an experiment to generate its scientific report.")
            else:
                identifier = st.selectbox("Report", ids)
                folder = registry.path(identifier)
                report = (folder / "report.md").read_text()
                st.markdown(
                    report.replace("![Maps](microstates.png)", "").replace(
                        "![EEG, labels, transitions and null](analysis.png)", ""
                    )
                )
                st.image(str(folder / "microstates.png"))
                st.image(str(folder / "analysis.png"))
                st.download_button("Download report", report, "report.md", "text/markdown")
                for filename in (
                    "report.pdf",
                    "models.csv",
                    "continuous.csv",
                    "trials.csv",
                    "config.json",
                    "metadata.json",
                ):
                    if (folder / filename).exists():
                        st.download_button(
                            "Download " + filename, (folder / filename).read_bytes(), filename
                        )
                st.download_button(
                    "Download numerical results",
                    (folder / "results.json").read_text(),
                    "results.json",
                    "application/json",
                )
        elif page == PAGES[13]:
            raw = require("raw", "Import a recording with annotations first.")
            st.write(
                "Select annotation codes for the next saved experiment. Each accepted event remains an independent segment. Whole-recording analysis remains available by clearing the selection."
            )
            st.dataframe(inspect_recording(raw)["annotations"])
            current = st.session_state.get("event_settings", {})
            selected = st.multiselect(
                "Event codes", ["T0", "T1", "T2", "SYNTHETIC"], current.get("events", [])
            )
            pre = st.number_input(
                "Pre-event window (seconds)", 0.0, 30.0, float(current.get("event_pre_s", 0.0))
            )
            post = st.number_input(
                "Post-event window (seconds)", 0.0, 30.0, float(current.get("event_post_s", 0.0))
            )
            use_baseline = st.checkbox(
                "Subtract a pre-event baseline", bool(current.get("baseline"))
            )
            start = st.number_input("Baseline start relative to onset (seconds)", -30.0, 0.0, -1.0)
            stop = st.number_input("Baseline stop relative to onset (seconds)", -30.0, 0.0, 0.0)
            if st.button("Apply event selection"):
                settings = dict(
                    events=selected,
                    event_pre_s=pre,
                    event_post_s=post,
                    baseline=[start, stop] if use_baseline else [],
                )
                Config.from_dict(settings).validate()
                st.session_state.event_settings = settings
                st.success(
                    "Selection saved for Experiment Manager. Trial exclusions and results appear in its reports."
                )
            st.warning(
                "Windows crossing recording or train/test boundaries, overlapping accepted trials, and contaminated epochs are excluded. Short accepted trials may not support continuous lag models. Pre/post windows may contain another condition; inspect annotations. Trials are not participants."
            )
            st.json(st.session_state.get("event_settings", {}))
        else:
            st.info(DISCLAIMER)
            st.write(
                "Use Streamlit Settings → Theme to choose light or dark mode. All analytical work runs locally. Network access occurs only during deliberate acquisition."
            )
            st.json(Config().to_dict())
            docs = Path(__file__).resolve().parents[2] / "docs"
            if docs.is_dir():
                document_name = st.selectbox(
                    "Documentation", sorted(p.name for p in docs.glob("*.md"))
                )
                if document_name:
                    st.markdown((docs / document_name).read_text())
            st.write("CLI: neurophase --help · neurophase validate · neurophase app")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        st.error(str(exc))


if __name__ == "__main__":
    main()
