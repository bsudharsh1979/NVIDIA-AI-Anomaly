# Source ingestion

Supported: `.ipynb` (nbformat JSON, no execute), `.pptx`/`.ppt` (python-pptx), `.pdf` (not present; hook via PyMuPDF later), `.py` scripts as text, images as static assets.

Dangerous patterns (`kubectl`, `helm`, `docker`, `rm -`, `os.system`, notebook `!` magics) are flagged `dangerous_commands` and never run.

Outputs stored in notebooks are labeled EXPECTED_RESULT.
