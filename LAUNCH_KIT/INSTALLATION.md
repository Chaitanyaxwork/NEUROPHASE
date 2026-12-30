# Installation and launch

Tested native platform: macOS Apple Silicon with Python 3.12. Windows/Linux/Intel Mac are intended Python targets with a CI matrix; no native execution claim is made for them in this release. No standalone executable is supplied.

macOS Apple Silicon, after installing Python 3.12 or newer and extracting the ZIP:

```sh
cd ~/Downloads/NEUROPHASE
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-lock.txt
python -m pip install --no-build-isolation .
python -m pip check
neurophase --root results demo --synthetic --surrogates 99
neurophase app
```

Open http://127.0.0.1:8501. The lock includes test/release tools for reproducible verification. For a smaller runtime installation, `python -m pip install .` resolves the declared runtime constraints, but is not the exact tested lock. A supplied wheel can be installed with `python -m pip install /path/to/neurophase-2.1.0-py3-none-any.whl`. Obtain dependencies while online, then run analysis offline. No model downloads or paid APIs are required.

Linux uses the same venv activation. Windows PowerShell: `py -3.12 -m venv .venv`, then `.venv\Scripts\Activate.ps1` and the same `python -m pip` commands. Corporate policy may require IT-managed activation. Do not bypass institutional execution policy. On Intel Mac use its native Python and resolve wheels appropriate to that architecture.

If installation fails, capture Python version, OS and the dependency error without recording identifiers. If port 8501 is occupied, launch `python -m streamlit run src/neurophase/interface.py --server.address 127.0.0.1 --server.port 8502 --browser.gatherUsageStats false`. Keep the server local.
