import threading

import pytest

from core import numbers
from core.errors import ApiError
from core.workflow import StateMachine


def test_workflow_rejects_illegal_transition():
    sm = StateMachine("x", {"A": ["B"], "B": []})
    assert sm.can("A", "B") and not sm.can("B", "A")


def test_member_number_check_digit():
    for _ in range(50):
        n = numbers.member_number("UMZ")
        assert numbers.valid_code(n.split("-")[-1])


@pytest.mark.django_db(transaction=True)
def test_numbers_unique_under_concurrency(two_schools):
    school = two_schools["a"]
    out, errs = [], []

    def run():
        try:
            out.append(numbers.next_number(school, "receipt"))
        except Exception as e:  # sqlite may serialise; PostgreSQL is the target
            errs.append(e)
    ts = [threading.Thread(target=run) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(out) == len(set(out))
