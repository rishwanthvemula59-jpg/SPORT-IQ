"""Parse Cricsheet IPL JSON files into structured records."""
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Tuple

from config import RAW_EXTRACTED_DIR

logger = logging.getLogger(__name__)

TEAM_ALIASES = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Deccan Chargers": "Sunrisers Hyderabad",
}

TEAM_SHORT_NAMES = {
    "Chennai Super Kings": "CSK",
    "Delhi Capitals": "DC",
    "Gujarat Titans": "GT",
    "Kolkata Knight Riders": "KKR",
    "Lucknow Super Giants": "LSG",
    "Mumbai Indians": "MI",
    "Punjab Kings": "PBKS",
    "Rajasthan Royals": "RR",
    "Royal Challengers Bengaluru": "RCB",
    "Sunrisers Hyderabad": "SRH",
    "Rising Pune Supergiant": "RPS",
    "Gujarat Lions": "GL",
    "Pune Warriors": "PW",
    "Kochi Tuskers Kerala": "KTK",
}

VENUE_ALIASES = {
    "M Chinnaswamy Stadium": "M.Chinnaswamy Stadium, Bengaluru",
    "M Chinnaswamy Stadium, Bengaluru": "M.Chinnaswamy Stadium, Bengaluru",
    "M.Chinnaswamy Stadium": "M.Chinnaswamy Stadium, Bengaluru",
    "Feroz Shah Kotla": "Arun Jaitley Stadium, Delhi",
    "Arun Jaitley Stadium": "Arun Jaitley Stadium, Delhi",
    "Wankhede Stadium": "Wankhede Stadium, Mumbai",
    "MA Chidambaram Stadium, Chepauk": "MA Chidambaram Stadium, Chennai",
    "MA Chidambaram Stadium, Chepauk, Chennai": "MA Chidambaram Stadium, Chennai",
    "MA Chidambaram Stadium": "MA Chidambaram Stadium, Chennai",
    "Eden Gardens": "Eden Gardens, Kolkata",
    "Rajiv Gandhi International Stadium, Uppal": "Rajiv Gandhi International Stadium, Hyderabad",
    "Rajiv Gandhi International Stadium": "Rajiv Gandhi International Stadium, Hyderabad",
    "Sawai Mansingh Stadium": "Sawai Mansingh Stadium, Jaipur",
    "Punjab Cricket Association Stadium, Mohali": "PCA New Cricket Stadium, Mohali",
    "Punjab Cricket Association IS Bindra Stadium, Mohali": "PCA New Cricket Stadium, Mohali",
    "Narendra Modi Stadium": "Narendra Modi Stadium, Ahmedabad",
    "Sardar Patel Stadium, Motera": "Narendra Modi Stadium, Ahmedabad",
    "Brabourne Stadium": "Brabourne Stadium, Mumbai",
    "Dr DY Patil Sports Academy": "Dr DY Patil Sports Academy, Mumbai",
}


def normalize_team(name: str) -> str:
    return TEAM_ALIASES.get(name, name)


def normalize_venue(name: str) -> str:
    return VENUE_ALIASES.get(name, name)


def parse_all_matches(
    raw_dir: Path = RAW_EXTRACTED_DIR,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, str], Dict[str, int]]:
    """Parse all JSON match files and return matches, innings, deliveries, player_registry, and quality stats."""
    json_files = sorted(raw_dir.glob("*.json"))
    matches: List[Dict[str, Any]] = []
    innings_list: List[Dict[str, Any]] = []
    deliveries: List[Dict[str, Any]] = []
    player_registry: Dict[str, str] = {}

    quality = {
        "total_files": len(json_files),
        "valid_matches": 0,
        "invalid_files": 0,
        "unsupported_formats": 0,
    }

    for jf in json_files:
        try:
            with open(jf, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            quality["invalid_files"] += 1
            continue

        info = data.get("info")
        innings_raw = data.get("innings")
        if not info or not isinstance(innings_raw, list):
            quality["unsupported_formats"] += 1
            continue

        match_id = jf.stem
        dates = info.get("dates", [])
        match_date = str(dates[0]) if dates else "1900-01-01"
        season_raw = str(info.get("season", match_date[:4]))
        # Normalize season like "2007/08" -> "2008" or "2020/21" -> "2020"
        if "/" in season_raw:
            parts = season_raw.split("/")
            season_id = parts[0] if len(parts[0]) == 4 else f"20{parts[1]}"
        else:
            season_id = season_raw

        teams_raw = info.get("teams", [])
        if len(teams_raw) < 2:
            quality["invalid_files"] += 1
            continue
        team1 = normalize_team(teams_raw[0])
        team2 = normalize_team(teams_raw[1])

        venue_name = normalize_venue(info.get("venue", "Unknown Venue"))
        city = info.get("city", "Unknown")

        toss = info.get("toss", {})
        toss_winner = normalize_team(toss.get("winner", "")) if toss.get("winner") else None
        toss_decision = toss.get("decision")

        outcome = info.get("outcome", {})
        winner = normalize_team(outcome.get("winner", "")) if outcome.get("winner") else None
        by = outcome.get("by", {})
        win_by_runs = int(by.get("runs", 0) or 0)
        win_by_wickets = int(by.get("wickets", 0) or 0)
        result = outcome.get("result", "normal")
        pom_list = info.get("player_of_match", [])
        player_of_match = pom_list[0] if pom_list else None
        overs_limit = int(info.get("overs", 20) or 20)

        registry_people = info.get("registry", {}).get("people", {})
        for pname, pid in registry_people.items():
            if pid not in player_registry:
                player_registry[pid] = pname

        matches.append(
            {
                "match_id": match_id,
                "season_id": season_id,
                "match_date": match_date,
                "venue_name": venue_name,
                "city": city,
                "team1": team1,
                "team2": team2,
                "toss_winner": toss_winner,
                "toss_decision": toss_decision,
                "winner": winner,
                "win_by_runs": win_by_runs,
                "win_by_wickets": win_by_wickets,
                "result": result,
                "player_of_match": player_of_match,
                "overs_limit": overs_limit,
            }
        )

        for inn_idx, inn in enumerate(innings_raw, start=1):
            # Skip super overs in main innings table if > 2, or mark them
            bat_team = normalize_team(inn.get("team", ""))
            bowl_team = team2 if bat_team == team1 else team1
            target_runs = inn.get("target", {}).get("runs")

            inn_runs = 0
            inn_wickets = 0
            inn_legal_balls = 0

            for over_obj in inn.get("overs", []):
                over_num = int(over_obj.get("over", 0))
                for ball_idx, d in enumerate(over_obj.get("deliveries", []), start=1):
                    batter_name = d.get("batter", "Unknown")
                    bowler_name = d.get("bowler", "Unknown")
                    non_striker_name = d.get("non_striker", "Unknown")

                    batter_id = registry_people.get(batter_name, batter_name)
                    bowler_id = registry_people.get(bowler_name, bowler_name)
                    non_striker_id = registry_people.get(non_striker_name, non_striker_name)

                    if batter_id not in player_registry:
                        player_registry[batter_id] = batter_name
                    if bowler_id not in player_registry:
                        player_registry[bowler_id] = bowler_name
                    if non_striker_id not in player_registry:
                        player_registry[non_striker_id] = non_striker_name

                    runs = d.get("runs", {})
                    runs_batter = int(runs.get("batter", 0) or 0)
                    runs_extras = int(runs.get("extras", 0) or 0)
                    runs_total = int(runs.get("total", 0) or 0)

                    extras = d.get("extras", {})
                    wides = int(extras.get("wides", 0) or 0)
                    noballs = int(extras.get("noballs", 0) or 0)
                    byes = int(extras.get("byes", 0) or 0)
                    legbyes = int(extras.get("legbyes", 0) or 0)

                    is_legal = (wides == 0) and (noballs == 0)
                    if is_legal:
                        inn_legal_balls += 1

                    wickets_raw = d.get("wickets", [])
                    is_wicket = 1 if wickets_raw else 0
                    wicket_kind = wickets_raw[0].get("kind") if wickets_raw else None
                    player_out_name = wickets_raw[0].get("player_out") if wickets_raw else None
                    player_out_id = (
                        registry_people.get(player_out_name, player_out_name)
                        if player_out_name
                        else None
                    )

                    inn_runs += runs_total
                    if is_wicket:
                        inn_wickets += 1

                    deliveries.append(
                        {
                            "match_id": match_id,
                            "season_id": season_id,
                            "match_date": match_date,
                            "innings_number": inn_idx,
                            "batting_team": bat_team,
                            "bowling_team": bowl_team,
                            "over_number": over_num,
                            "ball_number": ball_idx,
                            "legal_ball_number": inn_legal_balls,
                            "batter_id": batter_id,
                            "batter_name": batter_name,
                            "bowler_id": bowler_id,
                            "bowler_name": bowler_name,
                            "non_striker_id": non_striker_id,
                            "runs_batter": runs_batter,
                            "runs_extras": runs_extras,
                            "runs_total": runs_total,
                            "wides": wides,
                            "noballs": noballs,
                            "byes": byes,
                            "legbyes": legbyes,
                            "is_wicket": is_wicket,
                            "wicket_kind": wicket_kind,
                            "player_out_id": player_out_id,
                        }
                    )

            innings_list.append(
                {
                    "match_id": match_id,
                    "innings_number": inn_idx,
                    "batting_team": bat_team,
                    "bowling_team": bowl_team,
                    "total_runs": inn_runs,
                    "total_wickets": inn_wickets,
                    "legal_balls": inn_legal_balls,
                    "target_runs": int(target_runs) if target_runs is not None else None,
                }
            )

        quality["valid_matches"] += 1

    return matches, innings_list, deliveries, player_registry, quality
