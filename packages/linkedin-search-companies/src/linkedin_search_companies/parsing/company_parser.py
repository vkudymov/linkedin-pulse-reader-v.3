from __future__ import annotations

import re
from contextlib import suppress
from urllib.parse import urlparse

from playwright.sync_api import Locator, Page

from linkedin_search_companies.models.company import Company

_COMPANY_RE = re.compile(r"/company/([^/?#]+)", re.IGNORECASE)
_COUNT_NUM_RE = r"[\d](?:[\d\s.,]*\d)?"
_COUNT_SUFFIX_RE = r"тыс\.?|млн\.?|million|thousand|[KM]"
_COUNT_RE = re.compile(rf"({_COUNT_NUM_RE})\s*({_COUNT_SUFFIX_RE})?", re.IGNORECASE)
_HIRING_RE = re.compile(r"(?i)\b(hiring|jobs|ваканси|нанима)\w*")
_FOLLOW_RE = re.compile(r"(?i)\b(отслеживать|отслеживаете|отслеживающих|follow|following)\b")
_FOLLOWER_LABELS = ("отслеживаю", "подписчик", "followers")
_ASSOCIATED_LABELS = ("связанн", "associated members", "employees on linkedin")
_CHROME_CAPTION_RE = re.compile(
    r"(?i)отслеживает эту страницу|страница от компании|^follow$|^отслеживать$"
)
_WEBSITE_RE = re.compile(r"https?://(?!(?:www\.)?linkedin\.com)[^\s,]+", re.IGNORECASE)
_CHROME_CLOSEST_JS = """el => Boolean(el.closest(
  'header, nav, #global-nav, .global-nav, .global-nav__me, .scaffold-layout__nav, '
  + '.msg-overlay-list-bubble, [data-test-global-nav]'
))"""


def extract_company_id(url: str | None) -> str | None:
    if not url:
        return None
    m = _COMPANY_RE.search(url)
    if not m:
        return None
    slug = m.group(1).strip().rstrip("/")
    return slug or None


def normalize_company_url(url: str | None) -> str | None:
    if not url:
        return None
    raw = url.strip()
    if raw.startswith("/"):
        raw = f"https://www.linkedin.com{raw}"
    slug = extract_company_id(raw)
    if not slug:
        return None
    host = urlparse(raw).netloc or "www.linkedin.com"
    return f"https://{host}/company/{slug}"


def _suffix_multiplier(suffix: str | None) -> int:
    token = re.sub(r"[^a-zа-я]", "", (suffix or "").lower())
    if token in {"k", "тыс", "thousand"}:
        return 1_000
    if token in {"m", "млн", "million"}:
        return 1_000_000
    return 1


def _count_from_groups(raw: str, suffix: str | None) -> int | None:
    token = (raw or "").strip().replace("\xa0", " ")
    if not token:
        return None
    mult = _suffix_multiplier(suffix)
    if mult > 1:
        normalized = token.replace(" ", "").replace(",", ".")
        try:
            value = float(normalized)
        except ValueError:
            return None
        return int(value * mult)
    compact = token.replace(" ", "").replace(",", "").replace(".", "")
    if not compact.isdigit():
        return None
    return int(compact)


def parse_compact_count(text: str | None) -> int | None:
    if not text:
        return None
    m = _COUNT_RE.search(text.replace("\xa0", " "))
    if not m:
        return None
    return _count_from_groups(m.group(1), m.group(2))


def parse_labeled_count(text: str | None, labels: tuple[str, ...]) -> int | None:
    if not text:
        return None
    blob = text.replace("\xa0", " ")
    for label in labels:
        m = re.search(
            rf"({_COUNT_NUM_RE})\s*({_COUNT_SUFFIX_RE})?\s*{label}",
            blob,
            re.IGNORECASE,
        )
        if m:
            value = _count_from_groups(m.group(1), m.group(2))
            if value is not None:
                return value
    return None


def split_specialties(text: str | None) -> tuple[str, ...]:
    if not text:
        return ()
    parts = re.split(r"\s*[•·|,]\s*", text)
    out = [p.strip() for p in parts if p.strip()]
    return tuple(out)


def card_has_jobs(text: str | None) -> bool | None:
    if not text:
        return None
    if _HIRING_RE.search(text):
        return True
    return None


def split_serp_blob(blob: str) -> tuple[str, str]:
    """Split a modern SERP card into (meta prefix, about text after Follow)."""
    raw = re.sub(r"\s+", " ", (blob or "").strip())
    if not raw:
        return "", ""
    m = _FOLLOW_RE.search(raw)
    if not m:
        return raw, ""
    return raw[: m.start()].strip(), raw[m.end() :].strip()


def name_from_serp_meta(*, company_id: str, meta: str) -> str | None:
    if not meta:
        return None
    slug = re.sub(r"[^a-z0-9]+", "", (company_id or "").lower())
    tokens = meta.split()
    taken: list[str] = []
    for tok in tokens:
        taken.append(tok)
        compact = re.sub(r"[^a-z0-9]+", "", " ".join(taken).lower())
        if slug and compact == slug:
            return " ".join(taken)
        if "," in tok:
            taken.pop()
            break
        if len(taken) >= 8:
            break
    if taken and slug and slug.startswith(re.sub(r"[^a-z0-9]+", "", taken[0].lower())):
        return taken[0]
    return None


def is_chrome_caption(text: str | None) -> bool:
    t = re.sub(r"\s+", " ", (text or "").strip())
    if not t:
        return False
    if len(t) < 8:
        return True
    # Social-proof lines like "Code отслеживает эту страницу" appear *inside*
    # real SERP cards (e.g. official SAP). Only drop short captions, not full cards.
    if len(t) > 80:
        return False
    return bool(_CHROME_CAPTION_RE.search(t))


def card_richness(company: Company) -> int:
    return (
        len(company.about or "")
        + len(company.industry or "")
        + len(company.headquarters or "")
        + (0 if (company.name or "").replace("-", " ").casefold() == (company.company_id or "").replace("-", " ").casefold() else 24)
    )


def _text(loc: Locator) -> str:
    with suppress(Exception):
        if loc.count() == 0:
            return ""
        t = (loc.inner_text(timeout=0) or "").strip()
        if t:
            return re.sub(r"\s+", " ", t)
    return ""


def _is_chrome_el(loc: Locator) -> bool:
    with suppress(Exception):
        return bool(loc.evaluate(_CHROME_CLOSEST_JS, timeout=0))
    return False


_DT_DD_JS = """el => {
  let n = el.nextElementSibling;
  while (n && n.tagName !== 'DD') n = n.nextElementSibling;
  if (n) return n.innerText || '';
  const dd = el.parentElement && el.parentElement.querySelector('dd');
  return dd ? (dd.innerText || '') : '';
}"""


def _definition_pairs(page: Page) -> tuple[dict[str, str], str]:
    fields: dict[str, str] = {}
    dd_blob_parts: list[str] = []
    dts = page.locator("dt")
    dds = page.locator("dd")
    with suppress(Exception):
        for i in range(min(dds.count(), 24)):
            text = _text(dds.nth(i))
            if text:
                dd_blob_parts.append(text)
    with suppress(Exception):
        for i in range(min(dts.count(), 24)):
            dt = dts.nth(i)
            key = _text(dt).strip().lower().rstrip(":")
            val = ""
            with suppress(Exception):
                val = re.sub(r"\s+", " ", (dt.evaluate(_DT_DD_JS, timeout=0) or "").strip())
            if key and val:
                fields[key] = val
    return fields, " ".join(dd_blob_parts)


def parse_company_card(root: Locator) -> Company | None:
    href = None
    with suppress(Exception):
        own = root.get_attribute("href", timeout=0)
        if own and "/company/" in own:
            href = own
    if not href:
        with suppress(Exception):
            link = root.locator("a[href*='/company/']").first
            if link.count() > 0:
                href = link.get_attribute("href", timeout=0)
    url = normalize_company_url(href)
    company_id = extract_company_id(url)
    if not url or not company_id:
        return None

    name = ""
    name_from_slug = False
    for sel in (
        "span.entity-result__title-text a span[aria-hidden='true']",
        "a[href*='/company/'] span[aria-hidden='true']",
        ".entity-result__title-text",
    ):
        name = _text(root.locator(sel).first)
        if name:
            break
    if not name:
        name = company_id.replace("-", " ").title()
        name_from_slug = True

    industry = _text(root.locator("div.entity-result__primary-subtitle").first) or None
    secondary = _text(root.locator("div.entity-result__secondary-subtitle").first)
    headquarters = secondary or None
    company_size = None
    if secondary and re.search(r"\d", secondary) and ("employee" in secondary.lower() or "сотруд" in secondary.lower()):
        company_size = secondary
        headquarters = None

    about = _text(root.locator("p.entity-result__summary, p.entity-result__content-summary").first) or None
    blob = _text(root)
    if is_chrome_caption(blob) and not about:
        return None
    meta, about_from_blob = split_serp_blob(blob)
    if not about and about_from_blob:
        about = about_from_blob
    elif not about and len(blob) > 40:
        about = blob
    if name_from_slug:
        from_meta = name_from_serp_meta(company_id=company_id, meta=meta or blob)
        if from_meta:
            name = from_meta
            name_from_slug = False
    if not industry and meta:
        rest = meta
        if name and rest.lower().startswith(name.lower()):
            rest = rest[len(name) :].strip()
        if rest:
            if "," in rest:
                left, right = rest.rsplit(",", 1)
                hq_left = left.strip()
                hq_right = right.strip()
                loc_m = re.search(r"\s([A-ZА-Я][\w.\-]*(?:\s+[A-ZА-Я][\w.\-]*)?)$", hq_left)
                if loc_m:
                    industry = hq_left[: loc_m.start()].strip() or None
                    headquarters = headquarters or f"{loc_m.group(1).strip()}, {hq_right}"
                else:
                    industry = hq_left or None
                    headquarters = headquarters or hq_right
            else:
                industry = rest
    website = None
    m = _WEBSITE_RE.search(blob)
    if m:
        website = m.group(0).rstrip(").,")

    logo = None
    with suppress(Exception):
        img = root.locator("img").first
        if img.count() > 0:
            logo = img.get_attribute("src", timeout=0)

    verified = None
    if re.search(r"(?i)verified|подтвержден", blob):
        verified = True

    return Company(
        company_id=company_id,
        url=url,
        name=name,
        logo_url=logo,
        about=about,
        website=website,
        industry=industry,
        company_size=company_size,
        headquarters=headquarters,
        specialties=(),
        follower_count=parse_labeled_count(blob, _FOLLOWER_LABELS),
        employee_count_on_linkedin=parse_labeled_count(blob, _ASSOCIATED_LABELS),
        has_jobs=card_has_jobs(blob),
        is_verified=verified,
    )


def parse_about_page(page: Page, *, fallback_url: str | None = None) -> Company | None:
    url = normalize_company_url(getattr(page, "url", None)) or normalize_company_url(fallback_url)
    company_id = extract_company_id(url)
    if not url or not company_id:
        return None
    name = _text(page.locator("h1").first) or company_id.replace("-", " ").title()
    about = ""
    for sel in (
        "p.break-words",
        "section.org-page-details-module__card-spacing p",
        "div.org-about-module p",
        "section.org-about-company-module p",
    ):
        about = _text(page.locator(sel).first)
        if len(about) > 40:
            break
    fields, dd_blob = _definition_pairs(page)

    def _field(*names: str) -> str | None:
        for name in names:
            for key, val in fields.items():
                if name in key:
                    return val
        return None

    industry = _field("industry", "отрасль", "сфера")
    company_size = _field("company size", "размер")
    headquarters = _field("headquarters", "штаб", "headquarter")
    website = _field("website", "сайт")
    specialties_raw = _field("specialties", "специализац")
    specialties = split_specialties(specialties_raw)
    blob = _text(page.locator("main, div.org-top-card-summary-info-list").first)
    topcard = _text(page.locator("div.org-top-card-summary-info-list").first)
    followers = parse_labeled_count(topcard, _FOLLOWER_LABELS) or parse_labeled_count(blob, _FOLLOWER_LABELS)
    employees = parse_labeled_count(dd_blob, _ASSOCIATED_LABELS) or parse_labeled_count(
        " ".join(fields.values()), _ASSOCIATED_LABELS
    )
    logo = None
    with suppress(Exception):
        img = page.locator("img.org-top-card-primary-content__logo, img[alt*='logo' i]").first
        if img.count() > 0:
            logo = img.get_attribute("src", timeout=0)
    return Company(
        company_id=company_id,
        url=url,
        name=name,
        logo_url=logo,
        about=about or None,
        website=website,
        industry=industry,
        company_size=company_size,
        headquarters=headquarters,
        specialties=specialties,
        follower_count=followers,
        employee_count_on_linkedin=employees,
        has_jobs=card_has_jobs(blob),
        is_verified=True if re.search(r"(?i)verified|подтвержден", blob or "") else None,
    )


def _upsert_parsed(results: list[Company], seen: set[str], company: Company) -> None:
    cid = company.company_id
    if not cid:
        return
    if cid not in seen:
        seen.add(cid)
        results.append(company)
        return
    for i, old in enumerate(results):
        if old.company_id == cid and card_richness(company) > card_richness(old):
            results[i] = company
            return


class CompanyParser:
    card_selectors: tuple[str, ...] = (
        "div.reusable-search__result-container",
        "li.reusable-search__result-container",
        "div[data-chameleon-result-urn]",
        "div[data-view-name='search-entity-result']",
        "div.entity-result",
    )

    def parse(self, page: Page, *, limit: int = 50) -> list[Company]:
        if limit <= 0:
            return []
        results: list[Company] = []
        seen: set[str] = set()
        for selector in self.card_selectors:
            cards = page.locator(selector)
            count = 0
            with suppress(Exception):
                count = cards.count()
            if count <= 0:
                continue
            for i in range(min(count, max(limit * 3, 30))):
                company = parse_company_card(cards.nth(i))
                if company is None or not company.company_id:
                    continue
                _upsert_parsed(results, seen, company)
                if len(results) >= limit:
                    return results
            if results:
                return results
        loc = page.locator("a[href*='/company/']")
        count = 0
        with suppress(Exception):
            count = loc.count()
        for i in range(min(count, max(limit * 3, 30))):
            link = loc.nth(i)
            if _is_chrome_el(link):
                continue
            company = parse_company_card(link)
            if company is None or not company.company_id:
                continue
            _upsert_parsed(results, seen, company)
            if len(results) >= limit:
                break
        return results
