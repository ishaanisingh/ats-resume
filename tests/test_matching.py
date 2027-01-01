import numpy as np
import pytest

from backend.services.jd_matcher import calculate_match_percentage, calculate_semantic_similarity
from backend.utils.matching import fuzzy_match_keywords, normalize_skill


class FakeEmbedder:
    def __init__(self, vectors):
        self.vectors = vectors

    def encode(self, text, convert_to_tensor=False):
        return np.array(self.vectors[text], dtype=float)


@pytest.mark.parametrize("raw, expected", [
    ("  ReactJS ", "react"),
    ("k8s", "kubernetes"),
    ("Postgres", "postgresql"),
    ("Python", "python"),
])
def test_normalize_skill(raw, expected):
    assert normalize_skill(raw) == expected


def test_aliases_and_missing_keywords():
    result = fuzzy_match_keywords(["reactjs", "postgres"], ["React", "PostgreSQL", "Docker"])
    assert result["matched"] == ["PostgreSQL", "React"]
    assert result["missing"] == ["Docker"]


def test_match_percentage_is_60_percent_keywords_40_percent_semantic():
    score = calculate_match_percentage(["python"], ["python", "docker"], semantic_similarity=0.5)
    assert score == pytest.approx(0.5 * 60 + 0.5 * 40)


def test_match_percentage_without_job_keywords_is_zero():
    assert calculate_match_percentage(["python"], [], semantic_similarity=1.0) == 0.0


def test_semantic_similarity_uses_cosine_similarity():
    embedder = FakeEmbedder({"a": [1, 0], "b": [1, 1]})
    assert calculate_semantic_similarity("a", "b", embedder) == pytest.approx(1 / np.sqrt(2))
