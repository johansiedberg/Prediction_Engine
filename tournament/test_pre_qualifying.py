import datetime
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from tournament.models import ScannedTournament, Tournament, KnockoutStage, Match
from tournament.schemas.tournament_prospect_schema import GroupsAndTeamsSegment, GroupEntry, TeamEntry
from tournament.services.bracket_resolver import BracketResolverService
from tournament.services.matches_knockout_agent import MatchesKnockoutAgent
from tournament.services.scout_service import convert_scanned_to_live_tournament


class PreQualifyingStageTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("pq_admin", "pq@example.com", "pass1234")

    def test_matches_knockout_agent_builds_8_two_legged_pre_qualifying_matches(self):
        groups_seg = GroupsAndTeamsSegment(
            groups_count=2,
            teams_count=8,
            has_real_teams=True,
            groups=[
                GroupEntry(
                    name="Group A",
                    teams_count=4,
                    teams=[
                        TeamEntry(name="Winner QF1", code="QF1", is_placeholder=True),
                        TeamEntry(name="Czech Republic", code="cz", is_placeholder=False),
                        TeamEntry(name="Poland", code="pl", is_placeholder=False),
                        TeamEntry(name="Faroe Islands", code="fo", is_placeholder=False),
                    ],
                ),
                GroupEntry(
                    name="Group B",
                    teams_count=4,
                    teams=[
                        TeamEntry(name="Loser QF1", code="QF1", is_placeholder=True),
                        TeamEntry(name="Republic of Ireland", code="ie", is_placeholder=False),
                        TeamEntry(name="Georgia", code="ge", is_placeholder=False),
                        TeamEntry(name="Cyprus", code="cy", is_placeholder=False),
                    ],
                ),
            ],
        )
        audit_data = {
            "draw_completed": True,
            "fixtures": [
                {"home_team": "Czech Republic", "away_team": "Winner QF1", "stage_or_group": "Group A", "date": "2027-09-24", "time": "20:45"},
                {"home_team": "Faroe Islands", "away_team": "Poland", "stage_or_group": "Group A", "date": "2027-09-24", "time": "20:45"},
                {"home_team": "Republic of Ireland", "away_team": "Loser QF1", "stage_or_group": "Group B", "date": "2027-09-23", "time": "20:45"},
                {"home_team": "Georgia", "away_team": "Cyprus", "stage_or_group": "Group B", "date": "2027-09-23", "time": "20:45"},
            ],
        }
        with patch("tournament.services.gemini_scout_service.GeminiScoutService.is_available", return_value=False):
            seg = MatchesKnockoutAgent.build_matches_knockout_segment(
                audit_data=audit_data,
                groups_segment=groups_seg,
                tournament_name="UEFA Euro 2028 qualifying",
                sport="Football",
            )

        self.assertEqual(len(seg.pre_qualifying_matches), 8)
        qf1_legs = [m for m in seg.pre_qualifying_matches if m.tie_code == "QF1"]
        self.assertEqual(len(qf1_legs), 2)
        self.assertEqual(qf1_legs[0].home_team, "Spain")
        self.assertEqual(qf1_legs[0].away_team, "France")
        self.assertEqual(qf1_legs[0].date_time, "2027-03-25 20:45")
        self.assertEqual(qf1_legs[1].home_team, "France")
        self.assertEqual(qf1_legs[1].away_team, "Spain")
        self.assertEqual(qf1_legs[1].date_time, "2027-03-28 20:45")
        self.assertEqual(qf1_legs[0].winner_to, "Group A")
        self.assertEqual(qf1_legs[0].loser_to, "Group B")

    def test_convert_and_resolve_two_legged_aggregate_no_away_goals_and_penalties(self):
        scanned = ScannedTournament.objects.create(
            name="UEFA Euro 2028 qualifying",
            master_event_code="uefa-euro-2028-qualifying-test",
            sport="Football",
            start_date=datetime.date(2027, 3, 25),
            end_date=datetime.date(2028, 3, 28),
            completeness_grade="GRADE_A",
            payload={
                "groups": [
                    {
                        "name": "Group A",
                        "teams": [{"name": "Winner QF1"}, {"name": "Czech Republic"}, {"name": "Poland"}],
                    },
                    {
                        "name": "Group B",
                        "teams": [{"name": "Loser QF1"}, {"name": "Republic of Ireland"}, {"name": "Georgia"}],
                    },
                ],
                "matches_and_knockout_segment": {
                    "pre_qualifying_matches": [
                        {
                            "match_code": "QF1_L1", "tie_code": "QF1", "leg": 1,
                            "stage_name": "Pre-Qualifying (Nations League QF)",
                            "home_team": "Spain", "away_team": "France",
                            "date_time": "2027-03-25 20:45",
                            "winner_to": "Group A", "loser_to": "Group B", "is_two_legged": True,
                        },
                        {
                            "match_code": "QF1_L2", "tie_code": "QF1", "leg": 2,
                            "stage_name": "Pre-Qualifying (Nations League QF)",
                            "home_team": "France", "away_team": "Spain",
                            "date_time": "2027-03-28 20:45",
                            "winner_to": "Group A", "loser_to": "Group B", "is_two_legged": True,
                        },
                    ],
                    "group_matches": [
                        {
                            "match_number": 1, "stage_or_group": "Group A",
                            "home_team": "Czech Republic", "away_team": "Winner QF1",
                            "date_time": "2027-09-24 20:45",
                        },
                        {
                            "match_number": 2, "stage_or_group": "Group B",
                            "home_team": "Republic of Ireland", "away_team": "Loser QF1",
                            "date_time": "2027-09-23 20:45",
                        },
                    ],
                },
                "fixtures_sample": [
                    {
                        "match_number": 1, "stage_or_group": "Group A",
                        "home_team": "Czech Republic", "away_team": "Winner QF1",
                        "date_time": "2027-09-24 20:45",
                    },
                    {
                        "match_number": 2, "stage_or_group": "Group B",
                        "home_team": "Republic of Ireland", "away_team": "Loser QF1",
                        "date_time": "2027-09-23 20:45",
                    },
                ],
                "tournament_config": {"knockout_stages": ["Play-off Semifinals", "Play-off Finals"]},
            },
        )

        conv_res = convert_scanned_to_live_tournament(scanned.id, self.admin, is_active=False)
        tournament = conv_res[0] if isinstance(conv_res, tuple) else conv_res

        pq_stage = KnockoutStage.objects.get(tournament=tournament, order=0)
        self.assertIn("Pre-Qualifying", pq_stage.name)
        pq_matches = list(Match.objects.filter(tournament=tournament, stage=pq_stage).order_by("match_number"))
        self.assertEqual(len(pq_matches), 2)
        leg1, leg2 = pq_matches[0], pq_matches[1]
        self.assertEqual(leg1.box_score_data["tie_code"], "QF1")
        self.assertEqual(leg1.box_score_data["leg"], 1)
        self.assertEqual(leg2.box_score_data["leg"], 2)

        # Group matches with Winner QF1 / Loser QF1 must be preserved!
        grp_a_match = Match.objects.get(tournament=tournament, away_team="Winner QF1")
        grp_b_match = Match.objects.get(tournament=tournament, away_team="Loser QF1")

        # Case 1: User predictions — clear aggregate winner (Spain 2-1 France, France 0-0 Spain => agg Spain 2-1)
        preds_clear = {
            leg1.id: SimpleNamespace(home_goals=2, away_goals=1, penalty_winner=None),
            leg2.id: SimpleNamespace(home_goals=0, away_goals=0, penalty_winner=None),
        }
        w_info = BracketResolverService.resolve_team(grp_a_match, "Winner QF1", user_predictions=preds_clear)
        l_info = BracketResolverService.resolve_team(grp_b_match, "Loser QF1", user_predictions=preds_clear)
        self.assertEqual(w_info["name"], "Spain")
        self.assertEqual(l_info["name"], "France")

        # Case 2: User predictions — aggregate tie with unequal away goals (NO away goals rule):
        # Spain 1-0 France (Leg 1), France 2-1 Spain (Leg 2) => agg 2-2; Spain has 1 away goal, France 0,
        # but NO away goals rule => Leg 2 penalty_winner="France" decides!
        preds_pen = {
            leg1.id: SimpleNamespace(home_goals=1, away_goals=0, penalty_winner=None),
            leg2.id: SimpleNamespace(home_goals=2, away_goals=1, penalty_winner="France"),
        }
        w_pen = BracketResolverService.resolve_team(grp_a_match, "Winner QF1", user_predictions=preds_pen)
        l_pen = BracketResolverService.resolve_team(grp_b_match, "Loser QF1", user_predictions=preds_pen)
        self.assertEqual(w_pen["name"], "France")
        self.assertEqual(l_pen["name"], "Spain")

        # Case 3: Official finished results mode (no user_predictions)
        leg1.home_goals, leg1.away_goals, leg1.is_finished = 1, 1, True
        leg1.save()
        leg2.home_goals, leg2.away_goals, leg2.is_finished = 2, 0, True
        leg2.save()
        grp_a_match = Match.objects.get(pk=grp_a_match.pk)
        grp_b_match = Match.objects.get(pk=grp_b_match.pk)
        # France wins 3-1 on aggregate
        w_off = BracketResolverService.resolve_team(grp_a_match, "Winner QF1", user_predictions=None)
        l_off = BracketResolverService.resolve_team(grp_b_match, "Loser QF1", user_predictions=None)
        self.assertEqual(w_off["name"], "France")
        self.assertEqual(l_off["name"], "Spain")

    def test_evaluate_pre_qualifying_ties_scoring_and_leaderboard_aggregation(self):
        from tournament.models import MatchPrediction, PointSystem, TournamentSubmission
        from tournament.services.scoring import evaluate_pre_qualifying_ties, is_pre_qualifying_stage
        from tournament.services.cache_service import get_or_set_leaderboards_and_analytics

        player = User.objects.create_user("pq_player", "pq_player@example.com", "pass1234")
        t = Tournament.objects.create(
            name="UEFA Euro 2028 qualifying",
            admin=self.admin,
            start_date=datetime.date(2027, 3, 25),
            end_date=datetime.date(2028, 3, 28),
            is_active=True,
        )
        t.players.add(player)
        ps = PointSystem.objects.create(
            tournament=t,
            match_correct_1x2=4,
            match_correct_goals_per_team=2,
            match_correct_total_goals=2,
            knockout_quarterfinal=6,
        )
        pq_stage = KnockoutStage.objects.create(tournament=t, name="Pre-Qualifying (Nations League QF)", order=0)
        self.assertTrue(is_pre_qualifying_stage(pq_stage))

        # Leg 1: Spain 1-0 France; Leg 2: France 2-1 Spain (agg 2-2; no away goals; France wins penalties)
        leg1 = Match.objects.create(
            tournament=t, stage=pq_stage, match_number=1,
            home_team="Spain", away_team="France",
            home_goals=1, away_goals=0, is_finished=True,
            date_time=timezone.make_aware(datetime.datetime(2027, 3, 25, 20, 45)),
            box_score_data={"tie_code": "QF1", "leg": 1, "is_two_legged": True, "winner_to": "Group A", "loser_to": "Group B"},
        )
        leg2 = Match.objects.create(
            tournament=t, stage=pq_stage, match_number=2,
            home_team="France", away_team="Spain",
            home_goals=2, away_goals=1, is_finished=True,
            date_time=timezone.make_aware(datetime.datetime(2027, 3, 28, 20, 45)),
            box_score_data={"tie_code": "QF1", "leg": 2, "is_two_legged": True, "winner_to": "Group A", "loser_to": "Group B", "penalty_winner": "France"},
        )

        # Player predicts exact scores on both legs + France penalty winner
        p1 = MatchPrediction.objects.create(match=leg1, player=player, home_goals=1, away_goals=0)
        p2 = MatchPrediction.objects.create(match=leg2, player=player, home_goals=2, away_goals=1, penalty_winner="France")
        TournamentSubmission.objects.update_or_create(tournament=t, player=player, defaults={"is_verified": True})

        eval_res = evaluate_pre_qualifying_ties([leg1, leg2], {leg1.id: p1, leg2.id: p2}, ps)
        # Each exact leg: 4 (1X2) + 2 (home) + 2 (away) + 2 (total) = 10p -> 20p + 6p QF tie bonus = 26p
        self.assertEqual(eval_res["total_match_pts"], 20)
        self.assertEqual(eval_res["total_tie_bonus_pts"], 6)
        self.assertEqual(eval_res["total_pq_pts"], 26)
        self.assertEqual(eval_res["fullpott"], 2)
        self.assertTrue(eval_res["ties"][0]["is_correct_tie_winner"])

        # Verify Dashboard + Leaderboard cache end-to-end (26p with zero double-counting)
        from tournament.models import UserProfile
        from tournament.services.cache_service import invalidate_tournament_cache
        UserProfile.objects.update_or_create(
            user=player,
            defaults={"terms_accepted": True, "must_set_password": False, "last_selected_tournament": t},
        )
        invalidate_tournament_cache(t.id)
        self.client.force_login(player)
        resp = self.client.get(f"/dashboard/?tournament_id={t.id}&tab=predictions")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["user_points"], 26)
        lb_row = next(r for r in resp.context["leaderboard"] if r["player"].id == player.id)
        self.assertEqual(lb_row["points"], 26)
        self.assertContains(resp, "pre-qualifying-tab")
        self.assertContains(resp, "res-sub-prequal-tab")
        self.assertContains(resp, "QF1")
        # Pre-Qualifying stage must NOT leak into post-group knockout_stages
        self.assertEqual(len(resp.context["knockout_stages"]), 0)
        self.assertEqual(len(resp.context["pre_qualifying_ties"]), 1)

