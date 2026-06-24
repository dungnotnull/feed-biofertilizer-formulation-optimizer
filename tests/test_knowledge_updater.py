# -*- coding: utf-8 -*-
"""Tests for the knowledge updater pipeline."""
from __future__ import annotations

import datetime
import tempfile
from pathlib import Path

from tools.knowledge_updater import Entry, _append_entries, _score_relevance, _hash


def test_deduplication_by_url(tmp_path: Path):
    brain = tmp_path / "brain.md"
    entries = [
        Entry(title="A", authors="", year="2024", venue="v", url="https://x", doi="", abstract="abstract"),
        Entry(title="B", authors="", year="2024", venue="v", url="https://y", doi="", abstract="abstract")
    ]
    # Pre-seed the brain with the hash of entry A so it is skipped.
    brain.write_text(f"| Title | A | Y | V | U | score=0.0 <!--h:{_hash(entries[0].url)}--> |\n")
    added, skipped = _append_entries(entries, brain)
    assert added == 1
    assert skipped == 1
    text = brain.read_text()
    assert "https://y" in text


def test_relevance_scoring():
    e = Entry(title="least cost feed formulation linear programming", authors="",
              year=datetime.date.today().isoformat(), venue="arXiv",
              url="https://x", doi="", abstract="bio-fertilizer carbon nitrogen ratio")
    e.relevance = _score_relevance(e)
    assert e.relevance > 2.0


def test_append_dry_run(tmp_path: Path):
    brain = tmp_path / "brain.md"
    e = Entry(title="C", authors="", year="2024", venue="v", url="https://z", doi="", abstract="")
    added, _ = _append_entries([e], brain, dry_run=True)
    assert added == 1
    assert not brain.exists()
