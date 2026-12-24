"""Unit tests for OR-Tools Playing XI optimizer."""
import pandas as pd
from recommendations.optimizer import optimize_playing_xi


def _sample_pool(n: int = 15) -> pd.DataFrame:
    rows = []
    for i in range(n):
        rows.append(
            {
                "player_id": f"p{i}",
                "player_name": f"Player {i}",
                "role": "Bowler" if i < 6 else "Batter",
                "wickets": 20 if i < 6 else 0,
                "suitability_score": 80.0 - i,
            }
        )
    return pd.DataFrame(rows)


def test_optimizer_selects_11_unique_players():
    pool = _sample_pool(15)
    selected, msg = optimize_playing_xi(pool, min_bowlers=5)
    assert len(selected) == 11
    assert selected["player_id"].nunique() == 11
    assert "Optimal" in msg


def test_optimizer_respects_exclusions():
    pool = _sample_pool(15)
    selected, _ = optimize_playing_xi(pool, excluded_ids={"p0"}, min_bowlers=5)
    assert "p0" not in set(selected["player_id"])


def test_optimizer_infeasible_pool():
    pool = _sample_pool(8)
    selected, msg = optimize_playing_xi(pool, min_bowlers=5)
    assert selected.empty
    assert "Infeasible" in msg
