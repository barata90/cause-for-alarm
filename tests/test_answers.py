"""The six mornings and the five answers, worked out again from the open data of that day. Needs the cache (python -m morning.sources)."""

import json

import pytest

from morning.build import requests, story
from morning.sources import CACHE, DATA
from morning.warehouse import connect

UNTIL = "2026-12-24"

pytestmark = [pytest.mark.data, pytest.mark.skipif(not (CACHE / "od").exists(), reason="the open data is not in the cache")]


@pytest.fixture(scope="module")
def con():
    return connect(until=UNTIL)


def close(a, b, path=""):
    """Equal, or a revision of the source of less than half a percent."""
    if isinstance(a, dict):
        assert a.keys() == b.keys(), path
        for k in a:
            close(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            close(x, y, f"{path}[{i}]")
    elif isinstance(a, float | int) and not isinstance(a, bool) and b is not None:
        assert abs(a - b) <= max(0.005 * abs(a), 0.006), f"{path}: {a} is now {b}"
    else:
        assert a == b, path


def again(value):
    return json.loads(json.dumps(value, default=str))


def test_the_six_mornings_come_out_the_same(con):
    close(json.loads((DATA / "story.json").read_text()), again(story(con)))


def test_the_five_answers_come_out_the_same(con):
    close(json.loads((DATA / "requests.json").read_text()), again(requests(con)))
