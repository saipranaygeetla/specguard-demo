from pathlib import Path

import yaml

from app.diff import compare


def load(name):
    return yaml.safe_load(Path(f"samples/{name}.yaml").read_text())


def test_finds_breaking_changes():
    rules = sorted(c["rule"] for c in compare(load("old"), load("new")))
    assert rules == ["changed-type", "new-required-input", "removed-endpoint"]


def test_same_spec_has_no_changes():
    assert compare(load("old"), load("old")) == []
