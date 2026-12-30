from pathlib import Path

from streamlit.testing.v1 import AppTest

import neurophase.interface


def test_all_pages_open_without_data(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(Path(neurophase.interface.__file__))).run(timeout=30)
    assert not app.exception
    for page in neurophase.interface.PAGES:
        app.sidebar.radio[0].set_value(page).run(timeout=30)
        assert not app.exception, page


def test_synthetic_workflow(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(Path(neurophase.interface.__file__))).run(timeout=30)
    app.sidebar.radio[0].set_value("EEG Dataset Laboratory").run()
    next(b for b in app.button if b.label == "Generate synthetic EEG").click().run()
    assert not app.exception
    assert app.session_state["source"] == "synthetic"
    app.sidebar.radio[0].set_value("Signal Preprocessing Laboratory").run()
    next(b for b in app.button if b.label == "Apply preprocessing").click().run(timeout=30)
    assert not app.exception
    assert "processed" in app.session_state
    app.sidebar.radio[0].set_value("Microstate Discovery").run()
    next(b for b in app.button if b.label == "Discover and back-fit states").click().run(timeout=30)
    assert not app.exception
    assert "labels" in app.session_state
    for page, button in [
        ("Markov and Higher-Order Analysis", "Evaluate held-out models"),
        ("Surrogate Testing Laboratory", "Run surrogate test"),
        ("Continuous EEG Analysis", "Evaluate continuous EEG"),
    ]:
        app.sidebar.radio[0].set_value(page).run()
        next(b for b in app.button if b.label == button).click().run(timeout=30)
        assert not app.exception
        assert len(app.error) == 0


def test_saved_job_and_pdf_download(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    app = AppTest.from_file(str(Path(neurophase.interface.__file__))).run(timeout=30)
    app.sidebar.radio[0].set_value("EEG Dataset Laboratory").run()
    next(b for b in app.button if b.label == "Generate synthetic EEG").click().run()
    app.sidebar.radio[0].set_value("Experiment Manager").run()
    next(n for n in app.number_input if n.label == "Saved experiment surrogates").set_value(19)
    next(b for b in app.button if b.label == "Save complete experiment").click().run()
    identifier, result = app.session_state["job"].future.result(timeout=60)
    assert result["config"]["seed"] == 2026
    assert (tmp_path / "results" / identifier / "report.pdf").is_file()
    app.run()
    assert not app.exception
    assert any("Saved experiment" in message.value for message in app.success)
    app.sidebar.radio[0].set_value("Scientific Reports").run()
    assert not app.exception
    assert any(button.label == "Download report.pdf" for button in app.get("download_button"))
