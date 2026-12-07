from homer_pipeline.stage7_emit import line_runs


def test_line_runs_splits_at_every_gap():
    assert line_runs([454, 455, 456, 457, 462, 463, 470]) == [(454, 457), (462, 463), (470, 470)]


def test_line_runs_single_line():
    assert line_runs([7]) == [(7, 7)]


def test_line_runs_no_gaps():
    assert line_runs(range(1, 714)) == [(1, 713)]


def test_line_runs_sorts_and_drops_duplicates():
    assert line_runs([5, 3, 4, 4, 9, 3]) == [(3, 5), (9, 9)]


def test_line_runs_empty():
    assert line_runs([]) == []
