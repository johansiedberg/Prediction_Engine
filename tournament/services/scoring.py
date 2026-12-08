def calc_pred_points_detail(pred, match, point_system=None):
    if not pred or not match or match.home_goals is None or match.away_goals is None:
        return {
            'total': 0, 'correct_1x2': False, 'pts_1x2': 0,
            'correct_home': False, 'pts_home': 0,
            'correct_away': False, 'pts_away': 0,
            'correct_tot_goals': False, 'pts_tot_goals': 0,
            'exact_score': False,
            'sign_str': '-',
            'pred_sign_str': '-',
            'diff_margin': 0,
            'pred_diff_margin': 0,
            'correct_diff_margin': False,
        }
    
    pts_1x2_val = point_system.match_correct_1x2 if point_system else 3
    pts_team_val = point_system.match_correct_goals_per_team if point_system else 3
    pts_tot_val = point_system.match_correct_total_goals if point_system else 1

    p_home, p_away = pred.home_goals, pred.away_goals
    m_home, m_away = match.home_goals, match.away_goals

    p_res = '1' if p_home > p_away else ('X' if p_home == p_away else '2')
    m_res = '1' if m_home > m_away else ('X' if m_home == m_away else '2')

    c_1x2 = (p_res == m_res)
    c_home = (p_home == m_home)
    c_away = (p_away == m_away)
    c_tot = ((p_home + p_away) == (m_home + m_away))
    exact = (c_home and c_away)

    pts_1x2 = pts_1x2_val if c_1x2 else 0
    pts_home = pts_team_val if c_home else 0
    pts_away = pts_team_val if c_away else 0
    pts_tot_goals = pts_tot_val if c_tot else 0

    total = pts_1x2 + pts_home + pts_away + pts_tot_goals

    return {
        'total': total,
        'correct_1x2': c_1x2,
        'pts_1x2': pts_1x2,
        'correct_home': c_home,
        'pts_home': pts_home,
        'correct_away': c_away,
        'pts_away': pts_away,
        'correct_tot_goals': c_tot,
        'pts_tot_goals': pts_tot_goals,
        'exact_score': exact,
        'sign_str': m_res,
        'pred_sign_str': p_res,
        'diff_margin': m_home - m_away,
        'pred_diff_margin': p_home - p_away,
        'correct_diff_margin': (m_home - m_away) == (p_home - p_away)
    }

def calc_pred_points(pred, match, point_system=None):
    if not pred or not match or match.home_goals is None or match.away_goals is None:
        return 0
    pts_1x2 = point_system.match_correct_1x2 if point_system else 3
    pts_team = point_system.match_correct_goals_per_team if point_system else 3
    pts_tot = point_system.match_correct_total_goals if point_system else 1

    total = 0
    p_home, p_away = pred.home_goals, pred.away_goals
    m_home, m_away = match.home_goals, match.away_goals

    p_res = 1 if p_home > p_away else ('X' if p_home == p_away else 2)
    m_res = 1 if m_home > m_away else ('X' if m_home == m_away else 2)
    if p_res == m_res:
        total += pts_1x2
    if p_home == m_home:
        total += pts_team
    if p_away == m_away:
        total += pts_team
    if (p_home + p_away) == (m_home + m_away):
        total += pts_tot
    return total


def get_knockout_stage_point_value(stage_name: str, point_system=None) -> int:
    """Returns the point value for correctly predicting a team qualifying through a knockout stage."""
    if not stage_name:
        return 3
    s_lower = stage_name.lower()
    if 'bronze' in s_lower or 'brons' in s_lower or '3' in s_lower or 'tredje' in s_lower:
        return point_system.knockout_bronze_match if point_system else 10
    elif '8' in s_lower or 'åttondel' in s_lower or '16' in s_lower:
        return point_system.knockout_round_of_16 if point_system else 3
    elif '32' in s_lower or 'sextondel' in s_lower:
        return getattr(point_system, 'knockout_round_of_32', 2) if point_system else 2
    elif 'kvart' in s_lower or 'quarter' in s_lower or 'qf' in s_lower or '4' in s_lower:
        return point_system.knockout_quarterfinal if point_system else 4
    elif 'semi' in s_lower:
        return point_system.knockout_semifinal if point_system else 5
    elif 'final' in s_lower or 'guld' in s_lower:
        return point_system.knockout_final if point_system else 8
    return 3


def get_third_place_qualifying_point_value(point_system=None) -> int:
    """Returns the point value for correctly predicting a team qualifying from third-place / runner-up ranking tables."""
    if point_system and hasattr(point_system, 'qualifying_table_team_qualified') and point_system.qualifying_table_team_qualified > 0:
        return point_system.qualifying_table_team_qualified
    return point_system.knockout_qualified_third if point_system else 2


def evaluate_knockout_prediction_match(
    match,
    pred,
    user_predictions_dict,
    actual_stage_qualifiers,
    val_stage_pts,
    is_all_groups_finished,
    tournament_team_names,
    point_system=None,
    is_actual_knockout=False,
):
    """
    Evaluates a knockout match prediction for a player:
    1. Determines whether the matchup is defined and whether both teams predicted match the actual teams.
    2. Computes the match score prediction points (zeroed if wrong teams played in the matchup).
    3. Evaluates stage advancement bonus points if the predicted winner is among the actual stage qualifiers.
    Returns a dict with breakdown and total points.
    """
    if is_actual_knockout:
        act_home = match.get_actual_home_team_info()
        act_away = match.get_actual_away_team_info()
        pred_home = match.get_actual_home_team_info(user_predictions_dict)
        pred_away = match.get_actual_away_team_info(user_predictions_dict)
    else:
        act_home = match.get_home_team_info()
        act_away = match.get_away_team_info()
        pred_home = match.get_home_team_info(user_predictions_dict)
        pred_away = match.get_away_team_info(user_predictions_dict)

    act_home_name = act_home['name'] if (act_home and act_home['name'] != '-') else None
    act_away_name = act_away['name'] if (act_away and act_away['name'] != '-') else None

    pred_home_name = pred_home['name'] if (pred_home and pred_home['name'] != '-') else None
    pred_away_name = pred_away['name'] if (pred_away and pred_away['name'] != '-') else None

    # Matchup check can only be performed once all group matches are done AND both actual teams are determined
    is_actual_home_defined = bool(act_home_name and act_home_name in tournament_team_names)
    is_actual_away_defined = bool(act_away_name and act_away_name in tournament_team_names)
    is_matchup_defined = bool(is_all_groups_finished and is_actual_home_defined and is_actual_away_defined)

    if is_matchup_defined:
        home_team_correct = bool(act_home_name and pred_home_name and act_home_name == pred_home_name)
        away_team_correct = bool(act_away_name and pred_away_name and act_away_name == pred_away_name)
        both_teams_correct = home_team_correct and away_team_correct
    else:
        home_team_correct = False
        away_team_correct = False
        both_teams_correct = False

    raw_detail = calc_pred_points_detail(pred, match, point_system)
    if is_matchup_defined and not both_teams_correct:
        detail = {
            'total': 0, 'correct_1x2': False, 'pts_1x2': 0,
            'correct_home': False, 'pts_home': 0,
            'correct_away': False, 'pts_away': 0,
            'correct_tot_goals': False, 'pts_tot_goals': 0,
            'exact_score': False, 'sign_str': raw_detail.get('sign_str', '-'),
            'pred_sign_str': raw_detail.get('pred_sign_str', '-'),
            'diff_margin': raw_detail.get('diff_margin', 0),
            'pred_diff_margin': raw_detail.get('pred_diff_margin', 0),
            'correct_diff_margin': False,
        }
        score_pts = 0
    else:
        detail = raw_detail
        score_pts = raw_detail['total']

    # Determine predicted winner
    pred_winner_name = None
    if pred and pred.home_goals is not None and pred.away_goals is not None:
        if pred.home_goals > pred.away_goals:
            pred_winner_name = pred_home_name
        elif pred.away_goals > pred.home_goals:
            pred_winner_name = pred_away_name
        else:
            pred_winner_name = pred.penalty_winner if getattr(pred, 'penalty_winner', None) else pred_home_name

    is_m_finished = match.is_finished or (match.home_goals is not None and match.away_goals is not None)
    is_correct_stage_qualifier = bool(
        is_m_finished and pred_winner_name and actual_stage_qualifiers and (pred_winner_name in actual_stage_qualifiers)
    )
    pts_stage_qual = val_stage_pts if is_correct_stage_qualifier else 0

    return {
        'score_pts': score_pts,
        'pts_stage_qual': pts_stage_qual,
        'total_m_pts': score_pts + pts_stage_qual,
        'detail': detail,
        'pred_home_name': pred_home_name,
        'pred_away_name': pred_away_name,
        'act_home_name': act_home_name,
        'act_away_name': act_away_name,
        'is_matchup_defined': is_matchup_defined,
        'both_teams_correct': both_teams_correct,
        'home_team_correct': home_team_correct,
        'away_team_correct': away_team_correct,
        'pred_winner_name': pred_winner_name,
        'is_correct_stage_qualifier': is_correct_stage_qualifier,
        'is_m_finished': is_m_finished,
    }


def is_pre_qualifying_stage(stage) -> bool:
    """Returns True if a KnockoutStage represents a Pre-Qualifying / Förkval stage before the Group Stage."""
    if not stage:
        return False
    name_low = (getattr(stage, 'name', '') or '').strip().lower()
    if any(tok in name_low for tok in ('pre-qualif', 'pre qualif', 'förkval', 'forkval')):
        return True
    return getattr(stage, 'order', None) == 0 and ('qf' in name_low or 'qualif' in name_low)


def evaluate_pre_qualifying_ties(pq_matches, user_predictions, point_system=None):
    """
    Groups two-legged Pre-Qualifying matches by tie_code (e.g. QF1..QF4) and evaluates:
    - Individual leg match points via calc_pred_points_detail (1X2 + goals per team + total goals).
    - Aggregate score (no away goals rule) + Leg 2 penalty_winner tiebreaker.
    - Tie-winner advancement bonus via get_knockout_stage_point_value.
    Shared by Resultat -> Förkval, Mina Tips -> Förkval, and Leaderboard (cache_service).
    """
    ties_by_code = {}
    tie_order = []
    for m in pq_matches:
        bsd = m.box_score_data if isinstance(m.box_score_data, dict) else {}
        t_code = str(bsd.get('tie_code') or f"PQ_{m.match_number or m.id}").strip().upper()
        if t_code not in ties_by_code:
            ties_by_code[t_code] = []
            tie_order.append(t_code)
        ties_by_code[t_code].append(m)

    import re as _re
    tie_order.sort(key=lambda code: (
        _re.sub(r'\d+', '', code),
        int(_re.search(r'\d+', code).group()) if _re.search(r'\d+', code) else 0,
    ))

    ties_out = []
    total_match_pts = 0
    total_tie_bonus_pts = 0
    fullpott = 0
    ratt_mal = 0
    ratt_tecken = 0

    for t_code in tie_order:
        legs = sorted(
            ties_by_code[t_code],
            key=lambda m: (int((m.box_score_data or {}).get('leg', 1)) if isinstance(m.box_score_data, dict) else 1, m.match_number or 0),
        )
        leg1 = legs[0]
        leg2 = legs[1] if len(legs) > 1 else None
        bsd1 = leg1.box_score_data if isinstance(leg1.box_score_data, dict) else {}
        stage_name = leg1.stage.name if getattr(leg1, 'stage', None) else 'Pre-Qualifying (Nations League QF)'
        val_tie_pts = get_knockout_stage_point_value(stage_name, point_system)

        team_a_info = leg1.get_home_team_info()
        team_b_info = leg1.get_away_team_info()
        team_a_name = team_a_info.get('name') or leg1.home_team
        team_b_name = team_b_info.get('name') or leg1.away_team

        def _eval_leg(m_obj):
            if not m_obj:
                return None
            u_p = user_predictions.get(m_obj.id) if user_predictions else None
            is_fin = bool(m_obj.is_finished or (m_obj.home_goals is not None and m_obj.away_goals is not None))
            det = calc_pred_points_detail(u_p, m_obj, point_system) if is_fin else calc_pred_points_detail(None, m_obj, point_system)
            return {
                'match': m_obj,
                'home': m_obj.get_home_team_info(),
                'away': m_obj.get_away_team_info(),
                'pred': u_p,
                'detail': det,
                'pts': det['total'],
                'is_finished': is_fin,
            }

        l1_data = _eval_leg(leg1)
        l2_data = _eval_leg(leg2)

        tie_match_pts = (l1_data['pts'] if l1_data else 0) + (l2_data['pts'] if l2_data else 0)
        total_match_pts += tie_match_pts

        for ld in (l1_data, l2_data):
            if ld and ld['is_finished'] and ld['pred']:
                if ld['detail'].get('exact_score'):
                    fullpott += 1
                ratt_mal += (1 if ld['detail'].get('correct_home') else 0) + (1 if ld['detail'].get('correct_away') else 0)
                if ld['detail'].get('correct_1x2'):
                    ratt_tecken += 1

        # Predicted aggregate (no away goals rule)
        p1 = l1_data['pred'] if l1_data else None
        p2 = l2_data['pred'] if l2_data else None
        pred_agg_a = pred_agg_b = None
        pred_is_tied_agg = False
        pred_winner_name = None
        pred_loser_name = None
        pred_pen_winner = getattr(p2, 'penalty_winner', None) if p2 else None
        is_pred_complete = False

        if p1 and p1.home_goals is not None and p1.away_goals is not None and (
            not leg2 or (p2 and p2.home_goals is not None and p2.away_goals is not None)
        ):
            if leg2 and leg2.away_team.strip().lower() == leg1.home_team.strip().lower():
                pred_agg_a = int(p1.home_goals) + int(p2.away_goals)
                pred_agg_b = int(p1.away_goals) + int(p2.home_goals)
            elif leg2:
                pred_agg_a = int(p1.home_goals) + int(p2.home_goals)
                pred_agg_b = int(p1.away_goals) + int(p2.away_goals)
            else:
                pred_agg_a = int(p1.home_goals)
                pred_agg_b = int(p1.away_goals)

            if pred_agg_a > pred_agg_b:
                pred_winner_name, pred_loser_name = team_a_name, team_b_name
                is_pred_complete = True
            elif pred_agg_b > pred_agg_a:
                pred_winner_name, pred_loser_name = team_b_name, team_a_name
                is_pred_complete = True
            else:
                pred_is_tied_agg = True
                if pred_pen_winner:
                    is_pred_complete = True
                    if str(pred_pen_winner).strip().lower() == team_b_name.strip().lower():
                        pred_winner_name, pred_loser_name = team_b_name, team_a_name
                    else:
                        pred_winner_name, pred_loser_name = team_a_name, team_b_name

        # Official aggregate (no away goals rule)
        act_agg_a = act_agg_b = None
        act_is_tied_agg = False
        act_winner_name = None
        act_loser_name = None
        act_pen_winner = ((leg2.box_score_data or {}).get('penalty_winner') if (leg2 and isinstance(leg2.box_score_data, dict)) else None)
        is_act_complete = bool(l1_data and l1_data['is_finished'] and (not l2_data or l2_data['is_finished']))

        if is_act_complete:
            if leg2 and leg2.away_team.strip().lower() == leg1.home_team.strip().lower():
                act_agg_a = int(leg1.home_goals) + int(leg2.away_goals)
                act_agg_b = int(leg1.away_goals) + int(leg2.home_goals)
            elif leg2:
                act_agg_a = int(leg1.home_goals) + int(leg2.home_goals)
                act_agg_b = int(leg1.away_goals) + int(leg2.away_goals)
            else:
                act_agg_a = int(leg1.home_goals)
                act_agg_b = int(leg1.away_goals)

            if act_agg_a > act_agg_b:
                act_winner_name, act_loser_name = team_a_name, team_b_name
            elif act_agg_b > act_agg_a:
                act_winner_name, act_loser_name = team_b_name, team_a_name
            else:
                act_is_tied_agg = True
                if act_pen_winner and str(act_pen_winner).strip().lower() == team_b_name.strip().lower():
                    act_winner_name, act_loser_name = team_b_name, team_a_name
                else:
                    act_winner_name, act_loser_name = team_a_name, team_b_name

        is_correct_tie_winner = bool(
            is_act_complete and act_winner_name and pred_winner_name
            and act_winner_name.strip().lower() == pred_winner_name.strip().lower()
        )
        tie_bonus_pts = val_tie_pts if is_correct_tie_winner else 0
        total_tie_bonus_pts += tie_bonus_pts

        ties_out.append({
            'tie_code': t_code,
            'stage_name': stage_name,
            'winner_to': bsd1.get('winner_to') or '',
            'loser_to': bsd1.get('loser_to') or '',
            'team_a': team_a_info,
            'team_b': team_b_info,
            'leg1': l1_data,
            'leg2': l2_data,
            'pred_agg_a': pred_agg_a,
            'pred_agg_b': pred_agg_b,
            'pred_is_tied_agg': pred_is_tied_agg,
            'pred_winner_name': pred_winner_name,
            'pred_loser_name': pred_loser_name,
            'pred_penalty_winner': pred_pen_winner,
            'is_pred_complete': is_pred_complete,
            'act_agg_a': act_agg_a,
            'act_agg_b': act_agg_b,
            'act_is_tied_agg': act_is_tied_agg,
            'act_winner_name': act_winner_name,
            'act_loser_name': act_loser_name,
            'act_penalty_winner': act_pen_winner,
            'is_act_complete': is_act_complete,
            'is_correct_tie_winner': is_correct_tie_winner,
            'tie_bonus_val': val_tie_pts,
            'tie_bonus_pts': tie_bonus_pts,
            'tie_match_pts': tie_match_pts,
            'tie_total_pts': tie_match_pts + tie_bonus_pts,
        })

    return {
        'ties': ties_out,
        'total_match_pts': total_match_pts,
        'total_tie_bonus_pts': total_tie_bonus_pts,
        'total_pq_pts': total_match_pts + total_tie_bonus_pts,
        'fullpott': fullpott,
        'ratt_mal': ratt_mal,
        'ratt_tecken': ratt_tecken,
    }


