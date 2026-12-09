from app.modules.debating.cuecards import DOT_WORDS, build, dot


def test_filler_in_the_middle_goes():
    assert dot("Everyone knows that, obviously, kids are always tired.") == "Kids are always tired"


def test_hedges_go_and_nothing_odd_is_capitalised():
    assert dot("Maybe it is basically bad.") == "It is bad"
    assert dot("I think that maybe it is basically bad.") == "It is bad"


def test_long_point_keeps_its_end_and_has_no_trailing_ellipsis():
    d = dot("According to research from 2019, students who sleep more than eight hours score higher on tests.")
    assert not d.endswith("…") and d.endswith("on tests")
    assert "2019" in d
    assert len(d.replace("…", "").split()) <= DOT_WORDS


def test_comma_break_keeps_the_claim():
    d = dot("Although many people disagree with this view for many reasons, homework harms sleep.")
    assert d == "Homework harms sleep"


def test_numbers_survive():
    d = dot("Schools that start after 9am see 20 percent fewer late arrivals across every year level they measured.")
    assert "9am" in d and "20" in d and not d.endswith("…")


def test_delivery_marks_do_not_leak():
    d = dot("Sleep is *vital* / for learning.")
    assert "*" not in d and "/" not in d


def test_build_dots():
    cards = build([("", "Firstly, I think that maybe it is basically bad. Kids are tired.")], "dots")
    assert cards[0]["body"].splitlines() == ["It is bad", "Kids are tired"]
