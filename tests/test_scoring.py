from types import SimpleNamespace

import pytest

from src.utils.telegram.job_filter import score_job


def make_job(
    title: str, skills: str = "", location: str = ""
) -> SimpleNamespace:
    """Build a fake job with title, skills and location."""
    return SimpleNamespace(title=title, skills=skills, location=location)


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
        ("AI Architect", {"ai": 10, "junior": 10}, 0),
        ("AI Architect", {"ai": 10, "senior": 10}, 10),
        ("Starszy Programista PHP", {"php": 10, "middle": 10}, 0),
        ("Młodszy/Starszy Programista Python", {"python": 10, "junior": 10},
         20),
        ("Młodszy Programista Python", {"python": 10, "junior": 10}, 20),
        ("Junior Python Dev", {"python": 10, "mlodszy": 10}, 20),
        ("Mid DevOps Engineer", {"devops": 10, "middle": 10}, 20),
        ("Regular Python Dev", {"python": 10, "mid": 10}, 20),
        ("Sr Java Engineer", {"java": 10, "senior": 10}, 20),
    ],
)
def test_score_job(title: str, keywords: dict, expected: int) -> None:
    assert score_job(make_job(title), keywords) == expected


LVIV_USER = {"java": 10, "middle": 10, "lviv": 5}


@pytest.mark.parametrize(
    "title, location, keywords, expected",
    [
        ("Middle Business Analyst (Lviv, hybrid)", "", LVIV_USER, 0),
        ("Java Developer", "Lviv", LVIV_USER, 15),
        ("Python Developer", "Lviv", {"lviv": 5}, 5),
    ],
)
def test_score_city(
    title: str, location: str, keywords: dict, expected: int
) -> None:
    job = make_job(title, location=location)
    assert score_job(job, keywords) == expected
