# snowflower

**An independent accessibility-input-tech channel and content engine.**
**눈꽃 — 손 없이 사는 사람들을 위한 입력 기술 리뷰.**

> Coverage of hands-free, eyes-free, and assistive input technology — MouthPad, Tobii, Quha, Glassouse, AssistiveTouch, and adjacent.
> Independent. Editorial. Fair-coverage. Not affiliated with any covered brand.

---

## Status

| | |
|---|---|
| Stage | The engine was built in April 2026 and works in dry-run. No live post, review or video is recorded in this repository. |
| Works today | The install, `health-check` and `publish --dry-run` for all 11 platforms. All 85 offline tests pass. |
| Posting code written, no live run recorded | Bluesky, LinkedIn and Threads (post at once), YouTube (uploads as private), Beehiiv and Stibee (create a draft; both need a Pro plan or higher for this). |
| Not written yet | Posting to X, TikTok and Instagram. Reading metrics: `measure.py` fills in zeros. LinkedIn carousel slides. The measuring program that `methodology.md` describes. |
| Manual by design | Reddit and Naver Blog. |
| Missing | The site `snowflower.tech`, which the disclosure templates link to, is not online yet (25 Dec 2026). |
| Last checked | 25 Dec 2026, by an AI agent (installed the packages, ran the tests and a dry run on Python 3.12 with the network blocked, compared the requests to LinkedIn, Beehiiv and Stibee with their public documentation); no person has checked this. |

---

## Two outputs

| | What it is | Why it exists |
|---|---|---|
| **The engine** | A flat-folder Python content pipeline that takes one source asset and fans it out to YouTube / LinkedIn / Bluesky / Threads / TikTok / Instagram / Naver Blog / Reddit / newsletter | Sellable IP — eventually licensable to accessibility-tech vendors |
| **The channel** | snowflower — a real publishing brand running on the engine | Proof. Demonstrates the engine works in market before any pitch |

**Pitch arc:** Run snowflower for 90 days. Reach 5–15k followers across the stack. Pitch the proof to augmental.tech (and, if they pass, Tobii / Quha / Glassouse) as anchor sponsor or content lead.

See `pitch_deck.md`.

---

## Editorial scope

snowflower covers **hands-free and assistive input devices**, broadly:

- **Worn:** MouthPad^, Quha Zono, Glassouse, head-mouse arrays
- **Optical:** Tobii Eye Tracker 5, gaze-input research
- **Software:** Apple AssistiveTouch + Voice Control, Windows Eye Control, Android Switch Access, Talon Voice
- **Adjacent:** AirPods Live Speech, BCIs (Neuralink-class research), foot pedals, sip-and-puff

Coverage rule: **no exclusive promotion of any single brand**. Every episode covers multiple options or includes a comparison footer pointing to alternatives.

---

## Stack

| Tier | Platform | Role |
|---|---|---|
| 1 | YouTube long-form + Shorts | Hero (demos, mini-docs) |
| 1 | LinkedIn | B2B (schools, VA, Medicaid, OT/PT, insurers) |
| 1 | Bluesky | Tech-leaning audience, accessibility researchers |
| 1 | **Beehiiv newsletter** | **Owned audience — the asset augmental will pay against** |
| 2 | Threads | Cheap mirror |
| 2 | Instagram Reels | Visual mirror (post Meta App Review 1–4 wk) |
| 2 | TikTok | #DisabilityTikTok discovery (post audit 5–10 days) |
| 2 | X (Twitter) | AI/research-side reach (pay-per-use ~$5–17/mo) |
| 3 | Reddit | r/disability, r/als, r/SCI, r/MultipleSclerosis, ... — **manual** |
| 3 | HN | Quarterly when SDK / OSS artifact ships — **manual** |
| KR-1 | YouTube KR | Korean voiceover + 자막 |
| KR-1 | LinkedIn KR | KEAD / 보건복지부 / 보조공학연구소 reach |
| KR-2 | Stibee newsletter | Korean OT/PT/특수교육 list |
| KR-2 | Naver Blog | Korean SEO (cron = 정지 risk → **manual**) |

Budget: $30 floor / $90 ceiling per month.

---

## Layout

Flat. All Python files at root. No package structure.

```
snowflower/
├── README.md, DISCLOSURE.md, methodology.md, accounts_setup.md
├── pitch_deck.md, research_findings.md
├── generate_report.py, snowflower_strategy_report.docx
├── pytest.ini, requirements.txt, .gitignore, .env.example
├── snowflower.py            # CLI entry point
├── models.py                # Episode / Post / PublishResult
├── base_connector.py        # ABC
├── connectors_registry.py   # name → class map
├── measure.py               # metrics aggregator
├── connector_*.py           # 11 platform connectors
├── transformer_*.py         # 5 source-asset transformers
├── auth_*.py                # 3 OAuth/login helpers
├── ep001_episode.yaml       # source content for episode 001
├── template_*.md            # title formulas, disclosure footers
└── test_connectors.py       # offline tests
```

---

## Quick start

No account is needed for steps 1 to 3, and nothing is posted.

```bash
# 1. Get the code and install the packages into a venv (checked with Python 3.12)
git clone https://github.com/ksk5429/snowflower
cd snowflower
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# 2. Run the tests
python -m pytest

# 3. See which platforms have credentials, then dry-run an episode: it shows the text of each post (no API calls)
python snowflower.py health-check
python snowflower.py publish --episode ep001_episode.yaml --dry-run
```

Posting for real needs accounts and credentials first (`accounts_setup.md`). These steps were not run in the last check.

```bash
# 4. Fill in .env, then log in (the first two open a browser)
cp .env.example .env
python auth_youtube.py
python auth_linkedin.py
python auth_bluesky.py

# 5. Post to the platforms you name. Read the dry run first: a text that is too long is cut. The
#    disclosure of the sample leaves room for only about 55 characters on Bluesky
python snowflower.py publish --episode ep001_episode.yaml --live --platforms bluesky
```

Always name the platforms with `--live`. Without `--platforms` it goes to every platform that has credentials. YouTube also needs a video file in the episode; `ep001` has none yet.

---

## Documents and next step

**Account creation:** see `accounts_setup.md` for the work-along checklist with handle choices, bio templates, and per-platform OAuth instructions.

**Test methodology:** every device review references `methodology.md` (RTINGS-style measurement framework — Fitts's law throughput, NASA-TLX, Borg CR10, funding-path cost). Open for community review via Issues.

**Strategy & playbook:** `research_findings.md` synthesizes 4 deep-research streams into a 90-day execution plan. `pitch_deck.md` shows the augmental.tech pitch structure (audience-density-first, not subscriber-count-first).

Next: Sprint 1 — first real publish. Recommended source: `ep001_episode.yaml` (Apple AssistiveTouch primer; free, no hardware purchase).

See `DISCLOSURE.md` for legal disclosure templates (US FTC + Korea 표시·광고법).
