import itertools

from groundtruth import doctor, theme
from groundtruth.viz import spread_labels


def test_spread_labels_never_collide():
    placed = spread_labels([0.80, 0.801, 0.77, 0.71, 0.705], min_gap=0.016)
    ordered = sorted(placed)
    assert all(b - a >= 0.016 - 1e-9 for a, b in itertools.pairwise(ordered))


def test_colour_follows_entity():
    assert theme.airline_color("Qantas") == theme.SLOTS[0]
    assert theme.airline_color("Unknown Air") == theme.OTHER


def test_doctor_reports_without_side_effects():
    checks = doctor.run_checks()
    names = [c.name for c in checks]
    assert "Python 3.11-3.12" in names
    assert any(n.startswith("snapshot") for n in names)
