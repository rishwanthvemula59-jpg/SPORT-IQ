"""Unit tests for cricket calculations and MatchState engine."""
from pipelines.calculate_stats import format_overs, safe_div
from simulation.cricket_engine import MatchState


def test_format_overs():
    assert format_overs(0) == "0.0"
    assert format_overs(119) == "19.5"
    assert format_overs(120) == "20.0"


def test_safe_div():
    assert safe_div(100, 0) is None
    assert safe_div(100, 4) == 25.0


def test_match_state_wide_and_undo():
    ms = MatchState(batting_team="MI", bowling_team="CSK", target=150, runs=140, wickets=3, legal_balls=114)
    ms.apply_delivery(0, is_wide=True)
    assert ms.runs == 141
    assert ms.legal_balls == 114  # Wide does not consume legal ball
    assert ms.undo() is True
    assert ms.runs == 140


def test_match_state_final_ball_win():
    ms = MatchState(batting_team="MI", bowling_team="CSK", target=150, runs=146, wickets=5, legal_balls=119)
    ms.apply_delivery(4)
    assert ms.is_finished is True
    assert "MI won by 5 wickets" in ms.result_text
