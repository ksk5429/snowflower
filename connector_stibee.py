"""Stibee connector — Korean newsletter REST API v2.

Creates a draft in two calls: POST /emails, then POST /emails/{id}/content. Sending stays a
manual step in the Stibee UI. The e-mail API needs Stibee's Pro or Enterprise plan.
Reference (checked 2026-12-25): https://developers.stibee.com
"""

from __future__ import annotations

import os

import requests

from base_connector import Connector
from models import Episode, Post, PublishResult


STIBEE_BASE = "https://api.stibee.com/v2"


class StibeeConnector(Connector):
    name = "stibee"
    requires_oauth = False
    requires_app_review = False
    notes = "REST API v2, creates a draft; AccessToken from workspace settings; Pro plan or higher"

    def adapt(self, episode: Episode) -> Post:
        body_html = (episode.long_form_text or episode.description).replace("\n", "<br>")
        if episode.disclosure_text:
            body_html += (
                f"<hr><p style='font-size:0.85em;color:#888'>{episode.disclosure_text}</p>"
            )
        return Post(
            episode_id=episode.id,
            platform=self.name,
            text=body_html,
            extras={"subject": episode.title, "list_id": os.getenv("STIBEE_LIST_ID", "")},
        )

    def health_check(self) -> dict:
        base = super().health_check()
        base["ready"] = bool(
            os.getenv("STIBEE_API_KEY")
            and os.getenv("STIBEE_LIST_ID")
            and os.getenv("STIBEE_SENDER_EMAIL")
        )
        return base

    def publish(self, post: Post, *, dry_run: bool = True) -> PublishResult:
        if dry_run:
            return self._dry(post, "Would create a draft in Stibee")
        api_key = os.getenv("STIBEE_API_KEY")
        list_id = post.extras.get("list_id")
        sender_email = os.getenv("STIBEE_SENDER_EMAIL")
        if not (api_key and list_id and sender_email):
            return self._blocked("creds")

        try:
            created = requests.post(
                f"{STIBEE_BASE}/emails",
                headers={"AccessToken": api_key},
                json={
                    "subject": post.extras.get("subject", ""),
                    "senderEmail": sender_email,
                    "senderName": os.getenv("STIBEE_SENDER_NAME") or "snowflower",
                    "listId": int(list_id),
                },
                timeout=30,
            )
            if created.status_code != 200:
                return self._err(f"create HTTP {created.status_code}: {created.text[:300]}")
            email_id = created.json()["id"]

            content = requests.post(
                f"{STIBEE_BASE}/emails/{email_id}/content",
                headers={"AccessToken": api_key, "Content-Type": "text/html; charset=utf-8"},
                data=f"<html><body>{post.text}</body></html>".encode(),
                timeout=30,
            )
            if content.status_code != 200:
                return self._err(
                    f"content HTTP {content.status_code}: {content.text[:300]} "
                    f"(draft {email_id} exists without content)"
                )
            return PublishResult(
                platform=self.name,
                status="queued",
                post_id=str(email_id),
                note="draft created; review and send it in the Stibee UI",
            )
        except Exception as e:  # noqa: BLE001
            return self._err(f"{type(e).__name__}: {e}")
