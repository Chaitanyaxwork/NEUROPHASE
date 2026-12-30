"""Publication-oriented local exports. Metadata is escaped, never interpreted as markup."""

import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer


def export_tables(folder, result):
    folder = Path(folder)
    tables = {
        "models": result["models"],
        "continuous": result["continuous"],
        "trials": [
            {k: v for k, v in t.items() if k != "statistics"} for t in result.get("trials", [])
        ],
    }
    for name, rows in tables.items():
        with (folder / f"{name}.csv").open("w", newline="") as f:
            if not rows:
                f.write("status\nnot_applicable\n")
                continue
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            for row in rows:
                # Prevent spreadsheet formula execution when researcher metadata is exported.
                writer.writerow(
                    {
                        k: "'" + v
                        if isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                        else v
                        for k, v in row.items()
                    }
                )


def export_pdf(folder, r):
    folder = Path(folder)
    styles = getSampleStyleSheet()
    styles["BodyText"].fontSize = 9
    styles["BodyText"].leading = 12
    styles["Heading2"].fontSize = 12
    styles["Heading2"].leading = 15
    styles["Heading2"].spaceBefore = 8
    styles["Heading2"].spaceAfter = 4
    styles["Heading1"].textColor = colors.HexColor("#153A50")
    story = []

    def paragraph(value, style="BodyText"):
        story.append(Paragraph(escape(str(value)).replace("\n", "<br/>"), styles[style]))
        story.append(Spacer(1, 4))

    def section(title, content):
        paragraph(title, "Heading2")
        paragraph(content)

    paragraph("NEUROPHASE", "Title")
    paragraph("Computational Neuroscience Research Report", "Heading1")
    paragraph(
        ("SYNTHETIC DEMONSTRATION" if r["synthetic"] else "EXPLORATORY REAL-DATA ANALYSIS"),
        "Heading2",
    )
    paragraph(f"Software {r['neurophase']} | Protocol {r['protocol']} | {r['timestamp']}")
    paragraph(f"Experiment {r['experiment_id']}")
    section(
        "Research question",
        "Do neural-state sequences depart from a fitted stationary first-order Markov null, and do higher-order models improve held-out prediction?",
    )
    section(
        "Intended use",
        "Research and education only. Not for diagnosis, treatment, patient triage or individual clinical decisions. This automatically generated report is not a peer-reviewed publication.",
    )
    p = r["provenance"]
    section(
        "Dataset and selection",
        f"Source: {p.get('dataset', p.get('source_name', 'researcher-supplied'))}. Subject: {r['subject']}. Condition: {r['condition']}. Selection: {r.get('analysis_selection', 'whole_recording')}. Channels: {len(r['channels'])}; samples: {r['samples']}; frequency: {r['sfreq']} Hz. Excluded samples: {r['excluded_samples']}.",
    )
    section(
        "Rights and citation",
        f"{p.get('license', 'Synthetic generator output; otherwise researcher must establish source rights')}. {p.get('citation', 'NEUROPHASE synthetic generator v1; no human participant data')}.",
    )
    s = r["surrogate"]
    section(
        "Surrogate result",
        f"Method: {s['method']}. {s['interpretation']}. B={s['count']}, seed={s['seed']}. Observed conditional mutual information: {s['observed_cmi_bits']:.6g} bits. Excess above null mean: {s['effect_bits']:.6g} bits. Empirical p={s['p_value']:.6g}. Monte Carlo tail probability 95% interval: {s['monte_carlo_tail_probability_ci']}. Null statistic 95% interval: {s['null_interval_95']}.",
    )
    section(
        "Interpretation and negative findings",
        "This is one unadjusted exploratory test. A small p-value does not establish a biological mechanism; a large p-value does not prove first-order dynamics. Compare higher-order held-out scores with order 0/1 baselines; retain worse scores. Monte Carlo intervals describe simulation uncertainty, not participant effects.",
    )
    section(
        "Reproduction metadata",
        json.dumps({k: r[k] for k in ("software", "python", "neurophase", "protocol")})
        + "\nSource hashes: "
        + json.dumps(p.get("sha256", {})),
    )

    story.append(PageBreak())
    paragraph("Methods and reproducibility", "Heading1")
    section("Analysis settings", json.dumps(r["config"], ensure_ascii=True))
    section(
        "Preprocessing",
        "Mode: "
        + r["config"].get("preprocessing_scope", "legacy")
        + ". Exact settings: "
        + json.dumps(r["config"]["preprocessing"])
        + ". Full partition operation logs, channel selections and excluded intervals are in metadata.json.",
    )
    section("Microstate discovery", json.dumps(r["clustering"]))
    paragraph("Held-out discrete models", "Heading2")
    for row in r["models"]:
        paragraph(
            f"Order {row['order']}: log loss {row['log_loss_bits']:.5f} bits/target; accuracy {row['accuracy']:.3f}; targets {row['n_targets']}. Lower loss is better."
        )
    paragraph("Continuous feature prediction", "Heading2")
    for row in r["continuous"]:
        paragraph(
            f"Order {row['order']}: standardized MSE {row['mse_standardized']:.5f}; persistence MSE {row['persistence_mse']:.5f}; targets {row['n_targets']}; ridge alpha {row['ridge_alpha']}. Block bootstrap interval: {row.get('mse_block_bootstrap_ci95', 'not computed in legacy protocol')}."
        )
    section(
        "Trial selection audit",
        f"{len(r.get('trials', []))} selected annotations; {sum(t['exclusion'] is None for t in r.get('trials', []))} accepted. Exclusion reasons: "
        + json.dumps(
            dict(
                __import__("collections").Counter(
                    t["exclusion"] for t in r.get("trials", []) if t["exclusion"] is not None
                )
            )
        )
        + ". Event durations, boundaries and baseline intervals are in trials.csv; state statistics are in results.json.",
    )
    story.append(PageBreak())
    section(
        "Statistical scope",
        "Chronological within-recording holdout. Continuous and discrete prediction are different tasks and their losses cannot be compared numerically. Trials are repeated observations, not independent participants. Participant-level comparisons require aggregation before paired testing and a prespecified multiplicity family.",
    )
    section(
        "Limitations",
        "No clinical validation. No external paper replication claim. Fitted stationary Markov bootstrap is approximate. Nonstationarity, sparse counts, small samples, artifact choices, state count and sequence representation can change conclusions. Short trial exclusions can bias the analyzed population. Selected trials remain independent; boundary and artifact exclusions are recorded in trials.csv.",
    )
    section(
        "References",
        "Schalk (2009), EEG Motor Movement/Imagery Dataset v1.0.0, doi:10.13026/C28G6P (when applicable). Haydock et al. (2025), doi:10.1016/j.neuroimage.2025.121090. von Wegner et al. (2025), doi:10.1016/j.compbiomed.2025.110367. See bundled research protocol for methodological scope and non-replication caveats.",
    )

    paragraph("Figures", "Heading1")
    for name in ("analysis.png", "microstates.png"):
        path = folder / name
        if path.exists():
            from PIL import Image as PILImage

            with PILImage.open(path) as im:
                width, height = im.size
            story.append(
                Image(
                    str(path),
                    width=5.4 * inch,
                    height=min(7 * inch, 5.4 * inch * height / width),
                    kind="proportional",
                )
            )
            story.append(Spacer(1, 12))

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#526575"))
        canvas.drawString(42, 25, "NEUROPHASE | Research use only | " + r["experiment_id"][:8])
        canvas.drawRightString(570, 25, str(doc.page))

    SimpleDocTemplate(
        str(folder / "report.pdf"), rightMargin=42, leftMargin=42, topMargin=42, bottomMargin=42
    ).build(story, onFirstPage=footer, onLaterPages=footer)
