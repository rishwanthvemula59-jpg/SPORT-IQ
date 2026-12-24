"""Accurate T20 Cricket State Engine for Replay and What-If Simulation."""
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from pipelines.calculate_stats import format_overs

@dataclass
class MatchState:
    batting_team: str
    bowling_team: str
    target: Optional[int] = None
    runs: int = 0
    wickets: int = 0
    legal_balls: int = 0
    extras: int = 0
    max_balls: int = 120
    striker: str = "Batter 1"
    non_striker: str = "Batter 2"
    recent_events: List[str] = field(default_factory=list)
    is_finished: bool = False
    result_text: str = ""
    history: List[Dict] = field(default_factory=list, repr=False)

    @property
    def overs_str(self) -> str:
        return format_overs(self.legal_balls)

    @property
    def balls_remaining(self) -> int:
        return max(0, self.max_balls - self.legal_balls)

    @property
    def runs_remaining(self) -> Optional[int]:
        if self.target is None:
            return None
        return max(0, self.target - self.runs)

    @property
    def crr(self) -> float:
        if self.legal_balls == 0:
            return 0.0
        return round(self.runs * 6.0 / self.legal_balls, 2)

    @property
    def rrr(self) -> Optional[float]:
        if self.target is None:
            return None
        if self.runs >= self.target:
            return 0.0
        if self.balls_remaining == 0:
            return None
        return round(self.runs_remaining * 6.0 / self.balls_remaining, 2)

    def _snapshot(self) -> Dict:
        return {
            "runs": self.runs,
            "wickets": self.wickets,
            "legal_balls": self.legal_balls,
            "extras": self.extras,
            "striker": self.striker,
            "non_striker": self.non_striker,
            "recent_events": list(self.recent_events),
            "is_finished": self.is_finished,
            "result_text": self.result_text,
        }

    def apply_delivery(
        self,
        runs_batter: int = 0,
        is_wide: bool = False,
        is_noball: bool = False,
        is_wicket: bool = False,
        wicket_kind: str = "caught",
    ) -> str:
        """Apply a single delivery and return event label."""
        if self.is_finished:
            return "MATCH_FINISHED"

        self.history.append(self._snapshot())
        event_label = str(runs_batter)

        if is_wide:
            self.runs += 1 + runs_batter
            self.extras += 1 + runs_batter
            event_label = f"Wd+{runs_batter}" if runs_batter > 0 else "Wd"
        elif is_noball:
            self.runs += 1 + runs_batter
            self.extras += 1
            event_label = f"Nb+{runs_batter}" if runs_batter > 0 else "Nb"
            if runs_batter % 2 == 1:
                self.striker, self.non_striker = self.non_striker, self.striker
        else:
            self.legal_balls += 1
            self.runs += runs_batter
            if is_wicket:
                self.wickets += 1
                event_label = "W"
            elif runs_batter == 4:
                event_label = "4"
            elif runs_batter == 6:
                event_label = "6"

            if runs_batter % 2 == 1:
                self.striker, self.non_striker = self.non_striker, self.striker

            if self.legal_balls % 6 == 0:
                self.striker, self.non_striker = self.non_striker, self.striker

        self.recent_events = (self.recent_events + [event_label])[-12:]
        self._check_end_conditions()
        return event_label

    def _check_end_conditions(self) -> None:
        if self.target is not None and self.runs >= self.target:
            self.is_finished = True
            self.result_text = f"{self.batting_team} won by {10 - self.wickets} wickets"
        elif self.wickets >= 10 or self.legal_balls >= self.max_balls:
            self.is_finished = True
            if self.target is not None:
                if self.runs == self.target - 1:
                    self.result_text = "Match Tied"
                else:
                    self.result_text = f"{self.bowling_team} won by {self.target - 1 - self.runs} runs"
            else:
                self.result_text = f"Innings Complete: {self.runs}/{self.wickets} ({self.overs_str})"

    def undo(self) -> bool:
        """Undo the last delivery."""
        if not self.history:
            return False
        snap = self.history.pop()
        self.runs = snap["runs"]
        self.wickets = snap["wickets"]
        self.legal_balls = snap["legal_balls"]
        self.extras = snap["extras"]
        self.striker = snap["striker"]
        self.non_striker = snap["non_striker"]
        self.recent_events = snap["recent_events"]
        self.is_finished = snap["is_finished"]
        self.result_text = snap["result_text"]
        return True
