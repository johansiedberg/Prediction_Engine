from unittest.mock import patch, MagicMock
from django.test import SimpleTestCase

from tournament.services.source_verifier import TournamentSourceVerifier
from tournament.services.groups_teams_agent import GroupsTeamsAgent
from tournament.services.wikipedia_scout import WikipediaScout


class SourceVerifierTests(SimpleTestCase):
    def test_rejects_non_official_and_404_urls_and_uses_wikidata_p856(self):
        candidate_map = {
            "start_date": "2027-01-07",
            "end_date": "2027-02-05",
            "official_website_url": "https://www.google.com/search?q=afc",
            "groups": [{"name": "Group A", "teams": [{"name": "Saudi Arabia"}, {"name": "Qatar"}]}],
            "has_real_teams": True,
            "fixtures": [{"home_team": "Saudi Arabia", "away_team": "Palestine"}] * 4,
        }

        def fake_validate(url, timeout=6):
            if url.endswith("/home.html"):
                return ("OK", 200, url)
            return ("DEAD", 404, url)

        fake_wd = {
            "qid": "Q97359865",
            "start_date": "2027-12-23",  # Stale Wikidata date
            "end_date": "2028-01-21",
            "official_websites": ["https://www.the-afc.com/en/national/afc_asian_cup/home.html"],
        }
        fake_grounded = {
            "official_competition_url": "https://www.the-afc.com/en/national/afc_asian_cup/home.html",
            "start_date": "2027-01-07",
            "end_date": "2027-02-05",
            "dates_verified_by_official": True,
            "groups_verified_by_official": True,
            "verified_groups": [{"name": "Group A", "teams": ["Saudi Arabia", "Qatar"]}],
            "fixtures_verified_by_official": True,
            "opening_match_summary": "Saudi Arabia vs Palestine on 2027-01-07",
            "verifying_source_name": "the-afc.com",
        }

        with (
            patch.object(TournamentSourceVerifier, "validate_url", side_effect=fake_validate),
            patch.object(TournamentSourceVerifier, "fetch_wikidata_claims", return_value=fake_wd),
            patch.object(TournamentSourceVerifier, "_search_grounded_verify", return_value=fake_grounded),
        ):
            res = TournamentSourceVerifier.verify_map(
                tournament_name="2027 AFC Asian Cup",
                sport="Football",
                candidate_map=candidate_map,
                existing_official_url="https://www.the-afc.com/en/national/afc_asian_cup/",
                wiki_url="https://en.wikipedia.org/wiki/2027_AFC_Asian_Cup",
            )

        self.assertEqual(res["official_source_url"], "https://www.the-afc.com/en/national/afc_asian_cup/home.html")
        self.assertEqual(res["start_date"], "2027-01-07")
        self.assertTrue(res["all_core_verified"])
        self.assertFalse(res["has_conflict"])
        self.assertIn("Wikidata stale", res["fields"]["dates"]["note"])

    def test_wikidata_date_conflict_without_grounded_tiebreak_marks_conflict(self):
        candidate_map = {
            "start_date": "2027-01-07",
            "end_date": "2027-02-05",
            "groups": [],
            "has_real_teams": False,
            "fixtures": [],
        }
        fake_wd = {
            "qid": "Q97359865",
            "start_date": "2027-12-23",
            "end_date": "2028-01-21",
            "official_websites": [],
        }

        with (
            patch.object(TournamentSourceVerifier, "validate_url", return_value=("OK", 200, "https://example.org/cup")),
            patch.object(TournamentSourceVerifier, "fetch_wikidata_claims", return_value=fake_wd),
        ):
            res = TournamentSourceVerifier.verify_map(
                tournament_name="Test Cup 2027",
                sport="Football",
                candidate_map=candidate_map,
                existing_official_url="https://example.org/cup",
                use_grounded_search=False,
            )

        self.assertEqual(res["fields"]["dates"]["status"], "CONFLICT")
        self.assertTrue(res["has_conflict"])
        self.assertFalse(res["all_core_verified"])

    def test_403_waf_domain_falls_back_to_grounded_verification(self):
        candidate_map = {
            "start_date": "2026-12-26",
            "end_date": "2027-01-05",
            "groups": [
                {"name": "Group A", "teams": [{"name": "Sweden"}, {"name": "Finland"}]},
                {"name": "Group B", "teams": [{"name": "Canada"}, {"name": "Czechia"}]},
            ],
            "has_real_teams": True,
            "fixtures": [{"home_team": "Sweden", "away_team": "Finland"}] * 4,
        }
        fake_grounded = {
            "official_competition_url": "https://www.iihf.com/en/events/2027/wm20",
            "start_date": "2026-12-26",
            "end_date": "2027-01-05",
            "dates_verified_by_official": True,
            "groups_verified_by_official": True,
            "verified_groups": [{"name": "Group A", "teams": ["Sweden", "Finland"]}],
            "fixtures_verified_by_official": True,
            "verifying_source_name": "iihf.com",
        }

        with (
            patch.object(TournamentSourceVerifier, "validate_url", return_value=("WAF_BLOCKED", 403, "https://www.iihf.com/en/events/2027/wm20")),
            patch.object(TournamentSourceVerifier, "fetch_wikidata_claims", return_value={"qid": "Q101142528"}),
            patch.object(TournamentSourceVerifier, "_search_grounded_verify", return_value=fake_grounded),
        ):
            res = TournamentSourceVerifier.verify_map(
                tournament_name="2027 World Junior Ice Hockey Championships",
                sport="Ice Hockey",
                candidate_map=candidate_map,
                existing_official_url="https://www.iihf.com/en/events/2027/wm20",
            )

        self.assertTrue(res["all_core_verified"])
        self.assertEqual(res["fields"]["official_url"]["http_state"], "WAF_BLOCKED")
        self.assertEqual(res["fields"]["groups_teams"]["status"], "VERIFIED")

    def test_wikipedia_only_fixtures_block_grade_a_readiness(self):
        candidate_map = {
            "start_date": "2026-12-05",
            "end_date": "2026-12-13",
            "groups": [
                {"name": "Group A", "teams": [{"name": "Finland"}, {"name": "Switzerland"}]},
                {"name": "Group B", "teams": [{"name": "Sweden"}, {"name": "Czechia"}]},
            ],
            "has_real_teams": True,
            "fixtures": [{"home_team": "Finland", "away_team": "Switzerland"}] * 6,
        }
        fake_grounded = {
            "official_competition_url": "https://floorball.sport/upcoming-events/",
            "start_date": "2026-12-05",
            "end_date": "2026-12-13",
            "dates_verified_by_official": True,
            "groups_verified_by_official": True,
            "fixtures_verified_by_official": False,  # PDF/app only
            "verifying_source_name": "floorball.sport",
        }

        with (
            patch.object(TournamentSourceVerifier, "validate_url", return_value=("OK", 200, "https://floorball.sport/upcoming-events/")),
            patch.object(TournamentSourceVerifier, "fetch_wikidata_claims", return_value={"qid": "Q123741856"}),
            patch.object(TournamentSourceVerifier, "_search_grounded_verify", return_value=fake_grounded),
        ):
            res = TournamentSourceVerifier.verify_map(
                tournament_name="Men's World Floorball Championships 2026",
                sport="Floorball",
                candidate_map=candidate_map,
            )

        self.assertFalse(res["all_core_verified"])
        self.assertEqual(res["fields"]["dates"]["status"], "VERIFIED")
        self.assertEqual(res["fields"]["groups_teams"]["status"], "VERIFIED")
        self.assertEqual(res["fields"]["fixtures"]["status"], "WIKIPEDIA_ONLY")

    def test_groups_teams_agent_strips_division_pollution(self):
        audit_data = {
            "groups": [
                {"name": "Division I", "teams": []},
                {"name": "Group A", "teams": [{"name": "Sweden"}, {"name": "Finland"}]},
                {"name": "Group B", "teams": [{"name": "Canada"}, {"name": "Czechia"}]},
                {"name": "Division II", "teams": []},
            ],
            "draw_completed": True,
        }
        with patch("tournament.services.gemini_scout_service.GeminiScoutService.is_available", return_value=False):
            seg = GroupsTeamsAgent.build_groups_teams_segment(
                audit_data=audit_data,
                tournament_name="2027 World Junior Ice Hockey Championships",
                sport="Ice Hockey",
            )
        names = [g.name for g in seg.groups]
        self.assertEqual(names, ["Group A", "Group B"])

    def test_wikipedia_search_rejects_undated_umbrella_page(self):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "query": {
                "search": [
                    {"title": "UEFA Nations League"},
                    {"title": "2026–27 UEFA Nations League"},
                ]
            }
        }
        with patch("tournament.services.wikipedia_scout.requests.get", return_value=mock_resp):
            title = WikipediaScout().search_wikipedia_article("2026–27 UEFA Nations League")
        self.assertEqual(title, "2026–27 UEFA Nations League")

    def test_groups_teams_agent_preserves_live_groups_over_canonical_blueprint(self):
        audit_data = {
            "groups": [
                {"name": "Group A", "teams": [{"name": "Czech Republic"}, {"name": "Poland"}, {"name": "Faroe Islands"}]},
                {"name": "Group B", "teams": [{"name": "England"}, {"name": "Scotland"}, {"name": "Wales"}]},
            ],
            "draw_completed": True,
        }
        with patch("tournament.services.gemini_scout_service.GeminiScoutService.is_available", return_value=False):
            seg = GroupsTeamsAgent.build_groups_teams_segment(
                audit_data=audit_data,
                tournament_name="UEFA Euro 2028 qualifying",
                sport="Football",
            )
        self.assertTrue(seg.has_real_teams)
        self.assertEqual(seg.groups_count, 2)
        team_names = [t.name for g in seg.groups for t in g.teams]
        self.assertIn("Czech Republic", team_names)
        self.assertIn("England", team_names)
        self.assertNotIn("Pott 1 (A1)", team_names)

    def test_wikipedia_scout_extracts_hatnote_subarticles_and_merges_fixtures(self):
        main_html = """
        <html><body>
        <h3>Group A</h3>
        <div role="note" class="hatnote">Main article: <a href="/wiki/Test_Cup_2028_Group_A">Test Cup 2028 Group A</a></div>
        <table class="wikitable">
          <tr><th>Pos</th><th>Team</th><th>Pts</th></tr>
          <tr><td>1</td><th>Poland</th><td>0</td></tr>
          <tr><td>2</td><th>Czech Republic</th><td>0</td></tr>
          <tr><td>3</td><th>Faroe Islands</th><td>0</td></tr>
        </table>
        </body></html>
        """
        sub_html = """
        <html><body>
        <div class="footballbox">
          <div class="fleft">24 September 2027 20:45</div>
          <span class="fhome">Poland</span>
          <span class="faway">Czech Republic</span>
          <div class="fright">National Stadium, Warsaw</div>
        </div>
        </body></html>
        """

        def fake_get(url, headers=None, params=None, timeout=15):
            resp = MagicMock()
            resp.status_code = 200
            page = (params or {}).get("page", "")
            if "Group A" in page:
                resp.json.return_value = {"parse": {"text": {"*": sub_html}, "sections": []}}
            else:
                resp.json.return_value = {"parse": {"text": {"*": main_html}, "sections": [{"line": "Group A"}]}}
            return resp

        with patch("tournament.services.wikipedia_scout.requests.get", side_effect=fake_get):
            res = WikipediaScout().audit_tournament_page("Test Cup 2028")

        self.assertEqual(res["fixtures_count"], 1)
        fx = res["fixtures"][0]
        self.assertEqual(fx["home_team"], "Poland")
        self.assertEqual(fx["away_team"], "Czech Republic")
        self.assertEqual(fx["stage_or_group"], "Group A")
        self.assertEqual(fx["date"], "2027-09-24")
        self.assertEqual(fx["time"], "20:45")

    def test_wikipedia_scout_strategy5_parses_combined_standings_and_matrix_table(self):
        combined_html = """
        <html><body>
        <h3>Group A</h3>
        <table class="wikitable">
          <tr><th>Pos</th><th>Team</th><th>Pld</th><th>Pts</th><th>POL</th><th>CZE</th><th>FRO</th></tr>
          <tr><td>1</td><th>Poland</th><td>0</td><td>0</td><td>—</td><td>24 Sep</td><td>1 Oct</td></tr>
          <tr><td>2</td><th>Czech Republic</th><td>0</td><td>0</td><td>13 Nov</td><td>—</td><td>4 Oct</td></tr>
          <tr><td>3</td><th>Faroe Islands</th><td>0</td><td>0</td><td>27 Sep</td><td>16 Nov</td><td>—</td></tr>
        </table>
        </body></html>
        """
        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {"parse": {"text": {"*": combined_html}, "sections": [{"line": "Group A"}]}}

        with patch("tournament.services.wikipedia_scout.requests.get", return_value=resp):
            res = WikipediaScout().audit_tournament_page("Test Cup 2027")

        self.assertEqual(res["fixtures_count"], 6)
        self.assertTrue(all(fx["stage_or_group"] == "Group A" for fx in res["fixtures"]))
        self.assertTrue(any(fx["home_team"] == "Poland" and fx["away_team"] == "Czech Republic" and fx["date"] == "2027-09-24" for fx in res["fixtures"]))

    def test_matches_knockout_agent_keeps_conditional_group_slots_in_group_matches(self):
        from tournament.services.matches_knockout_agent import MatchesKnockoutAgent
        from tournament.schemas.tournament_prospect_schema import GroupsAndTeamsSegment, GroupEntry, TeamEntry

        groups_seg = GroupsAndTeamsSegment(
            groups_count=1,
            teams_count=4,
            has_real_teams=True,
            groups=[
                GroupEntry(
                    name="Group A",
                    teams_count=4,
                    teams=[
                        TeamEntry(name="Czech Republic", code="CZE", is_placeholder=False),
                        TeamEntry(name="Poland", code="POL", is_placeholder=False),
                        TeamEntry(name="Faroe Islands", code="FRO", is_placeholder=False),
                        TeamEntry(name="Winner QF1", code="QF1", is_placeholder=True),
                    ],
                )
            ],
        )
        audit_data = {
            "draw_completed": True,
            "fixtures": [
                {"home_team": "Czech Republic", "away_team": "Winner QF1", "stage_or_group": "Group A", "date": "2027-09-24", "time": "20:45"},
                {"home_team": "Faroe Islands", "away_team": "Poland", "stage_or_group": "Group A", "date": "2027-09-24", "time": "20:45"},
            ],
        }
        with patch("tournament.services.gemini_scout_service.GeminiScoutService.is_available", return_value=False):
            seg = MatchesKnockoutAgent.build_matches_knockout_segment(
                audit_data=audit_data,
                groups_segment=groups_seg,
                tournament_name="UEFA Euro 2028 qualifying",
                sport="Football",
            )
        self.assertEqual(len(seg.group_matches), 2)
        self.assertTrue(any(m.away_team == "Winner QF1" and m.stage_or_group == "Group A" for m in seg.group_matches))

