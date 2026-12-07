# Prediction Engine - Version Changelog

This changelog documents the complete version history, release notes, and commit log deployed from DEV to PRD.
It serves as the definitive reference for developers and the autonomous **AntiGravity Agent** on both the Ubuntu Production Server (`192.168.86.35`) and local DEV environments.

---

## 🤖 Agent Guide: How to Read & Use This Changelog
- **Version Verification**: Compare the top version here against `git describe --tags` or `git log -n 1 --oneline`.
- **Identifying Recent Changes**: Check the latest version's **Commits from DEV** table below to understand newly deployed features, bugfixes, or refactors.
- **Migration Awareness**: Check the **Database Migrations** section for any new schema changes required before debugging model or ORM errors.
- **Service Impact**: Verify whether any changes touched port 2028 (Player app) or port 2029 (Engine Admin).

---

## [v2.14.0] - 2026-12-08 (Current Release)

### 🎯 Milestone Highlights
- **Two-Legged Pre-Qualifying (Förkval) Stage — End-to-End Architecture**:
  - **Blueprint Schema & Canonical Nations League QF1–QF4**: Added `PreQualifyingMatchEntry` and `pre_qualifying_matches` in [`tournament_prospect_schema.py`](tournament/schemas/tournament_prospect_schema.py), canonical two-legged QF1–QF4 schedule (`25–30 Mar 2027`) in [`FormatBlueprintService`](tournament/services/format_blueprint_service.py), and full population in [`MatchesKnockoutAgent`](tournament/services/matches_knockout_agent.py) (`209` total matches for UEFA Euro 2028 qualifying).
  - **Live Tournament Conversion & Two-Legged Aggregate Resolver**: Updated [`convert_scanned_to_live_tournament`](tournament/services/scout_service.py) to create an `order=0` Pre-Qualifying stage with tie metadata in `Match.box_score_data` while preserving dynamic `Winner/Loser QF1–4` fixtures inside Groups A–I; extended [`BracketResolverService`](tournament/services/bracket_resolver.py) with `resolve_two_legged_tie()` (strict aggregate score, no away goals rule, Leg 2 `penalty_winner` tiebreaker).
  - **Shared Scoring & Leaderboard Aggregation**: Added `is_pre_qualifying_stage()` and `evaluate_pre_qualifying_ties()` in [`scoring.py`](tournament/services/scoring.py) and separated Pre-Qualifying stages from post-group knockouts in [`cache_service.py`](tournament/services/cache_service.py) and [`dashboard.py`](tournament/views/dashboard.py) so all 8 legs + 4 tie-winner bonuses roll into Dashboard & Leaderboard totals with zero double-counting.
  - **Player UI — Mina Tips, Resultat & Spara utkast (Save Draft)**:
    - Added dedicated **`Förkval`** pill first before **Grupp A** in [`predictions_content.html`](templates/tournament/predictions_content.html) and before **Gruppspel** in [`index.html`](templates/tournament/index.html) with 4 Tie Cards, live aggregate readout, conditional Leg 2 penalty selector, and real-time nation + flag substitution into Groups A–I match rows and standings tables.
    - Added **"Spara utkast"** (`save_mode=draft`) to desktop and mobile toolbars so players can save partial Förkval/group progress before all 209 matches are complete.
  - **Engine Admin Deepscan Card Presentation Polish**: Fixed `draw_done`/`fixtures_done` gating in [`engine_admin/dashboard.py`](tournament/views/engine_admin/dashboard.py) and [`engine_admin.html`](templates/tournament/engine_admin.html) to display drawn groups & schedules on `GRADE_B` prospects, added the **Förkval / Pre-Qualifying** accordion block, fixed emblem `referrerpolicy`, and enforced 8px badge icon spacing.
  - Added 3 E2E & unit tests in [`tournament/test_pre_qualifying.py`](tournament/test_pre_qualifying.py) (13/13 passing across scout + pre-qualifying suites).

### 📋 Commits from DEV (v2.13.0 -> v2.14.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `pending` | `feat(prequal)` | Two-legged Pre-Qualifying (Förkval) stage across scout, Engine Admin, Mina Tips, Resultat, Leaderboard, and draft saving |

---

## [v2.13.0] - 2026-12-07

### 🎯 Milestone Highlights
- **Universal Multi-Page Tournament Deepscan & 60s Timeout**:
  - **Engine Admin Deep-Scan Timeout (`60s`)**: Raised single-prospect (`20s` → `60s`) and batch (`15s` → `60s`) `AbortController` timeouts and alert copy in [`engine_admin.html`](templates/tournament/engine_admin.html).
  - **Live-Data-First Blueprint Priority**: Removed hardcoded `"draw_completed": False` overrides in [`FormatBlueprintService`](tournament/services/format_blueprint_service.py) and updated [`GroupsTeamsAgent`](tournament/services/groups_teams_agent.py) so static canonical blueprints act strictly as fallback skeletons and never overwrite live drawn teams.
  - **Parallel Wikipedia Sub-Article Fan-Out & Combined Matrix Parsing**: Added [`_extract_section_subarticle_links`](tournament/services/wikipedia_scout.py) and concurrent `ThreadPoolExecutor` fan-out (up to 16 `Main article:` group/pool/knockout sub-pages) plus upgraded Strategy 5 in [`WikipediaScout`](tournament/services/wikipedia_scout.py) to parse combined MediaWiki standings + `N×N` cross-table fixture matrices (`show_matches=yes`).
  - **Conditional Group-Stage Slot Preservation**: Updated [`MatchesKnockoutAgent`](tournament/services/matches_knockout_agent.py) to keep group matches involving pending qualification slots (e.g. `Winner QF1`, `Loser QF2`) inside `group_matches` when the stage is an explicit group/pool.
  - **Broadened Grounded Verification & Hydration**: Expanded Channel B in [`TournamentSourceVerifier`](tournament/services/source_verifier.py) (`20s` timeout) to triangulate against official federation draw news and tier-1 sports media, and added grounded group hydration in [`ModularDeepScout`](tournament/services/modular_deep_scout.py).
  - Added 4 unit tests in [`tournament/test_source_verifier.py`](tournament/test_source_verifier.py) (10/10 passing).

### 📋 Commits from DEV (v2.12.0 -> v2.13.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `0ebab5c` | `feat(scout)` | Universal multi-page deepscan, live-data-first blueprints, combined matrix mining, and 60s timeout |

---

## [v2.12.0] - 2026-11-18

### 🎯 Milestone Highlights
- **Wikipedia-as-Map + Multi-Channel Source Verifier**:
  - Added [`TournamentSourceVerifier`](tournament/services/source_verifier.py) (`VERIFIED` / `WIKIPEDIA_ONLY` / `CONFLICT` per-field provenance) with HTTP URL health validation (`OK` / `WAF_BLOCKED` / `DEAD`), Wikidata `Special:EntityData` claim extraction, and Search-Grounded verification via `GeminiScoutService.generate_json(search_grounding=True)`.
  - Wired verification, cached umbrella `wiki_url` guard, verified-date 30-day runway re-check, and Consistency Gate into [`ModularDeepScout`](tournament/services/modular_deep_scout.py) (`GRADE_A` now requires non-Wikipedia verification for all core fields).
  - Added edition-year matching in [`WikipediaScout.search_wikipedia_article`](tournament/services/wikipedia_scout.py), `Division I–IV` pollution filtering in [`GroupsTeamsAgent`](tournament/services/groups_teams_agent.py), due `GRADE_B` refresh in [`ScoutAutomationService.run_weekly_survey_scan`](tournament/services/scout_automation_service.py), and per-field verification chips in [`engine_admin.html`](templates/tournament/engine_admin.html).
  - Added 6 unit tests in [`tournament/test_source_verifier.py`](tournament/test_source_verifier.py).

### 📋 Commits from DEV (v2.11.0 -> v2.12.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `5974eb0` | `feat(scout)` | Decouple Wikipedia via Map + Multi-Channel Verifier, consistency-gated grading, and provenance chips |

---

## [v2.11.0] - 2026-11-18

### 🎯 Milestone Highlights
- **Mobile Responsive "Mina Tips" Layout (`< 768px` / Narrow iPhone)**:
  - Preserved the symmetrical **`Home team | Flag | Score : Score | Flag | Away team`** row structure on narrow screens using CSS Grid on `.group-schedule-table tr.match-row-card` (single DOM, no duplicate inputs) with Date/Time moved to a slim top strip.
  - Enlarged team flags (`36px × 26px` on mobile, `38px × 28px` on desktop) to align with the score box height, with a `10px` gap between team names and flags.
  - Reclaimed horizontal space in [`base.html`](templates/tournament/base.html) and [`index.html`](templates/tournament/index.html) (`px-2`, `.pred-card-shell`, responsive `#mainMenuNav`, wrapping tournament banner), hid secondary standings columns (`V`, `O`, `F`, `GM`, `Grupp`) below `576px`, prevented iOS Safari auto-zoom (`1rem` + `inputmode="numeric"`), fixed Knockout tiebreaker overlap, and added a sticky mobile save bar (`.mobile-sticky-save-bar`).
- **Hub Pool-Admin Card Cleanup**:
  - Removed per-pool direct buttons in [`hub.html`](templates/tournament/hub.html) to show only the single **Mina Pooler** CTA with hover-only emerald glow (`.btn-pool-admin-glow`).

### 📋 Commits from DEV (v2.10.0 -> v2.11.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `pending` | `feat(ui)` | Mobile responsive predictions layout, larger flags, sticky save bar, and hub Pool-Admin cleanup |

---

## [v2.10.0] - 2026-11-17

### 🎯 Milestone Highlights
- **Adaptive Group & Knockout Import Architecture**:
  - Added [`build_first_round_pairings`](tournament/services/matches_knockout_agent.py), [`extract_group_labels`](tournament/services/matches_knockout_agent.py), [`is_bronze_stage`](tournament/services/matches_knockout_agent.py), and [`is_final_stage`](tournament/services/matches_knockout_agent.py) to dynamically generate first-round knockout brackets for `1`, `2`, `3`, `4`, `6`, and `8+` group setups (fixing 2-group Quarterfinal crossovers like `1A vs 4B`, `2A vs 3B`, `1B vs 4A`, `2B vs 3A`).
  - Filtered out Roman-numeral `Division I/II/III` headings and empty stray groups in `GroupsTeamsAgent`, `SkeletonBuilder`, and `convert_scanned_to_live_tournament`.
  - Excluded placeholder/relegation matches (e.g. `A5 (TBD) vs B5 (TBD)`) from round-robin groups and separated Bronze/3rd-place vs Final stage wiring in `ensure_complete_knockout_bracket` to prevent duplicate knockout matches.
- **Security, Concurrency & Deployment Hardening**:
  - Updated `core/settings.py` to load all `.env` key-value pairs, fail closed on insecure `SECRET_KEY` / `HERRKLUBB_SSO_SECRET` / `ALLOWED_HOSTS` when `DJANGO_DEBUG=False`, and enable SQLite `timeout=20` + `WAL` journal mode.
  - Upgraded `GeminiRateLimiter` to coordinate the 14 RPM ceiling and 429 cooldowns across processes via `fcntl.flock` + shared temp state file.
  - Completed `requirements.txt` (`beautifulsoup4`, `gunicorn`, `pydantic`, `requests`), updated `deploy.sh` with dependency sync + `manage.py check` + Gunicorn fallback, removed dead `tournament/views_legacy.py`, moved root `test_*.py` scripts to `scripts/`, and updated `.gitignore`.

### 📋 Commits from DEV (v2.9.0 -> v2.10.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `pending` | `feat(scout)` | Adaptive group/knockout import, cross-process rate limiter, and infra hardening |

---

## [v2.9.0] - 2026-09-16

### 🎯 Milestone Highlights
- **AI Tournament Scout Automation, Under-Survey Scheduling & Tree Logging**:
  - **Automated Monthly General Scan**: Full webscan and deepscan across AllSportDB, Wikipedia, and Google Gemini AI Search Grounding executed automatically on the 1st of every month to discover and analyze upcoming tournaments.
  - **Weekly Under-Survey Deepscan with Custom Start Dates**: Added `survey_start_date` to `ScannedTournament` (migration `0068`), allowing pool administrators and engine admins to configure specific start dates for weekly scans of tournaments marked as "Under Survey" (`WATCHLIST`).
  - **Tree-Structured Scan Logger**: Implemented `ScoutScanLogger` outputting to `logs/scout_scans.log` with total found tournaments at the highest level of the tree structure, followed by scan type, accepted/due items, and rejected/pending items with audit reasons.
  - **Management Command (`run_scout_automation`)**: Added comprehensive CLI runner supporting `--type monthly`, `--type weekly`, `--type auto`, and `--force`.
  - **Engine Admin UI & AJAX Controls**: Added "Skanningslogg" action button opening `#scoutLogModal` with real-time log viewing and test triggers, plus `#surveyDateModal` and card controls to set or adjust weekly scan start dates.

### 📋 Commits from DEV (v2.8.2 -> v2.9.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `90358f2` | `feat(scout)` | Automated monthly & weekly scout scans, custom survey start dates, and tree logging |

---

## [v2.8.2] - 2026-09-11

### 🎯 Milestone Highlights
- **UI/UX Streamlining, Design System Consolidation & CSS Utility Harmonization**:
  - **CSS Design System & Utility Suite**: Added missing fractional `.5`-step spacing and typography classes to `style.css` (`.me-1.5`, `.py-2.5`, `.gap-1.5`, `.fs-8`, etc.), canonical utility classes (`.auth-card`, `.card-dark`, `.form-dark`, `.hover-lift`, `.terms-section-num`), and complete base styles for `.btn-emerald` (gradient, shadow, border-radius).
  - **Auth & Onboarding Streamlining**: Standardized `register.html`, `login.html`, `request_pool_admin.html`, and `set_password.html` with `.auth-card` and `.form-dark`. Harmonized brand title to "Prediction Engine" and replaced non-free FontAwesome Pro icons (`fa-shield-check`, `fa-lock-check`) with free FA equivalents (`fa-shield-halved`, `fa-lock`).
  - **Tournament Switcher Modal & Dashboard Layout**: Replaced low-contrast tournament select button in `#tournamentSelectModal` with high-contrast emerald CTA (`Välj →`) and active indicator (`✓ Aktiv`). Completely removed redundant "Godkänd & Verifierad" badge. Preserved explicit 3-column CSS Grid on dashboard (*Nästa Match* + *Senaste Resultat* row 1, *Kommande Matcher* row 2, and *Topplistan* full height column 3).
  - **Analys & Insikter & Template Cleanup**: Removed subtitle badges "Samlad Tipsöversikt & Almanacka" and "Tidningskrönika & Specialutgåvor" in `index.html`. Upgraded legacy Bootstrap 3 `btn-xs` to `btn-sm` in `pool_admin.html`. Cleaned up footer copy and removed arbitrary `z-index: 10000` in `base.html`.

### 📋 Commits from DEV (v2.8.1 -> v2.8.2)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `1190285` | `style` | Streamline UI/UX, consolidate CSS utilities, fix Bootstrap classes, and refine dashboard layout |

---

## [v2.8.1] - 2026-09-11

---

## [v2.8.0] - 2026-09-06

### 🎯 Milestone Highlights
- **Editorial Engine & Analys & Insikter Enhancements**:
  - **First Prediction Baseline**: Enforced that AI editorial analysis and insights evaluate exclusively against user initial bracket predictions (`INITIAL_BRACKET`), never actual knockout stages.
  - **Single Player Profile Editorial**: Updated kupongbikt and editorial reporters to handle leagues with a single participant smoothly without division-by-zero or empty stats.
  - **Headline & Typography Polish**: Stripped markdown bold tokens from headlines and taglines, normalized title case Swedish text, and streamlined badge headers ("Galna professorn", "Drömfinalen").
- **Tournament Stage Resolution & Swedish Localization**:
  - **Dynamic Stage Localization**: Added `STAGE_SWEDISH_MAP` to `Match.stage_name` translating all knockout stages (e.g. `13th–16th place` -> `Placering 13–16`, `Play-off round` -> `Play-off`, `Quarterfinals` -> `Kvartsfinal`).
  - **Multi-Group Bracket Resolution**: Improved `BracketResolverService` for crossover play-offs and placement tournaments.
- **Dashboard Match Card UX & Typography Modernization**:
  - **NÄSTA MATCH**: Match stage rendered centered above matchup in bold white header typography (`fw-bold text-white fs-6`), with a clean row gap to the countdown timer.
  - **SENASTE RESULTAT & KOMMANDE MATCHER**: Unified header row to `Datum Tid | Stadie` (left-aligned date/time, right-aligned stage) with borderless, clean layout sharing reference typography.
- **Pool Admin Rules & Point Configuration**:
  - Added custom point rule configuration and persistence in Pool Admin tournament config view.

### 📋 Commits from DEV (v2.7.2 -> v2.8.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `b7fc850` | `feat(editorial)` | Editorial insights baseline, stage localization, and dashboard match card layout |

---

## [v2.7.2] - 2026-09-05


### 🎯 Milestone Highlights
- **Scraper Ingestion & Fixture Deduplication (Floorball & Multi-Sport)**:
  - **Strategy Overlap Prevention**: Prevented Strategy 3b NLP table mining from reprocessing match rows inside containers (`fevent`, `vevent`, `footballbox`) already handled by Strategies 1 and 2 in `wikipedia_scout.py`, eliminating corrupted duplicates where trailing venue strings were captured into away team names.
  - **Hyphenated Stage Header Recognition**: Expanded `get_preceding_stage` regex to match `play[\s\-]off`, `knock[\s\-]out`, `bracket`, `bronze`, and `placement`, ensuring playoff matches are properly categorized rather than cascading into the preceding group (e.g. `Group D`).
  - **Venue Suffix Sanitization**: Expanded `_clean_team_name` in `llm_wikipedia_scout.py` to strip Nordic and European arenas, sports halls, and cities (`Kauppi`, `Hakametsä`, `Nokia`, `Ice Hall`, `Sports Center`, `Tampere`, etc.).
  - **Intelligent Team Snapping & Deduplication**:
    - In `matches_knockout_agent.py`, added team snapping against known group teams and expanded knockout stage regex, guaranteeing candidate teams snap to authentic names and deduplicate.
    - In `scout_service.py` (`convert_scanned_to_live_tournament`), added team snapping against created teams, dynamic stage resolution, and duplicate match prevention.
  - **Database Cleanup (PRD & DEV)**:
    - Purged 24 corrupted duplicate matches (matches 40–63) and 8 generic skeleton placeholders from *Men's World Floorball Championships 2026*.
    - Reassigned playoff matches (matches 25–28) from `Group D` to a dedicated `Play-off round` knockout stage with `group=None`.
  - **Qualifying Tables & Best Thirds Conditional Gating**:
    - Strictly gated the "Bästa Treor", "Rankade Grupptvåor", and "Ranking Värdnationer" section buttons and tab content by `active_tournament.has_best_thirds_table`, `has_runners_up_table`, and `has_host_ranking_table`.
    - Fixed `hasBestThirdsTable` and `isQualifyingTournament` in `predictions_content.html` standings JS to reflect actual tournament settings instead of defaulting to true for all non-qualifying tournaments, correctly rendering clean 2-team direct qualification lines for tournaments without a cross-group ranking table (e.g. *Men's World Floorball Championships 2026*).
    - In `dashboard.py`, set `thirds_prediction_status = None` when neither `has_best_thirds_table` nor `has_runners_up_table` is enabled.

### 📋 Commits from DEV (v2.7.1 -> v2.7.2)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `7567beb` | `fix(scout)` | Prevent duplicate venue-mangled matches and fix hyphenated playoff stages |
| `9ded4b9` | `fix(predictions)` | Gate Best Thirds and qualifying tables by tournament configuration |

---

## [v2.7.1] - 2026-09-05

### 🎯 Milestone Highlights
- **Webscan HTTP 500 & Gunicorn Worker Timeout Resolution**:
  - Capped AI date lookups in `resolve_and_filter_prospect_dates` to newly ingested prospects and max 5 queries per scrape to prevent long worker blocking.
  - Updated `SUPPORTED_MODELS` in `GeminiScoutService` to active models: `gemini-flash-latest`, `gemini-flash-lite-latest`, `gemini-3.1-flash-lite`, and `gemini-3.8-flash`.
  - Added fast-fail `is_in_penalty()` bypass on Gemini rate limiter to instantly skip fallback attempts when quota is in cooldown.
  - Extended Gunicorn worker timeout to 300s in `prediction-admin.service` on PRD.
  - Improved user feedback in Engine Admin when zero new prospects are discovered.
- **Scoring Engine Parity & Knockout Advancement**:
  - Centralized knockout point calculation in `tournament/services/scoring.py` with canonical helpers `get_knockout_stage_point_value`, `get_third_place_qualifying_point_value`, and `evaluate_knockout_prediction_match`.
  - Fixed hardcoded `tp_pts = 0` in `CacheService` to correctly reward third-place predictions.
  - Aligned `dashboard.py` and `CacheService` for dual-phase prediction scoring (`INITIAL_BRACKET` and `ACTUAL_KNOCKOUT`).
- **Sport Categorization & Field Hockey / EuroHockey Resolution**:
  - Expanded `detect_sport_from_title` in `tournament_filter.py` with word-boundary keyword matching across all H2H team sports (`Field Hockey`, `Cricket`, `Netball`, `American Football`, `Water Polo`, `Lacrosse`, `Bandy`).
  - Unified `infer_sport_from_title` in `scout_service.py` to delegate directly to `detect_sport_from_title`, preventing keyword drift and false Football fallbacks.
  - Added infobox row and lead paragraph sport extraction to `WikipediaScout.audit_infobox_only()`.
  - Expanded `ALLSPORTDB_SPORTS_MAP` and updated `infer_sport` in `dashboard.py` to recognize `Field Hockey` (`🏑`), `Netball` (`🏐`), `Cricket` (`🏏`), and `American Football` (`🏈`).
  - Updated Engine Admin Section 1 and JavaScript sport badge rendering for `Field Hockey` (`🏑 Landhockey`) and other H2H sports.
- **My Predictions Navigation & Glowing Button Status**:
  - Removed text underline from section buttons (`#tournamentTab .nav-link`) in `predictions_content.html`.
  - Added glowing bottom borders with 4 status indicators:
    - **Green**: Predictions all set (all matches and questions completed).
    - **Red**: Predictions not set (unpredicted or incomplete matches/questions).
    - **Blue**: Predictions not applicable yet (e.g. *Äkta Slutspel* before actual knockout stage opens, or *Bästa Treor* before all group predictions are filled).
    - **Grey**: Predictions not needed at all (e.g. Qualifying tables such as *Rankade Grupptvåor* and *Ranking Värdnationer*).
  - Implemented real-time dynamic glow updates (`updateSectionButtonGlows()`) on score inputs, tiebreaker clicks, and tab switching.

### 📦 Database Migrations Introduced
- `0067_alter_staticinsight_category`: Updated category choices for static insights almanac.

### 📋 Commits from DEV (v2.7.0 -> v2.7.1)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `5391a16` | `feat(scout)` | Fix webscan timeout, rate limiter cascade, and scoring engine parity |
| `6b884d1` | `style(predictions)` | Add glowing bottom status (Green, Red, Blue, Grey) to section buttons |

---

## [v2.7.0] - 2026-09-03


### 🎯 Milestone Highlights
- **AI Tournament Scout & Gemini 3.8 Flash**:
  - Upgraded AI Scout default model to Google Gemini 3.8 Flash (`gemini-3.8-flash`).
  - Added automated graceful fallback for search grounding HTTP 429 errors (retries immediately without grounding and bypasses the 60s cooldown penalty).
  - Robust JSON parser supporting both arrays `[...]` and objects `{...}` across all sub-agents.
  - Title year regex filtering purging past tournaments with null start dates.
  - Fixed property assignment safety on `prospect.payload['scouting_audit']['next_rescan_date']`.
- **Actual Knockout Dual Predictions & Dynamic Stage Gazette**:
  - Implemented dual prediction lifecycle: participants make initial bracket predictions (`INITIAL_BRACKET`) and update predictions during the actual knockout window (`ACTUAL_KNOCKOUT`).
  - Automated knockout window state detection and kickoff locking.
  - Tournament Editorial Engine v2.0 & v2.1 with dynamic multi-role avatars and stage gazette.
- **Test Suite Performance & Hermetic Safety**:
  - **11x Speedup**: Total test suite runtime dropped from **246.98s (~4.1 min)** down to **17.39s**.
  - **Zero Gemini Quota Spent**: All 120 tests run hermetically offline with zero live Gemini API or external network calls.
  - **Opt-In Live API Protection**: Live API tests isolated behind `@tag('live_api')` and `RUN_LIVE_GEMINI_TESTS=1` gating with explicit user permission.
  - **Fast MD5 Password Hasher**: Enabled `MD5PasswordHasher` exclusively for test runs (`if 'test' in sys.argv`).

### 📦 Database Migrations Introduced
- `0065_expanded_static_insight_categories`: Expanded static insight categories for editorial engine.
- `0066_actual_knockout_dual_predictions`: Added support for dual match prediction phases (`INITIAL_BRACKET` / `ACTUAL_KNOCKOUT`).

### 📋 Commits from DEV (v2.6.0 -> v2.7.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `6aa9f1a` | `perf(test)` | Add fast password hasher for test runner and cache isolation (22s full suite) |
| `91345b1` | `feat(test)` | Optimize test suite to hermetic offline mocks and add Flash 3.8 regression tests |
| `1fe0f68` | `fix(scout)` | Optimize Webscan and Deepscan for Gemini 3.8 Flash and graceful fallback |
| `3bf4e0e` | `chore` | Add gemini-3.8-flash, fix test suite, update documentation, and clean root |
| `74e24b1` | `feat` | Enhance tournament insight cards and knockout match card sizing |
| `6d78ffc` | `feat` | Implement actual knockout stage prediction and centered tiebreaker toggle |
| `c144dda` | `feat` | Enhance result styling, strict qualifying points, separate bronze stage, and progressive knockout bracket build-up |
| `3bee437` | `feat` | Editorial multi-role engine v2.1, avatar postures, and header redesign |
| `410c2a4` | `feat(gazette)`| Add default cover image for all non-Toarp pools |
| `89667d9` | `chore(db)` | Add migration 0065 for expanded static insight categories |
| `f1b8ff5` | `feat` | Implement tournament editorial engine v2.0 & dynamic stage gazette |

---

## [v2.6.0] - 2026-08-29

### 🎯 Milestone Highlights
- **Prediction Lifecycle & Top Action Bar**:
  - Added floating top action bar with lit save button indicating unsaved predictions.
  - Automated kickoff locking preventing edits after match start times.
  - Enhanced Pool Admin dashboard with real-time submission verification and member status tracking.
- **Visual Polish & Assets**:
  - Added default tournament emblem assets (PNG/WebP).
  - Modernized card layouts across player dashboard and predictions view.

### 📋 Commits from DEV (v2.5.0 -> v2.6.0)
| Commit SHA | Type | Description |
| :--- | :--- | :--- |
| `71278c9` | `feat` | Prediction lifecycle, top action bar with lit save button, kickoff auto-lock, and pool-admin enhancements |

---

## [v2.5.0] - 2026-08-27

### 🎯 Milestone Highlights
- **Initial Production Release Blueprint**:
  - Dual-portal Django architecture behind Caddy HTTPS reverse proxy (Port 2028 Player / Port 2029 Engine Admin).
  - Tri-Pillar AI Scout Architecture (5 modular sub-agents for shallow and deep tournament scouting).
  - Strict 30-day runway buffer filtering and date normalization hierarchy.
  - Monochromatic tonal contrast system and WCAG AAA compliance.
  - Superuser isolation: `johansiedberg` strictly restricted to port 2029 engine administration.

### 📦 Database Migrations Introduced
- `0061` through `0064`: Core schema migrations for multi-stage tournaments, point systems, and AI scout prospect models.
