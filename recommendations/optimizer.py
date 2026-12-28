"""Google OR-Tools Playing XI optimizer for SportIQ."""
from typing import Optional, Set, Tuple
import pandas as pd

try:
    from ortools.sat.python import cp_model
    ORTOOLS_AVAILABLE = True
except ImportError:
    cp_model = None
    ORTOOLS_AVAILABLE = False


def _fallback_optimize(
    pool: pd.DataFrame,
    locked_ids: Set[str],
    min_bowlers: int,
    max_overseas: int,
) -> Tuple[pd.DataFrame, str]:
    """Deterministic constraint-respecting selector when OR-Tools is not installed."""
    sorted_pool = pool.sort_values("suitability_score", ascending=False).copy()
    bowler_mask = (sorted_pool.get("wickets", 0) >= 5) | (sorted_pool.get("role", "").isin(["Bowler", "All-Rounder"]))
    sorted_pool["_is_bowler"] = bowler_mask.astype(int)

    selected_ids = []
    bowlers = 0
    overseas = 0

    def _can_add(row) -> bool:
        if len(selected_ids) >= 11:
            return False
        if "is_overseas" in sorted_pool.columns and max_overseas is not None:
            if overseas + int(row.get("is_overseas", 0) or 0) > max_overseas:
                return False
        return True

    # 1. Locked players
    for _, row in sorted_pool[sorted_pool["player_id"].isin(locked_ids)].iterrows():
        if "is_overseas" in sorted_pool.columns and max_overseas is not None:
            if overseas + int(row.get("is_overseas", 0) or 0) > max_overseas:
                return pd.DataFrame(), (
                    f"Infeasible: More than {max_overseas} overseas players are locked "
                    f"(IPL rule allows maximum {max_overseas} foreign players)."
                )
        if len(selected_ids) < 11:
            selected_ids.append(row["player_id"])
            bowlers += int(row["_is_bowler"])
            overseas += int(row.get("is_overseas", 0) or 0)

    # 2. Meet minimum bowling depth
    for _, row in sorted_pool[(sorted_pool["_is_bowler"] == 1) & (~sorted_pool["player_id"].isin(selected_ids))].iterrows():
        if bowlers >= min_bowlers:
            break
        if _can_add(row):
            selected_ids.append(row["player_id"])
            bowlers += 1
            overseas += int(row.get("is_overseas", 0) or 0)

    # 3. Fill remaining slots by suitability_score
    for _, row in sorted_pool[~sorted_pool["player_id"].isin(selected_ids)].iterrows():
        if len(selected_ids) >= 11:
            break
        if _can_add(row):
            selected_ids.append(row["player_id"])
            bowlers += int(row["_is_bowler"])
            overseas += int(row.get("is_overseas", 0) or 0)

    if len(selected_ids) < 11 or bowlers < min_bowlers:
        return pd.DataFrame(), "Infeasible: Could not satisfy squad constraints with available players."

    selected_df = (
        pool[pool["player_id"].isin(selected_ids)]
        .sort_values("suitability_score", ascending=False)
        .reset_index(drop=True)
    )
    return selected_df, "Playing XI selected (constraint solver fallback; install ortools for CP-SAT optimality)."


def optimize_playing_xi(
    candidates_df: pd.DataFrame,
    locked_ids: Optional[Set[str]] = None,
    excluded_ids: Optional[Set[str]] = None,
    min_bowlers: int = 5,
    max_overseas: int = 4,
    budget_limit: Optional[float] = None,
) -> Tuple[pd.DataFrame, str]:
    """
    Select exactly 11 players maximizing total suitability_score.
    Returns (selected_df, status_message).
    """
    locked_ids = locked_ids or set()
    excluded_ids = excluded_ids or set()

    pool = candidates_df[~candidates_df["player_id"].isin(excluded_ids)].copy().reset_index(drop=True)
    if len(pool) < 11:
        return pd.DataFrame(), f"Infeasible: Only {len(pool)} available players (need at least 11)."

    if not ORTOOLS_AVAILABLE:
        return _fallback_optimize(pool, locked_ids, min_bowlers, max_overseas)

    model = cp_model.CpModel()
    n = len(pool)
    x = [model.NewBoolVar(f"p_{i}") for i in range(n)]

    # Exactly 11 players
    model.Add(sum(x) == 11)

    # Locked players
    locked_overseas = 0
    for i, row in pool.iterrows():
        if row["player_id"] in locked_ids:
            model.Add(x[i] == 1)
            if "is_overseas" in pool.columns and int(row.get("is_overseas", 0) or 0) == 1:
                locked_overseas += 1

    if "is_overseas" in pool.columns and max_overseas is not None and locked_overseas > max_overseas:
        return pd.DataFrame(), (
            f"Infeasible: {locked_overseas} overseas players are locked, "
            f"exceeding the IPL maximum of {max_overseas} foreign players."
        )

    # Viable bowling options (players with >= 5 career wickets or Bowler/All-Rounder role)
    bowler_flags = [
        1 if (row.get("wickets", 0) >= 5 or row.get("role") in ("Bowler", "All-Rounder")) else 0
        for _, row in pool.iterrows()
    ]
    if sum(bowler_flags) < min_bowlers:
        return pd.DataFrame(), (
            f"Infeasible: Only {sum(bowler_flags)} viable bowling options in pool "
            f"(minimum {min_bowlers} required)."
        )
    model.Add(sum(x[i] * bowler_flags[i] for i in range(n)) >= min_bowlers)

    # Overseas constraint if column exists
    if "is_overseas" in pool.columns and max_overseas is not None:
        overseas_flags = [int(row.get("is_overseas", 0) or 0) for _, row in pool.iterrows()]
        model.Add(sum(x[i] * overseas_flags[i] for i in range(n)) <= max_overseas)

    # Budget constraint if column exists
    if budget_limit is not None and "price_inr_lakhs" in pool.columns:
        costs = [int(round(float(row.get("price_inr_lakhs", 0) or 0))) for _, row in pool.iterrows()]
        model.Add(sum(x[i] * costs[i] for i in range(n)) <= int(round(budget_limit)))

    # Objective: maximize suitability_score (scaled to integer for CP-SAT)
    scores = [int(round(float(row.get("suitability_score", 0)) * 100)) for _, row in pool.iterrows()]
    model.Maximize(sum(x[i] * scores[i] for i in range(n)))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 3.0
    status = solver.Solve(model)

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return pd.DataFrame(), "Infeasible: No valid 11-player combination satisfies all constraints."

    selected_idx = [i for i in range(n) if solver.Value(x[i]) == 1]
    selected_df = pool.iloc[selected_idx].sort_values("suitability_score", ascending=False).reset_index(drop=True)
    return selected_df, "Optimal Playing XI selected successfully."
