from datetime import date

from download import sample_files, second_wednesday


def test_second_wednesday():
    assert second_wednesday(2025, 1) == date(2025, 1, 8)
    assert second_wednesday(2025, 9) == date(2025, 9, 10)


def test_sample_has_36_different_files():
    names = sample_files()
    assert len(set(names)) == 36
    assert names[0] == "2025-01-08-0.json.gz"
    assert names[-1] == "2025-09-10-18.json.gz"
