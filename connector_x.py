"""X (Twitter) API v2 connector — pay per use, no subscription.

Cost on 2026-12-25: $0.015 per post, $0.20 per post with a link, $0.005 per post read:
https://docs.x.com/x-api/getting-started/pricing
Implementation deferred until API credits are bought in Sprint 2+.
"""

from __future__ import annotations

import os

from base_connector import Connector, fit_with_disclosure
from models import Episode, Post, PublishResult


X_TEXT_LIMIT = 280


class XConnector(Connector):
    name = "x"
    requires_oauth = True
    requires_app_review = False
    notes = "API v2 pay-per-use; posting not written yet (Sprint 2)"

    def adapt(self, episode: Episode) -> Post:
        text = (episode.short_text or episode.title).rstrip()
        disclosure = episode.disclosure_text.strip()
        if len(text) + len("\n\n") + len(disclosure) > X_TEXT_LIMIT:
            # Too long together. Sponsored falls back to "#ad"; the neutral footer is left out,
            # because DISCLOSURE.md lists it as recommended, not required. The other kinds stay
            # whole and the text before them is shortened.
            short_forms = {"sponsored": "#ad", "neutral": ""}
            disclosure = short_forms.get(episode.disclosure_kind, disclosure)
        text = fit_with_disclosure(text, disclosure, X_TEXT_LIMIT)

        return Post(
            episode_id=episode.id,
            platform=self.name,
            text=text,
            media=episode.image_paths[:4],
            extras={},
        )

    def health_check(self) -> dict:
        base = super().health_check()
        base["ready"] = bool(
            os.getenv("X_API_KEY") and os.getenv("X_API_SECRET") and os.getenv("X_ACCESS_TOKEN")
        )
        return base

    def publish(self, post: Post, *, dry_run: bool = True) -> PublishResult:
        if dry_run:
            return self._dry(post, f"Would post to X ({len(post.text)} chars)")
        if not os.getenv("X_BEARER_TOKEN"):
            return self._blocked("creds")
        return PublishResult(
            platform=self.name,
            status="not_implemented",
            note="X v2 client wiring deferred to Sprint 2 once API credits are bought",
        )
