from types import SimpleNamespace

import pytest

from src.utils.telegram.job_filter import score_job


def make_job(title: str, skills: str = "") -> SimpleNamespace:
    """Build a fake job with title and skills."""
    return SimpleNamespace(title=title, skills=skills)


@pytest.mark.parametrize(
    "title, keywords, expected",
    [
        ("Middle Business Analyst", {"java": 10, "middle": 10}, 0),
        ("Middle Java Engineer", {"java": 10, "middle": 10}, 20),
        ("Trainee Marketing Manager", {"ai": 10}, 0),
        ("JavaScript Developer", {"java": 10}, 0),
        ("DevOps Engineer, CI/CD", {"ci/cd": 10}, 10),
        ("Junior QA", {"junior": 10}, 10),
        ("Senior Python Dev", {"python": 10, "junior": 10}, 0),
        ("Regular/Senior Python", {"python": 10, "junior": 10}, 10),
        ("Senior Python Dev", {"python": 10, "senior": 10}, 20),
        ("Senior Java Developer", {"java": 10, "middle": 10}, 0),
        ("Middle/Senior Java Dev", {"java": 10, "middle": 10}, 20),
    ],
)
def test_score_job(title: str, keywords: dict, expected: int) -> None:
    assert score_job(make_job(title), keywords) == expected
