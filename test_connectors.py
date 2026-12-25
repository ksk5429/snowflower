"""Smoke tests for connectors. Verifies adapt() shape and dry-run safety."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from connector_bluesky import BLUESKY_TEXT_LIMIT
from connector_instagram import IG_CAPTION_LIMIT
from connector_linkedin import LINKEDIN_API_VERSION, LINKEDIN_TEXT_LIMIT, to_little
from connector_threads import THREADS_TEXT_LIMIT
from connector_tiktok import TIKTOK_CAPTION_LIMIT
from connector_x import X_TEXT_LIMIT
from connector_youtube import YOUTUBE_DESCRIPTION_LIMIT
from connectors_registry import REGISTRY, get_connector
from models import Episode
from snowflower import _load_episode, app

EP001 = Path(__file__).parent / "ep001_episode.yaml"

TEXT_LIMITS = {
    "bluesky": BLUESKY_TEXT_LIMIT,
    "instagram": IG_CAPTION_LIMIT,
    "linkedin": LINKEDIN_TEXT_LIMIT,
    "threads": THREADS_TEXT_LIMIT,
    "tiktok": TIKTOK_CAPTION_LIMIT,
    "x": X_TEXT_LIMIT,
    "youtube": YOUTUBE_DESCRIPTION_LIMIT,
}

# The "sample disclosed" footer of template_disclosure.md with names filled in.
SAMPLE_FOOTER = (
    "Disclosure: Quha sent us a Zono 2 for review. We were not paid. They did not see this "
    "piece before publication. snowflower retains full editorial control."
)


@pytest.fixture
def sample_episode() -> Episode:
    return Episode(
        id="test-ep",
        title="Test episode for connector adapt()",
        description="Short description.",
        tags=["accessibility", "testing"],
        long_form_text="Long form body text. " * 50,
        short_text="Short hook.",
        disclosure_kind="neutral",
        disclosure_text="snowflower is independent editorial.",
        target_languages=["en", "ko"],
    )


@pytest.mark.parametrize("name", list(REGISTRY))
def test_adapt_returns_post(name: str, sample_episode: Episode) -> None:
    c = get_connector(name)
    post = c.adapt(sample_episode)
    assert post.platform == name
    assert post.episode_id == sample_episode.id
    assert isinstance(post.text, str)
    assert post.text


@pytest.mark.parametrize("name", list(REGISTRY))
def test_dry_run_makes_no_api_calls(name: str, sample_episode: Episode) -> None:
    c = get_connector(name)
    post = c.adapt(sample_episode)
    result = c.publish(post, dry_run=True)
    assert result.platform == name
    assert result.status in {"dry_run", "blocked_manual_only", "blocked_no_credentials"}


@pytest.mark.parametrize("name", list(REGISTRY))
def test_health_check_returns_dict(name: str) -> None:
    c = get_connector(name)
    h = c.health_check()
    assert h["name"] == name
    assert "ready" in h


# DISCLOSURE.md, hard rule 4: the disclosure is part of the post itself.


def _long_episode(**changes) -> Episode:
    fields = {
        "id": "long-ep",
        "title": "Long episode",
        "description": "word " * 2000,
        "tags": ["accessibility", "head mouse"],
        "long_form_text": "word " * 2000,
        "short_text": "word " * 2000,
        "disclosure_kind": "sample",
        "disclosure_text": SAMPLE_FOOTER,
    }
    return Episode(**{**fields, **changes})


@pytest.mark.parametrize("kind", ["sample", "attribution"])
@pytest.mark.parametrize("name", list(REGISTRY))
def test_long_post_keeps_the_whole_disclosure(name: str, kind: str) -> None:
    text = get_connector(name).adapt(_long_episode(disclosure_kind=kind)).text
    assert SAMPLE_FOOTER in text
    assert len(text) <= TEXT_LIMITS.get(name, len(text))


def test_long_sponsored_post_on_x_keeps_the_ad_label() -> None:
    footer = "#ad - Sponsored by Brand. " + "We keep editorial control. " * 12
    text = get_connector("x").adapt(
        _long_episode(disclosure_kind="sponsored", disclosure_text=footer)
    ).text
    assert text.endswith("#ad")
    assert len(text) <= X_TEXT_LIMIT


@pytest.mark.parametrize("name", [n for n in REGISTRY if n != "x"])
def test_shipped_episode_keeps_its_whole_disclosure(name: str) -> None:
    episode = _load_episode(EP001)
    text = get_connector(name).adapt(episode).text
    assert episode.disclosure_text.strip() in text


@pytest.mark.parametrize("name", list(TEXT_LIMITS))
def test_disclosure_that_cannot_fit_is_an_error(name: str) -> None:
    too_long = "x" * TEXT_LIMITS[name]
    with pytest.raises(ValueError, match="disclosure"):
        get_connector(name).adapt(_long_episode(disclosure_text=too_long))


@pytest.mark.parametrize("kind", ["sample", "sponsored", "attribution"])
def test_episode_that_owes_a_disclosure_must_have_one(kind: str) -> None:
    with pytest.raises(ValueError, match="disclosure_text"):
        _long_episode(disclosure_kind=kind, disclosure_text=" \n")


def test_publish_goes_on_after_a_platform_without_room(tmp_path: Path) -> None:
    episode = tmp_path / "ep.yaml"
    shutil.copy(EP001, episode)
    text = episode.read_text(encoding="utf-8").split("disclosure_kind:")[0]
    episode.write_text(
        text + f"disclosure_kind: sample\ndisclosure_text: {'x' * BLUESKY_TEXT_LIMIT}\n",
        encoding="utf-8",
    )
    args = ["publish", "--episode", str(episode), "--dry-run", "--platforms", "bluesky,linkedin"]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    saved = json.loads((tmp_path / "ep001_results.json").read_text(encoding="utf-8"))
    assert [(r["platform"], r["status"]) for r in saved] == [
        ("bluesky", "error"),
        ("linkedin", "dry_run"),
    ]
    assert "disclosure" in saved[0]["error"]


def test_dry_run_shows_the_text_that_would_be_posted(tmp_path: Path) -> None:
    episode = tmp_path / "ep.yaml"
    shutil.copy(EP001, episode)
    args = ["publish", "--episode", str(episode), "--dry-run", "--platforms", "bluesky"]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 0, result.output
    post = get_connector("bluesky").adapt(_load_episode(EP001)).text
    assert "…" in post  # the sample's disclosure leaves no room for the whole text
    assert "".join(post.split()) in "".join(result.output.split())


# Request formats, compared with the platforms' public documentation. Nothing is sent.


class _Answer:
    text = ""

    def __init__(self, status_code: int, data: dict | None = None, headers: dict | None = None):
        self.status_code = status_code
        self.headers = headers or {}
        self._data = data or {}

    def json(self) -> dict:
        return self._data


@pytest.fixture
def fake_post(monkeypatch: pytest.MonkeyPatch):
    """Record calls of requests.post and answer them from a list."""
    calls: list[dict] = []
    answers: list[_Answer] = []

    def post(url: str, **kwargs) -> _Answer:
        calls.append({"url": url, **kwargs})
        return answers.pop(0)

    monkeypatch.setattr("requests.post", post)
    return calls, answers


def test_linkedin_request(fake_post, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    token = tmp_path / "token.json"
    token.write_text('{"access_token": "test"}', encoding="utf-8")
    monkeypatch.setenv("LINKEDIN_TOKEN_PATH", str(token))
    monkeypatch.setenv("LINKEDIN_AUTHOR_URN", "urn:li:person:test")
    calls, answers = fake_post
    answers.append(_Answer(201, headers={"x-restli-id": "urn:li:share:1"}))

    connector = get_connector("linkedin")
    result = connector.publish(connector.adapt(_load_episode(EP001)), dry_run=False)

    assert result.status == "published", result.error
    assert result.url == "https://www.linkedin.com/feed/update/urn:li:share:1"
    [call] = calls
    assert call["url"] == "https://api.linkedin.com/rest/posts"
    assert call["headers"]["LinkedIn-Version"] == LINKEDIN_API_VERSION
    assert r"mice \(Quha Zono 2, Glassouse\)" in call["json"]["commentary"]


@pytest.mark.parametrize(
    ("plain", "little"),
    [
        ("a (b) [c] {d} <e>", r"a \(b\) \[c\] \{d\} \<e\>"),
        (r"1*2_3~4|5@6\7", r"1\*2\_3\~4\|5\@6\\7"),
        ("#ad - C# and # alone", r"#ad - C\# and \# alone"),
    ],
)
def test_linkedin_reserved_characters_are_escaped(plain: str, little: str) -> None:
    assert to_little(plain) == little


def test_beehiiv_creates_a_draft(fake_post, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BEEHIIV_API_KEY", "test")
    monkeypatch.setenv("BEEHIIV_PUBLICATION_ID", "pub_test")
    calls, answers = fake_post
    answers.append(_Answer(201, {"data": {"id": "post_1"}}))

    connector = get_connector("beehiiv")
    result = connector.publish(connector.adapt(_load_episode(EP001)), dry_run=False)

    assert (result.status, result.post_id) == ("queued", "post_1"), result.error
    [call] = calls
    assert call["url"] == "https://api.beehiiv.com/v2/publications/pub_test/posts"
    assert set(call["json"]) == {"title", "subtitle", "body_content", "status"}
    assert call["json"]["status"] == "draft"


@pytest.fixture
def stibee_account(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STIBEE_API_KEY", "test")
    monkeypatch.setenv("STIBEE_LIST_ID", "1234")
    monkeypatch.setenv("STIBEE_SENDER_EMAIL", "editor@example.com")
    monkeypatch.delenv("STIBEE_SENDER_NAME", raising=False)


def test_stibee_creates_a_draft_and_does_not_send_it(fake_post, stibee_account) -> None:
    calls, answers = fake_post
    answers += [_Answer(200, {"id": 77}), _Answer(200)]

    connector = get_connector("stibee")
    episode = _load_episode(EP001)
    result = connector.publish(connector.adapt(episode), dry_run=False)

    assert (result.status, result.post_id) == ("queued", "77"), result.error
    create, content = calls  # a third call would be a send
    assert create["url"] == "https://api.stibee.com/v2/emails"
    assert create["json"] == {
        "subject": episode.title,
        "senderEmail": "editor@example.com",
        "senderName": "snowflower",
        "listId": 1234,
    }
    assert content["url"] == "https://api.stibee.com/v2/emails/77/content"
    assert content["headers"]["Content-Type"].startswith("text/html")
    assert episode.disclosure_text.strip() in content["data"].decode()


def test_stibee_reports_a_draft_without_content(fake_post, stibee_account) -> None:
    calls, answers = fake_post
    answers += [_Answer(200, {"id": 77}), _Answer(400)]
    connector = get_connector("stibee")
    result = connector.publish(connector.adapt(_load_episode(EP001)), dry_run=False)
    assert result.status == "error"
    assert "draft 77" in result.error
    assert len(calls) == 2
