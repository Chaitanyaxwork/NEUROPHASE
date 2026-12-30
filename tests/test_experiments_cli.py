import json

import numpy as np
import pytest

from neurophase.cli import main
from neurophase.config import Config
from neurophase.data import synthetic
from neurophase.experiments import Registry, compare_experiments, reproduce, run


@pytest.fixture(scope="module")
def experiment(tmp_path_factory):
    root = tmp_path_factory.mktemp("experiments")
    identifier, result = run(
        Config(n_init=3, surrogates=19, k_range=[3, 4], synthetic_seconds=20), root
    )
    return root, identifier, result


def test_pipeline_saved(experiment):
    root, identifier, result = experiment
    folder = Registry(root).path(identifier)
    assert result["synthetic"]
    assert {
        "report.md",
        "results.json",
        "config.json",
        "arrays.npz",
        "analysis.png",
        "microstates.png",
    } <= {p.name for p in folder.iterdir()}
    arrays = np.load(folder / "arrays.npz")
    assert arrays["labels"].shape == (3200,)
    assert Registry(root).list()[0]["status"] == "complete"


def test_reproducibility(experiment):
    root, identifier, _ = experiment
    new, equal = reproduce(identifier, root)
    assert new != identifier and equal
    assert len(compare_experiments([identifier, new], root)) == 2


def test_registry_path_safety(experiment):
    root, _, _ = experiment
    with pytest.raises(ValueError):
        Registry(root).path("../../private")


def test_cli_version(capsys):
    assert main(["version"]) == 0
    assert "2.1.0" in capsys.readouterr().out


def test_cli_help():
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0


@pytest.mark.parametrize("command", ["preprocess", "discover-states", "analyze-sequence"])
def test_cli_analysis_commands(command, tmp_path):
    output = tmp_path / ("processed_raw.fif" if command == "preprocess" else "analysis.json")
    assert main([command, "synthetic", "--output", str(output)]) == 0
    assert output.exists()
    assert main([command, "synthetic", "--output", str(output)]) == 2


def test_cli_inspect(tmp_path):
    path = tmp_path / "source_raw.fif"
    synthetic(seconds=10)[0].save(path, verbose=False)
    assert main(["inspect", str(path)]) == 0
    assert main(["dataset", "local-inventory", str(tmp_path)]) == 0


def test_cli_registry_commands(experiment):
    root, identifier, _ = experiment
    args = ["--root", str(root)]
    assert main(args + ["experiments", "list"]) == 0
    assert main(args + ["experiments", "compare", identifier]) == 0
    assert main(args + ["report", identifier]) == 0
    assert main(args + ["export-config", identifier]) == 0
    assert main(args + ["reproduce", identifier]) == 0


def test_cli_run_configuration(tmp_path):
    config = tmp_path / "config.json"
    config.write_text(
        json.dumps(Config(n_init=2, surrogates=19, k_range=[4], synthetic_seconds=15).to_dict())
    )
    assert main(["--root", str(tmp_path / "runs"), "run-experiment", str(config)]) == 0


def test_unknown_config_rejected(tmp_path):
    path = tmp_path / "bad.yaml"
    path.write_text("unknown: 5")
    assert main(["run-experiment", str(path)]) == 2


def test_cli_validate(tmp_path):
    assert (
        main(
            [
                "validate",
                "--output",
                str(tmp_path / "validation.json"),
                "--repetitions",
                "10",
                "--surrogates",
                "19",
            ]
        )
        == 0
    )
