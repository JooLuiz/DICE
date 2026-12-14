"""Test package setup.

Importing the DICE app loads oTree, which needs OTREE_SECRET_KEY (settings.py reads it from the
environment). A test-only default lets the suite run without it; a real value is never replaced.
Runs with `python -m pytest tests` or `python -m unittest discover -s tests -t .` (from
software/DICE). Plain `unittest discover tests` imports modules without this package, so it
still needs OTREE_SECRET_KEY set.
"""
import os

os.environ.setdefault("OTREE_SECRET_KEY", "test-only-secret")
