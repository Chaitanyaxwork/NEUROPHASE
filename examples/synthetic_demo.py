"""Run from an installed checkout: python examples/synthetic_demo.py."""

from neurophase.config import Config
from neurophase.experiments import run

if __name__ == "__main__":
    identifier, result = run(Config(surrogates=99))
    print(identifier, result["surrogate"]["p_value"])
