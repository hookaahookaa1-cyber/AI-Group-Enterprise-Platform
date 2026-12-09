"""Deterministic, dependency-free extraction of public HTML website facts."""

from __future__ import annotations

from datetime import datetime, timezone
from html.parser import HTMLParser
import re
from collections.abc import Callable

from tia.evidence.models import EvidencePolarity
from .models import ExtractedWebsiteFact, WebsiteInspectionContent, WebsitePageDocument


_SPACE = re.compile(r"\\s+")


def _clean(value: str) -> str:
    return _SPACE.sub(" ", value).strip()


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.description = ""
        self.headings: list[str] = []
        self.visible_text: list[str] = []
        self.contacts: list[tuple[str, str]] = []
        self._capture: str | None = None
        self._capture_parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag in {"script", "style", "noscript", "svg", "template"}:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag == "meta" and (values.get("name") or "").casefold() in {"description", "og:description"}:
            self.description = _clean(values.get("content") or self.description)
        if tag in {"title", "h1", "h2", "h3"}:
            self._capture = tag
            self._capture_parts = []
        if tag == "a":
            href = values.get("href") or ""
            if href.casefold().startswith(("mailto:", "tel:")):
                self.contacts.append((href.split(":", 1)[0].casefold(), href.split(":", 1)[1]))

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript", "svg", "template"} and self._skip_depth:
            self._skip_depth -= 1
            return
        if self._skip_depth:
            return
        if self._capture == tag:
            value = _clean(" ".join(self._capture_parts))
            if value:
                if tag == "title":
                    self.title_parts.append(value)
                else:
                    self.headings.append(value)
            self._capture = None
            self._capture_parts = []

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        value = _clean(data)
        if not value:
            return
        self.visible_text.append(value)
        if self._capture is not None:
            self._capture_parts.append(value)


class BasicHTMLWebsiteInspectionAdapter:
    """Extract explicit page metadata, headings and published contact links.

    This parser does not infer manufacturer status, certifications, capacity,
    regulatory eligibility or product conformity. Those require separate evidence.
    """

    def __init__(
        self, *, clock: Callable[[], datetime] | None = None,
        max_text_chars: int = 12000, max_facts: int = 40,
    ) -> None:
        if isinstance(max_text_chars, bool) or not isinstance(max_text_chars, int) or max_text_chars < 500:
            raise ValueError("max_text_chars must be an integer of at least 500")
        if isinstance(max_facts, bool) or not isinstance(max_facts, int) or not 1 <= max_facts <= 100:
            raise ValueError("max_facts must be an integer between 1 and 100")
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._max_text_chars = max_text_chars
        self._max_facts = max_facts

    def inspect_document(
        self, document: WebsitePageDocument, *, idempotency_key: str | None = None,
    ) -> WebsiteInspectionContent:
        if not isinstance(document, WebsitePageDocument):
            raise TypeError("document must be a WebsitePageDocument")
        try:
            html = document.body.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("website HTML must be valid UTF-8") from exc
        parser = _PageParser()
        parser.feed(html)
        parser.close()

        title = parser.title_parts[0] if parser.title_parts else ""
        if not title:
            title = parser.headings[0] if parser.headings else "Untitled public website page"
        facts: list[ExtractedWebsiteFact] = []
        seen: set[tuple[str, str]] = set()

        def add(key: str, observation: str, context: str) -> None:
            observation = _clean(observation)
            identity = (key, observation.casefold())
            if observation and identity not in seen and len(facts) < self._max_facts:
                seen.add(identity)
                facts.append(ExtractedWebsiteFact(
                    claim_key=key, observation=observation,
                    polarity=EvidencePolarity.SUPPORTS, context=context,
                ))

        if parser.description:
            add("website_description", parser.description, "HTML meta description")
        for index, heading in enumerate(parser.headings, start=1):
            add("website_heading", heading, f"HTML heading {index}")
        for kind, value in parser.contacts:
            normalized = _clean(value)
            if normalized:
                add(f"published_{kind}", normalized, f"Published {kind} link")
        text = _clean(" ".join(parser.visible_text))[:self._max_text_chars]
        if text:
            add("website_page_text", text, "Visible HTML text; bounded extraction")
        if not facts:
            raise ValueError("HTML page contains no extractable public facts")

        inspected_at = self._clock()
        if not isinstance(inspected_at, datetime) or inspected_at.tzinfo is None:
            raise ValueError("clock must return a timezone-aware datetime")
        return WebsiteInspectionContent(
            page_title=title,
            inspected_at=inspected_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
            facts=tuple(facts),
        )
