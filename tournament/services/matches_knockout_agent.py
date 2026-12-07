"""
Segment 5: Matches & Knockout Agent
===================================
Agnostic Deepscan Agent that parses fixtures, advancement formulas, and knockout trees:
- Group stage fixtures (Match #, Home team, Away team, Date/Time, Venue)
- Advancement pathway rules (e.g. 'Winner Group A vs 3rd Group C/D')
- Multi-round knockout bracket generation (Round of 32 -> Round of 16 -> QF -> SF -> Final)
- Fixture completeness checks
"""

import logging
import re
import datetime
from typing import Optional, Dict, Any, List

from tournament.schemas.tournament_prospect_schema import (
    MatchesAndKnockoutSegment,
    GroupMatchEntry,
    AdvancementFixtureEntry,
    KnockoutStageEntry,
    KnockoutMatchEntry,
    GroupsAndTeamsSegment,
)

logger = logging.getLogger(__name__)


def is_bronze_stage(stage_name: str) -> bool:
    """Returns True if stage_name represents a 3rd-place / bronze-medal match."""
    s = (stage_name or "").lower()
    return any(tok in s for tok in ("3rd", "third", "bronze", "brons", "3:e", "tredje"))


def is_final_stage(stage_name: str) -> bool:
    """Returns True if stage_name represents the championship final (excluding semi/quarter/bronze)."""
    s = (stage_name or "").lower()
    if is_bronze_stage(s):
        return False
    return "final" in s and not any(tok in s for tok in ("semi", "quarter", "kvart", "16", "32", "8-del"))


def extract_group_labels(group_names: List[str]) -> List[str]:
    """
    Extracts short group identifiers from arbitrary group names.
    E.g. ['Group A', 'Group B'] -> ['A', 'B'], ['Group A1', 'Group A2'] -> ['A1', 'A2'],
    ['Pool 1', 'Pool 2'] -> ['1', '2'].
    """
    labels: List[str] = []
    for idx, raw in enumerate(group_names):
        name = (raw or "").strip()
        m = re.match(r'^(?:Group|Grupp|Pool|Division|Zone)\s+([A-Za-z0-9]+)$', name, re.I)
        if m:
            labels.append(m.group(1).upper())
        elif name:
            labels.append(name)
        else:
            labels.append(chr(65 + idx))
    return labels


def build_first_round_pairings(stage_name: str, group_names: List[str]) -> List[tuple]:
    """
    Generates adaptive (home_placeholder, away_placeholder) pairings for the first
    knockout stage based on the actual number of groups and stage size.
    Supports 1, 2, 3, 4, 6, 8+ group setups without hardcoding 4-group assumptions.
    """
    s = (stage_name or "").lower()
    labels = extract_group_labels(group_names)
    n = len(labels)

    if "round of 32" in s or "32-dels" in s:
        return [(f"Lag #{i * 2 - 1}", f"Lag #{i * 2}") for i in range(1, 17)]

    if "round of 16" in s or "åttondels" in s or "8-del" in s:
        if n == 1:
            g = labels[0]
            return [(f"{r}{g}", f"{17 - r}{g}") for r in (1, 8, 4, 5, 2, 7, 3, 6)]
        if n == 2:
            a, b = labels[0], labels[1]
            return [(f"{r}{a}", f"{9 - r}{b}") for r in (1, 3, 2, 4)] + [(f"{r}{b}", f"{9 - r}{a}") for r in (1, 3, 2, 4)]
        if n == 4:
            a, b, c, d = labels[:4]
            return [
                (f"1{a}", f"4{b}"), (f"2{c}", f"3{d}"),
                (f"1{b}", f"4{a}"), (f"2{d}", f"3{c}"),
                (f"1{c}", f"4{d}"), (f"2{a}", f"3{b}"),
                (f"1{d}", f"4{c}"), (f"2{b}", f"3{a}"),
            ]
        if n == 6:
            a, b, c, d, e, f = labels[:6]
            return [
                (f"1{a}", f"3{c}/{d}/{e}/{f}"),
                (f"2{a}", f"2{b}"),
                (f"1{b}", f"3{a}/{c}/{d}/{e}/{f}"),
                (f"1{c}", f"2{f}"),
                (f"1{e}", f"2{d}"),
                (f"1{d}", f"3{a}/{b}/{c}/{e}/{f}"),
                (f"1{f}", f"2{e}"),
                (f"2{c}", f"3{a}/{b}/{d}/{e}/{f}"),
            ]
        if n >= 8:
            return [
                (f"1{labels[0]}", f"2{labels[1]}"), (f"1{labels[2]}", f"2{labels[3]}"),
                (f"1{labels[4]}", f"2{labels[5]}"), (f"1{labels[6]}", f"2{labels[7]}"),
                (f"1{labels[1]}", f"2{labels[0]}"), (f"1{labels[3]}", f"2{labels[2]}"),
                (f"1{labels[5]}", f"2{labels[4]}"), (f"1{labels[7]}", f"2{labels[6]}"),
            ]
        return [(f"Lag #{i * 2 - 1}", f"Lag #{i * 2}") for i in range(1, 9)]

    if "quarter" in s or "kvart" in s:
        if n == 1:
            g = labels[0]
            return [(f"1{g}", f"8{g}"), (f"4{g}", f"5{g}"), (f"2{g}", f"7{g}"), (f"3{g}", f"6{g}")]
        if n == 2:
            a, b = labels[0], labels[1]
            return [(f"1{a}", f"4{b}"), (f"2{a}", f"3{b}"), (f"1{b}", f"4{a}"), (f"2{b}", f"3{a}")]
        if n == 3:
            a, b, c = labels[:3]
            return [(f"1{a}", f"3{b}/{c}"), (f"1{b}", f"3{a}/{c}"), (f"1{c}", f"2{b}"), (f"2{a}", f"2{c}")]
        if n >= 4:
            a, b, c, d = labels[:4]
            return [(f"1{a}", f"2{b}"), (f"1{b}", f"2{a}"), (f"1{c}", f"2{d}"), (f"1{d}", f"2{c}")]
        return [(f"Lag #{i * 2 - 1}", f"Lag #{i * 2}") for i in range(1, 5)]

    if "semi" in s:
        if n == 1:
            g = labels[0]
            return [(f"1{g}", f"4{g}"), (f"2{g}", f"3{g}")]
        if n >= 2:
            a, b = labels[0], labels[1]
            return [(f"1{a}", f"2{b}"), (f"1{b}", f"2{a}")]
        return [("Lag #1", "Lag #2"), ("Lag #3", "Lag #4")]

    if is_final_stage(s):
        if n == 1:
            return [(f"1{labels[0]}", f"2{labels[0]}")]
        if n >= 2:
            return [(f"1{labels[0]}", f"1{labels[1]}")]
        return [("Lag #1", "Lag #2")]

    return []


class MatchesKnockoutAgent:
    """
    Agnostic Agent responsible for match schedules, fixture generation, and knockout brackets.
    """

    STANDARD_ROUNDS = [
        "Round of 32",
        "Round of 16",
        "Quarterfinals",
        "Semifinals",
        "Third Place Playoff",
        "Final",
    ]

    @classmethod
    def _normalize_match_date(cls, raw_dt: Any, time_val: Any = None) -> Optional[str]:
        if not raw_dt:
            return None
        s = str(raw_dt).strip()
        if not s or s.lower() in ("none", "null", "tbd", "-", "undefined"):
            return None

        if time_val and str(time_val).strip() and str(time_val).strip() not in s:
            s = f"{s} {str(time_val).strip()}"

        import re
        if re.match(r'^\d{4}-\d{2}-\d{2}$', s):
            return s
        if re.match(r'^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}$', s):
            return s

        # Clean ordinal suffixes: 1st, 2nd, 3rd, 4th -> 1, 2, 3, 4 and " of "
        s_clean = re.sub(r'(\d+)(st|nd|rd|th)\b', r'\1', s, flags=re.IGNORECASE)
        s_clean = re.sub(r'\bof\b', ' ', s_clean, flags=re.IGNORECASE).strip()

        try:
            from dateutil import parser
            parsed = parser.parse(s_clean, fuzzy=True)
            has_time = any(c in s_clean for c in (':', 'am', 'pm', 'AM', 'PM', 'T'))
            if has_time and (parsed.hour != 0 or parsed.minute != 0 or ':' in s_clean):
                return parsed.strftime("%Y-%m-%d %H:%M")
            return parsed.strftime("%Y-%m-%d")
        except Exception:
            from tournament.services.llm_wikipedia_scout import LLMWikipediaScout
            iso_p = LLMWikipediaScout._parse_date_string(s_clean)
            if iso_p:
                if time_val and ':' in str(time_val):
                    return f"{iso_p} {str(time_val).strip()}"
                return iso_p
            return s

    @classmethod
    def build_matches_knockout_segment(
        cls,
        audit_data: Optional[Dict[str, Any]] = None,
        groups_segment: Optional[GroupsAndTeamsSegment] = None,
        tournament_name: str = "",
        sport: str = "Football",
        tournament_meta: Optional[Dict[str, Any]] = None,
    ) -> MatchesAndKnockoutSegment:
        """
        Parses confirmed fixtures from audit data or leverages Gemini AI to research official match schedules & knockout trees
        using full tournament metadata and multi-sport intelligence.
        """
        audit = dict(audit_data or {})
        raw_fixtures = (
            audit.get("group_matches")
            or audit.get("fixtures")
            or audit.get("fixtures_sample")
            or []
        )
        raw_knockouts = (
            audit.get("knockout_bracket")
            or audit.get("knockout_stages")
            or []
        )
        raw_advancement = (
            audit.get("advancement_fixtures")
            or audit.get("knockout_mapping_sample")
            or []
        )

        # 0. Gemini AI Intelligence Enrichment
        # If the draw is not completed, or real teams are not confirmed, or if we ALREADY have
        # confirmed fixtures parsed from Wikipedia, skip querying Gemini to save 15-30s of latency.
        has_real_teams = bool(groups_segment and groups_segment.has_real_teams)
        is_draw_completed = bool(audit.get("draw_completed") and has_real_teams)
        already_has_fixtures = bool(raw_fixtures and len(raw_fixtures) >= 4)

        from tournament.services.gemini_scout_service import GeminiScoutService
        if GeminiScoutService.is_available() and tournament_name and is_draw_completed and not already_has_fixtures:
            try:
                gemini_matches = GeminiScoutService.scout_matches_and_knockout(
                    tournament_name=tournament_name,
                    sport=sport,
                    groups_data=[g.model_dump() for g in groups_segment.groups] if groups_segment else None,
                    wikipedia_context=str(audit.get("raw_text", ""))[:4000],
                    tournament_meta=tournament_meta,
                ) or {}

                g_fixtures = gemini_matches.get("group_matches") or gemini_matches.get("fixtures") or []
                if g_fixtures and (not raw_fixtures or len(raw_fixtures) < len(g_fixtures)):
                    raw_fixtures = g_fixtures
                    audit["fixtures"] = raw_fixtures
                    audit["group_matches"] = raw_fixtures

                g_knockouts = gemini_matches.get("knockout_bracket") or gemini_matches.get("knockout_stages") or []
                if g_knockouts and (not raw_knockouts or len(raw_knockouts) < len(g_knockouts)):
                    raw_knockouts = g_knockouts
                    audit["knockout_stages"] = raw_knockouts
                    audit["knockout_bracket"] = raw_knockouts

                g_adv = gemini_matches.get("advancement_fixtures") or gemini_matches.get("knockout_mapping_sample") or []
                if g_adv and (not raw_advancement or len(raw_advancement) < len(g_adv)):
                    raw_advancement = g_adv
                    audit["advancement_fixtures"] = raw_advancement

                if "fixtures_completed" in gemini_matches:
                    audit["fixtures_completed"] = gemini_matches["fixtures_completed"]
            except Exception as e:
                logger.warning("MatchesKnockoutAgent: Gemini matches scout error: %s", e)

        # Build team badge lookup cache from groups segment
        team_cache: Dict[str, Dict[str, Any]] = {}
        if groups_segment and groups_segment.groups:
            for g in groups_segment.groups:
                for t in g.teams:
                    team_cache[t.name.strip()] = {
                        "code": t.code or "",
                        "flag_url": t.flag_url or "",
                        "emblem_url": t.emblem_url or "",
                        "is_placeholder": t.is_placeholder,
                    }

        from tournament.services.team_badge_service import TeamBadgeService

        def _resolve_team_meta(name_str: str) -> Dict[str, Any]:
            if not name_str or not isinstance(name_str, str):
                return {"code": "", "flag_url": "", "emblem_url": "", "is_placeholder": True}
            clean = name_str.strip()
            if clean in team_cache:
                return team_cache[clean]

            # Instant 0ms check for bracket slots / match winners / placeholders
            if TeamBadgeService.is_placeholder(clean):
                ph_meta = {"code": "", "flag_url": "", "emblem_url": "", "is_placeholder": True}
                team_cache[clean] = ph_meta
                return ph_meta

            badge_res = TeamBadgeService.resolve_team_badge(
                clean, sport=sport, tournament_name=tournament_name, use_gemini_fallback=False
            )
            is_ph = badge_res.is_placeholder or TeamBadgeService.is_placeholder(clean)
            c_code = (badge_res.code or "").lower()
            f_url = badge_res.flag_url or (f"https://flagcdn.com/w40/{c_code}.png" if len(c_code) == 2 else "")
            meta = {
                "code": c_code,
                "flag_url": f_url,
                "emblem_url": badge_res.emblem_url or "",
                "is_placeholder": is_ph,
            }
            team_cache[clean] = meta
            return meta

        # Snapping helper: if candidate has venue or suffix appended (e.g. "Sweden Hakamets"), snap to known group team
        known_teams_set = list(team_cache.keys())
        def _snap_to_known_team(name: str) -> str:
            if not name or name in team_cache:
                return name
            for kt in sorted(known_teams_set, key=len, reverse=True):
                if name.lower().startswith(kt.lower() + " ") or name.lower().startswith(kt.lower() + "-"):
                    return kt
            return name

        # 1. Group Matches vs Knockout Matches Separation
        group_matches: List[GroupMatchEntry] = []
        extra_knockout_matches: List[Dict[str, Any]] = []
        seen_group_fixtures: Set[Tuple[str, str, str]] = set()
        
        # If the official draw has not taken place yet, reject raw fixtures from past editions/hallucinations
        if not is_draw_completed:
            raw_fixtures = []

        if raw_fixtures:
            for idx, f in enumerate(raw_fixtures, start=1):
                if isinstance(f, dict):
                    h_raw = (f.get("home_team") or f.get("home") or "").strip()
                    a_raw = (f.get("away_team") or f.get("away") or "").strip()
                    h_team = _snap_to_known_team(h_raw)
                    a_team = _snap_to_known_team(a_raw)
                    stage_raw = (f.get("stage_or_group") or f.get("group") or "Group Stage").strip()

                    # Filter out non-matches, empty opposing teams, or table rank artifacts (e.g. '4th', '6th', 'as Yugoslavia')
                    if not h_team or not a_team or h_team in ["–", "-", "—", "N/A", "TBD", "TBC"] and a_team in ["–", "-", "—", "N/A", "TBD", "TBC"]:
                        continue
                    if a_team in ["–", "-", "—", "N/A", ""]:
                        continue
                    if h_team in ["–", "-", "—", "N/A", ""]:
                        continue
                    if re.match(r'^\d+(?:st|nd|rd|th)$', h_team, re.I) or re.match(r'^\d+(?:st|nd|rd|th)$', a_team, re.I):
                        continue
                    if h_team.lower().startswith("as ") or a_team.lower().startswith("as "):
                        continue

                    # Sanitize stage name: remove non-match suffixes (criteria, ranking, seeding, tiebreakers, etc.)
                    stage_clean = re.sub(r'\s*-\s*(?:criteria.*|ranking.*|seeding.*|pots.*|tiebreaker.*|overview.*|format.*)$', '', stage_raw, flags=re.I).strip()
                    if not stage_clean:
                        stage_clean = "Group Stage"

                    # Detect if fixture is a knockout / playoff / bracket match
                    is_explicit_group_stage = bool(re.match(r'^(?:Group|Grupp|Pool|Division|Zone)\s+[A-Z0-9]+$', stage_clean, re.I))
                    is_ko_stage = bool(re.search(r'\b(?:final|finals|semi|quarter|play[\s\-]off|bracket|knock[\s\-]out|3rd\s*place|third\s*place|round\s*of\s*\d+|placement|\d+(?:st|nd|rd|th)[–\-]\d+(?:st|nd|rd|th))\b', stage_clean, re.I))
                    h_is_winner_ph = bool(re.search(r'\b(?:winner|loser|runner-up)\s+(?:match|m\d+|game|qf\d*|sf\d*)\b', h_team, re.I))
                    a_is_winner_ph = bool(re.search(r'\b(?:winner|loser|runner-up)\s+(?:match|m\d+|game|qf\d*|sf\d*)\b', a_team, re.I))

                    if is_ko_stage or (not is_explicit_group_stage and (h_is_winner_ph or a_is_winner_ph)):
                        # Route bracket fixture to knockout list rather than group matches
                        extra_knockout_matches.append({
                            "stage": stage_clean,
                            "home_team": h_team,
                            "away_team": a_team,
                            "date_time": f.get("date_time") or f.get("date"),
                            "venue": f.get("venue") or "",
                        })
                        continue

                    h_meta = _resolve_team_meta(h_team)
                    a_meta = _resolve_team_meta(a_team)

                    # Deduplicate: Avoid duplicate fixture entries within the same group
                    fixture_key = (stage_clean.lower(), h_team.strip().lower(), a_team.strip().lower())
                    if fixture_key in seen_group_fixtures:
                        continue
                    seen_group_fixtures.add(fixture_key)

                    h_code = str(f.get("home_team_code") or h_meta["code"]).lower()
                    h_flag = f.get("home_team_flag_url") or h_meta["flag_url"] or (f"https://flagcdn.com/w40/{h_code}.png" if len(h_code) == 2 else "")
                    a_code = str(f.get("away_team_code") or a_meta["code"]).lower()
                    a_flag = f.get("away_team_flag_url") or a_meta["flag_url"] or (f"https://flagcdn.com/w40/{a_code}.png" if len(a_code) == 2 else "")

                    dt_raw = f.get("date_time") or f.get("date")
                    dt_clean = cls._normalize_match_date(dt_raw, f.get("time"))

                    group_matches.append(GroupMatchEntry(
                        match_number=len(group_matches) + 1,
                        stage_or_group=stage_clean,
                        home_team=h_team,
                        away_team=a_team,
                        home_team_code=h_code,
                        home_team_flag_url=h_flag,
                        home_team_emblem_url=f.get("home_team_emblem_url") or h_meta["emblem_url"],
                        away_team_code=a_code,
                        away_team_flag_url=a_flag,
                        away_team_emblem_url=f.get("away_team_emblem_url") or a_meta["emblem_url"],
                        date_time=dt_clean,
                        venue=f.get("venue") or "",
                        is_placeholder=bool(f.get("is_placeholder", False)) or h_meta["is_placeholder"] or a_meta["is_placeholder"],
                    ))

        # Fallback: Generate round-robin match fixtures ONLY when draw is officially confirmed AND real groups exist
        # Strictly reject single un-drawn groups of >8 teams (which are lists of qualified nations, not a drawn group)
        can_generate_rr = bool(
            groups_segment
            and groups_segment.groups
            and groups_segment.has_real_teams
            and audit.get("draw_completed")
            and (len(groups_segment.groups) >= 2 or (len(groups_segment.groups) == 1 and len(groups_segment.groups[0].teams) <= 6))
            and all(3 <= len(g.teams) <= 8 for g in groups_segment.groups)
        )
        if not group_matches and can_generate_rr:
            match_num = 1
            for g in groups_segment.groups:
                t_list = g.teams
                n_teams = len(t_list)
                for i in range(n_teams):
                    for j in range(i + 1, n_teams):
                        h_team = t_list[i].name
                        a_team = t_list[j].name
                        h_meta = _resolve_team_meta(h_team)
                        a_meta = _resolve_team_meta(a_team)

                        h_code = str(t_list[i].code or h_meta["code"]).lower()
                        h_flag = t_list[i].flag_url or h_meta["flag_url"] or (f"https://flagcdn.com/w40/{h_code}.png" if len(h_code) == 2 else "")
                        a_code = str(t_list[j].code or a_meta["code"]).lower()
                        a_flag = t_list[j].flag_url or a_meta["flag_url"] or (f"https://flagcdn.com/w40/{a_code}.png" if len(a_code) == 2 else "")

                        group_matches.append(GroupMatchEntry(
                            match_number=match_num,
                            stage_or_group=g.name,
                            home_team=h_team,
                            away_team=a_team,
                            home_team_code=h_code,
                            home_team_flag_url=h_flag,
                            home_team_emblem_url=t_list[i].emblem_url or h_meta["emblem_url"],
                            away_team_code=a_code,
                            away_team_flag_url=a_flag,
                            away_team_emblem_url=t_list[j].emblem_url or a_meta["emblem_url"],
                            is_placeholder=t_list[i].is_placeholder or t_list[j].is_placeholder or h_meta["is_placeholder"] or a_meta["is_placeholder"],
                        ))
                        match_num += 1

        # 2. Advancement Fixtures
        advancement_fixtures: List[AdvancementFixtureEntry] = []
        if raw_advancement:
            for adv in raw_advancement:
                if isinstance(adv, dict):
                    advancement_fixtures.append(AdvancementFixtureEntry(
                        match_code=adv.get("match_code", ""),
                        stage_name=adv.get("stage") or adv.get("stage_name") or "Slutspel",
                        source_home=adv.get("home_placeholder") or adv.get("source_home") or "",
                        source_away=adv.get("away_placeholder") or adv.get("source_away") or "",
                    ))

        # 3. Knockout Bracket Tree
        knockout_bracket: List[KnockoutStageEntry] = []
        if raw_knockouts:
            for r_idx, ks in enumerate(raw_knockouts, start=1):
                s_name = ks.get("stage_name") if isinstance(ks, dict) else str(ks)
                m_list = ks.get("matches", []) if isinstance(ks, dict) else []
                r_order = ks.get("round_order", r_idx) if isinstance(ks, dict) else r_idx

                match_entries: List[KnockoutMatchEntry] = []
                for m in m_list:
                    if isinstance(m, dict):
                        h_team = m.get("home_team") or m.get("home_source") or ""
                        a_team = m.get("away_team") or m.get("away_source") or ""
                        h_meta = _resolve_team_meta(h_team)
                        a_meta = _resolve_team_meta(a_team)

                        h_code = str(m.get("home_team_code") or h_meta["code"]).lower()
                        h_flag = m.get("home_team_flag_url") or h_meta["flag_url"] or (f"https://flagcdn.com/w40/{h_code}.png" if len(h_code) == 2 else "")
                        a_code = str(m.get("away_team_code") or a_meta["code"]).lower()
                        a_flag = m.get("away_team_flag_url") or a_meta["flag_url"] or (f"https://flagcdn.com/w40/{a_code}.png" if len(a_code) == 2 else "")

                        k_dt_raw = m.get("date_time") or m.get("date")
                        k_dt_clean = cls._normalize_match_date(k_dt_raw, m.get("time"))

                        match_entries.append(KnockoutMatchEntry(
                            match_code=m.get("match_code", ""),
                            stage_name=s_name,
                            home_team=h_team,
                            away_team=a_team,
                            home_team_code=h_code,
                            home_team_flag_url=h_flag,
                            home_team_emblem_url=m.get("home_team_emblem_url") or h_meta["emblem_url"],
                            away_team_code=a_code,
                            away_team_flag_url=a_flag,
                            away_team_emblem_url=m.get("away_team_emblem_url") or a_meta["emblem_url"],
                            winner_to=m.get("winner_to"),
                            date_time=k_dt_clean,
                            venue=m.get("venue", ""),
                        ))

                knockout_bracket.append(KnockoutStageEntry(
                    stage_name=s_name,
                    round_order=r_order,
                    matches=match_entries,
                ))

        # 3. Dynamic Knockout Bracket Tree Construction
        from tournament.services.format_blueprint_service import FormatBlueprintService
        canon_bp = FormatBlueprintService.get_canonical_blueprint(tournament_name, sport)

        t_name_lower = str(tournament_name or "").lower()
        sport_lower = str(sport or "").lower()
        groups_count = groups_segment.groups_count if groups_segment else 0
        teams_count = groups_segment.teams_count if groups_segment else 0

        # Check if canonical blueprint has explicit pre-wired knockout stages (e.g. Euro qualifying play-offs)
        if canon_bp and canon_bp.get("knockout_stages"):
            canon_stages: List[KnockoutStageEntry] = []
            for r_idx, ks in enumerate(canon_bp["knockout_stages"], start=1):
                s_name = ks.get("stage_name", f"Stage {r_idx}")
                m_list = []
                for m in ks.get("matches", []):
                    h_m = _resolve_team_meta(m.get("home_team", ""))
                    a_m = _resolve_team_meta(m.get("away_team", ""))
                    m_list.append(KnockoutMatchEntry(
                        match_code=m.get("match_code", ""),
                        stage_name=s_name,
                        home_team=m.get("home_team", ""),
                        away_team=m.get("away_team", ""),
                        home_team_code=h_m["code"],
                        home_team_flag_url=h_m["flag_url"],
                        home_team_emblem_url=h_m["emblem_url"],
                        away_team_code=a_m["code"],
                        away_team_flag_url=a_m["flag_url"],
                        away_team_emblem_url=a_m["emblem_url"],
                        winner_to=m.get("winner_to"),
                    ))
                canon_stages.append(KnockoutStageEntry(
                    stage_name=s_name,
                    round_order=r_idx,
                    matches=m_list,
                ))
            # Build Pre-Qualifying Stage matches (e.g. UEFA Nations League QF two-legged ties)
            from tournament.schemas.tournament_prospect_schema import PreQualifyingMatchEntry
            raw_pre_qual = audit.get("pre_qualifying_matches") or (canon_bp.get("pre_qualifying_matches") if canon_bp else []) or []
            pre_qualifying_matches_early: List[PreQualifyingMatchEntry] = []
            for idx_pq, pq in enumerate(raw_pre_qual, start=1):
                if not isinstance(pq, dict):
                    continue
                h_pq = (pq.get("home_team") or "").strip()
                a_pq = (pq.get("away_team") or "").strip()
                if not h_pq or not a_pq:
                    continue
                h_m = _resolve_team_meta(h_pq)
                a_m = _resolve_team_meta(a_pq)
                pre_qualifying_matches_early.append(PreQualifyingMatchEntry(
                    match_code=pq.get("match_code") or f"PQ_{idx_pq}",
                    tie_code=pq.get("tie_code") or "",
                    leg=int(pq.get("leg") or 1),
                    stage_name=pq.get("stage_name") or "Pre-Qualifying",
                    home_team=h_pq,
                    away_team=a_pq,
                    home_team_code=pq.get("home_team_code") or h_m["code"],
                    home_team_flag_url=pq.get("home_team_flag_url") or h_m["flag_url"],
                    home_team_emblem_url=pq.get("home_team_emblem_url") or h_m["emblem_url"],
                    away_team_code=pq.get("away_team_code") or a_m["code"],
                    away_team_flag_url=pq.get("away_team_flag_url") or a_m["flag_url"],
                    away_team_emblem_url=pq.get("away_team_emblem_url") or a_m["emblem_url"],
                    date_time=cls._normalize_match_date(pq.get("date_time") or pq.get("date"), pq.get("time")),
                    venue=pq.get("venue") or "",
                    winner_to=pq.get("winner_to"),
                    loser_to=pq.get("loser_to"),
                    is_two_legged=bool(pq.get("is_two_legged", True)),
                ))

            if canon_stages:
                has_real_teams = bool(groups_segment and groups_segment.has_real_teams)
                draw_is_done = bool((audit.get("draw_completed") or has_real_teams) and has_real_teams)
                non_placeholder_gm = sum(1 for m in group_matches if not m.is_placeholder)
                fixtures_completed = bool(
                    draw_is_done
                    and group_matches
                    and (
                        not any(m.is_placeholder for m in group_matches)
                        or (pre_qualifying_matches_early and non_placeholder_gm >= max(4, len(group_matches) // 2))
                    )
                )
                actual_listed_matches = len(pre_qualifying_matches_early) + len(group_matches) + sum(len(stage.matches) for stage in canon_stages)
                return MatchesAndKnockoutSegment(
                    total_matches=actual_listed_matches,
                    fixtures_completed=fixtures_completed,
                    pre_qualifying_matches=pre_qualifying_matches_early,
                    group_matches=group_matches,
                    advancement_fixtures=advancement_fixtures,
                    knockout_bracket=canon_stages,
                )

        # Determine target starting round and stages
        stages_to_add: List[str] = []
        if canon_bp and canon_bp.get("knockout_rules", {}).get("starting_round"):
            start_r = canon_bp["knockout_rules"]["starting_round"]
            if start_r in ["Play-off", "Play-offs", "Slutspelskval"]:
                stages_to_add = ["Play-off", "Quarterfinals", "Semifinals", "Final"]
            elif start_r == "Quarterfinals":
                stages_to_add = ["Quarterfinals", "Semifinals", "Final"]
            elif start_r == "Round of 16":
                stages_to_add = ["Round of 16", "Quarterfinals", "Semifinals", "Final"]
            elif start_r == "Round of 32":
                stages_to_add = ["Round of 32", "Round of 16", "Quarterfinals", "Semifinals", "Final"]
            elif start_r == "Semifinals":
                stages_to_add = ["Semifinals", "Final"]
        elif raw_knockouts and any(ks.get("matches") for ks in raw_knockouts if isinstance(ks, dict)):
            # Retain stages if explicit matches are already populated from audit
            stages_to_add = [ks.get("stage_name") for ks in raw_knockouts if isinstance(ks, dict) and ks.get("stage_name")]

        if not stages_to_add:
            # Format-specific stage resolution
            if "nations league" in t_name_lower:
                # UEFA Nations League League A Finals: 4 groups of League A -> Top 2 -> QF -> SF -> Final
                stages_to_add = ["Quarterfinals", "Semifinals", "Final"]
            elif "handball" in sport_lower or "handboll" in sport_lower:
                # Handball: Preliminary -> Main Round -> QF -> SF -> Final
                stages_to_add = ["Quarterfinals", "Semifinals", "Final"]
            elif "floorball" in sport_lower or "innebandy" in sport_lower:
                # Floorball: Groups A/B/C/D -> Play-off -> QF -> SF -> Final
                stages_to_add = ["Play-off", "Quarterfinals", "Semifinals", "Final"]
            elif groups_count >= 12 or teams_count >= 48:
                stages_to_add = ["Round of 32", "Round of 16", "Quarterfinals", "Semifinals", "Final"]
            elif groups_count >= 6 or (20 <= teams_count <= 36):
                stages_to_add = ["Round of 16", "Quarterfinals", "Semifinals", "Final"]
            elif groups_count >= 3 or (8 <= teams_count <= 20):
                stages_to_add = ["Quarterfinals", "Semifinals", "Final"]
            else:
                stages_to_add = ["Semifinals", "Final"]

        # 3rd place match (Bronsmatch) rule detection:
        # Standard in almost all Olympic and International World Championships (FIFA World Cup, FIBA, IIHF, IHF, FIVB, IFF, WCF, Rugby World Cup, AFCON, Copa America, Nations League),
        # but NOT in UEFA Euro senior finals (abolished after 1980) or Cricket World Cups.
        is_uefa_euro_final = ("euro" in t_name_lower or "em" in t_name_lower) and "qualif" not in t_name_lower and "kval" not in t_name_lower and "u19" not in t_name_lower and "u21" not in t_name_lower and "handball" not in sport_lower and "hockey" not in sport_lower
        is_cricket = "cricket" in sport_lower

        has_bronze = bool(
            not is_uefa_euro_final
            and not is_cricket
            and (
                (canon_bp and canon_bp.get("knockout_rules", {}).get("has_third_place_match"))
                or audit.get("has_third_place_match")
                or ("world cup" in t_name_lower or "world championship" in t_name_lower or " vm" in t_name_lower)
                or ("fiba" in t_name_lower or "basketball" in sport_lower)
                or ("handball" in sport_lower or "handboll" in sport_lower)
                or ("ice hockey" in sport_lower or "ishockey" in sport_lower or "iihf" in t_name_lower)
                or ("floorball" in sport_lower or "innebandy" in sport_lower)
                or ("volleyball" in sport_lower or "volleyboll" in sport_lower or "fivb" in t_name_lower)
                or ("curling" in sport_lower)
                or ("rugby" in sport_lower)
                or ("netball" in sport_lower)
                or ("nations league" in t_name_lower)
                or ("afcon" in t_name_lower or "africa cup" in t_name_lower)
                or ("copa am" in t_name_lower)
                or ("olympic" in t_name_lower or "olymp" in t_name_lower)
            )
        )

        # Build clean knockout stages and wire matches sequentially
        knockout_bracket: List[KnockoutStageEntry] = []
        raw_groups_list = groups_segment.groups if groups_segment and groups_segment.groups else []
        populated_groups = [g for g in raw_groups_list if getattr(g, "teams", None)]
        group_names = [g.name for g in (populated_groups or raw_groups_list)]

        prev_stage_matches: List[KnockoutMatchEntry] = []

        for r_idx, s_name in enumerate(stages_to_add, start=1):
            s_name_lower = s_name.lower()
            match_entries: List[KnockoutMatchEntry] = []

            # Check if this is the FIRST knockout round of the tournament
            if r_idx == 1:
                if "play-off" in s_name_lower or "playoff" in s_name_lower or "slutspelskval" in s_name_lower:
                    po_pairs = [("3A", "2D", "QF_4"), ("4A", "1D", "QF_3"), ("3B", "2C", "QF_2"), ("4B", "1C", "QF_1")]
                    for m_idx, (h_p, a_p, w_to) in enumerate(po_pairs, start=1):
                        match_entries.append(KnockoutMatchEntry(
                            match_code=f"PO_{m_idx}",
                            stage_name=s_name,
                            home_team=h_p,
                            away_team=a_p,
                            winner_to=w_to,
                        ))
                else:
                    pairings = build_first_round_pairings(s_name, group_names)
                    if "round of 32" in s_name_lower or "32-dels" in s_name_lower:
                        prefix, next_prefix = "R32", "R16"
                    elif "round of 16" in s_name_lower or "åttondels" in s_name_lower or "8-del" in s_name_lower:
                        prefix, next_prefix = "R16", "QF"
                    elif "quarter" in s_name_lower or "kvart" in s_name_lower:
                        prefix, next_prefix = "QF", "SF"
                    elif "semi" in s_name_lower:
                        prefix, next_prefix = "SF", "FINAL"
                    else:
                        prefix, next_prefix = "FINAL", "Guld / Mästare"

                    for m_idx, (h_p, a_p) in enumerate(pairings, start=1):
                        if prefix == "FINAL":
                            m_code, w_to = "FINAL", "Guld / Mästare"
                        elif prefix == "SF":
                            m_code, w_to = f"SF_{m_idx}", "FINAL"
                        else:
                            m_code, w_to = f"{prefix}_{m_idx}", f"{next_prefix}_{(m_idx + 1) // 2}"
                        match_entries.append(KnockoutMatchEntry(
                            match_code=m_code,
                            stage_name=s_name,
                            home_team=h_p,
                            away_team=a_p,
                            winner_to=w_to,
                        ))
            else:
                # SUBSEQUENT STAGES: Strictly wire to the immediately preceding stage's match codes!
                if "round of 16" in s_name_lower or "åttondels" in s_name_lower:
                    for m_idx in range(1, 9):
                        p1_code = prev_stage_matches[2 * (m_idx - 1)].match_code if len(prev_stage_matches) >= 2 * m_idx else f"R32_{m_idx * 2 - 1}"
                        p2_code = prev_stage_matches[2 * (m_idx - 1) + 1].match_code if len(prev_stage_matches) >= 2 * m_idx else f"R32_{m_idx * 2}"
                        m_code = f"R16_{m_idx}"
                        match_entries.append(KnockoutMatchEntry(
                            match_code=m_code,
                            stage_name=s_name,
                            home_team=f"Vinnare {p1_code}",
                            away_team=f"Vinnare {p2_code}",
                            winner_to=f"QF_{(m_idx + 1) // 2}",
                        ))
                        # Update previous stage's winner_to
                        if len(prev_stage_matches) >= 2 * m_idx:
                            prev_stage_matches[2 * (m_idx - 1)].winner_to = m_code
                            prev_stage_matches[2 * (m_idx - 1) + 1].winner_to = m_code

                elif "quarter" in s_name_lower or "kvart" in s_name_lower:
                    if any("PO_" in m.match_code for m in prev_stage_matches):
                        # Floorball QF with Playoff Winners:
                        # QF1: 1A vs Vinnare PO_4
                        # QF2: 2A vs Vinnare PO_3
                        # QF3: 1B vs Vinnare PO_2
                        # QF4: 2B vs Vinnare PO_1
                        qf_floorball = [("1A", "Vinnare PO_4", "SF_1"), ("2A", "Vinnare PO_3", "SF_2"), ("1B", "Vinnare PO_2", "SF_1"), ("2B", "Vinnare PO_1", "SF_2")]
                        for m_idx, (h_p, a_p, w_to) in enumerate(qf_floorball, start=1):
                            match_entries.append(KnockoutMatchEntry(
                                match_code=f"QF_{m_idx}",
                                stage_name=s_name,
                                home_team=h_p,
                                away_team=a_p,
                                winner_to=w_to,
                            ))
                    else:
                        for m_idx in range(1, 5):
                            p1_code = prev_stage_matches[2 * (m_idx - 1)].match_code if len(prev_stage_matches) >= 2 * m_idx else f"M{m_idx * 2 - 1}"
                            p2_code = prev_stage_matches[2 * (m_idx - 1) + 1].match_code if len(prev_stage_matches) >= 2 * m_idx else f"M{m_idx * 2}"
                            m_code = f"QF_{m_idx}"
                            match_entries.append(KnockoutMatchEntry(
                                match_code=m_code,
                                stage_name=s_name,
                                home_team=f"Vinnare {p1_code}",
                                away_team=f"Vinnare {p2_code}",
                                winner_to=f"SF_{(m_idx + 1) // 2}",
                            ))
                            # Update previous stage's winner_to
                            if len(prev_stage_matches) >= 2 * m_idx:
                                prev_stage_matches[2 * (m_idx - 1)].winner_to = m_code
                                prev_stage_matches[2 * (m_idx - 1) + 1].winner_to = m_code

                elif "semi" in s_name_lower:
                    for m_idx in range(1, 3):
                        p1_code = prev_stage_matches[2 * (m_idx - 1)].match_code if len(prev_stage_matches) >= 2 * m_idx else f"QF_{m_idx * 2 - 1}"
                        p2_code = prev_stage_matches[2 * (m_idx - 1) + 1].match_code if len(prev_stage_matches) >= 2 * m_idx else f"QF_{m_idx * 2}"
                        m_code = f"SF_{m_idx}"
                        match_entries.append(KnockoutMatchEntry(
                            match_code=m_code,
                            stage_name=s_name,
                            home_team=f"Vinnare {p1_code}",
                            away_team=f"Vinnare {p2_code}",
                            winner_to="FINAL",
                        ))
                        # Update previous stage's winner_to
                        if len(prev_stage_matches) >= 2 * m_idx:
                            prev_stage_matches[2 * (m_idx - 1)].winner_to = m_code
                            prev_stage_matches[2 * (m_idx - 1) + 1].winner_to = m_code

                elif "final" in s_name_lower:
                    p1_code = prev_stage_matches[0].match_code if len(prev_stage_matches) >= 1 else "SF_1"
                    p2_code = prev_stage_matches[1].match_code if len(prev_stage_matches) >= 2 else "SF_2"

                    # Generate 3rd Place Match (Bronsmatch) if supported by tournament rules
                    if has_bronze and len(prev_stage_matches) >= 2:
                        bronze_match = KnockoutMatchEntry(
                            match_code="3RD_PLACE",
                            stage_name="Match om 3:e pris",
                            home_team=f"Förlorare {p1_code}",
                            away_team=f"Förlorare {p2_code}",
                            winner_to="Brons / 3:e plats",
                        )
                        h_bm = _resolve_team_meta(bronze_match.home_team)
                        a_bm = _resolve_team_meta(bronze_match.away_team)
                        bronze_match.home_team_code = h_bm["code"]
                        bronze_match.home_team_flag_url = h_bm["flag_url"]
                        bronze_match.home_team_emblem_url = h_bm["emblem_url"]
                        bronze_match.away_team_code = a_bm["code"]
                        bronze_match.away_team_flag_url = a_bm["flag_url"]
                        bronze_match.away_team_emblem_url = a_bm["emblem_url"]

                        knockout_bracket.append(KnockoutStageEntry(
                            stage_name="Match om 3:e pris",
                            round_order=r_idx,
                            matches=[bronze_match],
                        ))

                    m_code = "FINAL"
                    match_entries.append(KnockoutMatchEntry(
                        match_code=m_code,
                        stage_name=s_name,
                        home_team=f"Vinnare {p1_code}",
                        away_team=f"Vinnare {p2_code}",
                        winner_to="Guld / Mästare",
                    ))
                    if len(prev_stage_matches) >= 2:
                        prev_stage_matches[0].winner_to = m_code
                        prev_stage_matches[1].winner_to = m_code

            # Resolve team metadata & codes
            for m in match_entries:
                h_m = _resolve_team_meta(m.home_team)
                a_m = _resolve_team_meta(m.away_team)
                m.home_team_code = h_m["code"]
                m.home_team_flag_url = h_m["flag_url"]
                m.home_team_emblem_url = h_m["emblem_url"]
                m.away_team_code = a_m["code"]
                m.away_team_flag_url = a_m["flag_url"]
                m.away_team_emblem_url = a_m["emblem_url"]

            knockout_bracket.append(KnockoutStageEntry(
                stage_name=s_name,
                round_order=r_idx,
                matches=match_entries,
            ))
            prev_stage_matches = match_entries

        # Build Pre-Qualifying Stage matches (e.g. UEFA Nations League QF two-legged ties)
        from tournament.schemas.tournament_prospect_schema import PreQualifyingMatchEntry
        from tournament.services.format_blueprint_service import FormatBlueprintService
        canon_bp_pre = FormatBlueprintService.get_canonical_blueprint(tournament_name, sport) or {}
        raw_pre_qual = audit.get("pre_qualifying_matches") or canon_bp_pre.get("pre_qualifying_matches") or []
        pre_qualifying_matches: List[PreQualifyingMatchEntry] = []
        for idx_pq, pq in enumerate(raw_pre_qual, start=1):
            if not isinstance(pq, dict):
                continue
            h_pq = (pq.get("home_team") or "").strip()
            a_pq = (pq.get("away_team") or "").strip()
            if not h_pq or not a_pq:
                continue
            h_m = _resolve_team_meta(h_pq)
            a_m = _resolve_team_meta(a_pq)
            pre_qualifying_matches.append(PreQualifyingMatchEntry(
                match_code=pq.get("match_code") or f"PQ_{idx_pq}",
                tie_code=pq.get("tie_code") or "",
                leg=int(pq.get("leg") or 1),
                stage_name=pq.get("stage_name") or "Pre-Qualifying",
                home_team=h_pq,
                away_team=a_pq,
                home_team_code=pq.get("home_team_code") or h_m["code"],
                home_team_flag_url=pq.get("home_team_flag_url") or h_m["flag_url"],
                home_team_emblem_url=pq.get("home_team_emblem_url") or h_m["emblem_url"],
                away_team_code=pq.get("away_team_code") or a_m["code"],
                away_team_flag_url=pq.get("away_team_flag_url") or a_m["flag_url"],
                away_team_emblem_url=pq.get("away_team_emblem_url") or a_m["emblem_url"],
                date_time=cls._normalize_match_date(pq.get("date_time") or pq.get("date"), pq.get("time")),
                venue=pq.get("venue") or "",
                winner_to=pq.get("winner_to"),
                loser_to=pq.get("loser_to"),
                is_two_legged=bool(pq.get("is_two_legged", True)),
            ))

        has_real_teams = bool(groups_segment and groups_segment.has_real_teams)
        draw_is_done = bool(
            (audit.get("draw_completed") or has_real_teams)
            and has_real_teams
        )
        non_placeholder_group_matches = sum(1 for m in group_matches if not m.is_placeholder)
        fixtures_completed = bool(
            draw_is_done
            and group_matches
            and (
                not any(m.is_placeholder for m in group_matches)
                or (pre_qualifying_matches and non_placeholder_group_matches >= max(4, len(group_matches) // 2))
            )
        )

        # Calculate theoretical matches if fixtures are just a sample
        theoretical_group_matches = 0
        if groups_segment and not fixtures_completed:
            for g in groups_segment.groups:
                t_count = len(g.teams)
                if t_count >= 2:
                    theoretical_group_matches += (t_count * (t_count - 1)) // 2

        ko_count = sum(len(stage.matches) for stage in knockout_bracket)
        pq_count = len(pre_qualifying_matches)
        actual_listed_matches = pq_count + len(group_matches) + ko_count
        total_matches_count = max(actual_listed_matches, pq_count + theoretical_group_matches + ko_count)

        return MatchesAndKnockoutSegment(
            total_matches=total_matches_count,
            fixtures_completed=fixtures_completed,
            pre_qualifying_matches=pre_qualifying_matches,
            group_matches=group_matches,
            advancement_fixtures=advancement_fixtures,
            knockout_bracket=knockout_bracket,
        )
