from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Optional
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.config import get_settings
from app.security.ssrf import SSRFError, validate_public_url

DEMO_WEBSITE_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Acme Cloud — Next-Gen Solutions</title>
</head>
<body>
  <header>
    <nav>
      <a href="/">Home</a>
      <a href="/features">Features</a>
      <a href="/solutions">Solutions</a>
      <a href="/platform">Platform</a>
      <a href="/industries">Industries</a>
      <a href="/resources">Resources</a>
      <a href="/blog">Blog</a>
      <a href="/company">Company</a>
      <a href="/careers">Careers</a>
      <a href="/contact">Contact</a>
    </nav>
  </header>
  <main>
    <section class="hero">
      <h1>Next-Gen Digital Transformation Solutions</h1>
      <p>We empower modern teams to innovate faster with synergistic workflows.</p>
      <a href="/start" class="btn">Learn more</a>
      <a href="/demo" class="btn">Get started</a>
      <a href="/contact" class="btn">Click here</a>
      <img src="/hero-banner.png" />
    </section>
    <section class="pricing">
      <h2>Plans</h2>
      <p>Contact sales for custom enterprise pricing. Starter starts at $49.</p>
    </section>
    <section class="signup">
      <h2>Request a Demo</h2>
      <form action="/submit" method="post">
        <input type="text" name="first_name" placeholder="First Name" required />
        <input type="text" name="last_name" placeholder="Last Name" required />
        <input type="email" name="email" placeholder="Work Email" required />
        <input type="text" name="phone" placeholder="Phone Number" required />
        <input type="text" name="company" placeholder="Company Name" required />
        <input type="text" name="job_title" placeholder="Job Title" required />
        <input type="text" name="company_size" placeholder="Company Size" required />
        <input type="text" name="budget" placeholder="Annual Budget" required />
        <input type="text" name="country" placeholder="Country" required />
        <button type="submit">Submit</button>
      </form>
    </section>
  </main>
</body>
</html>
"""


@dataclass
class ScannedPage:
    url: str
    canonical_url: Optional[str] = None
    page_type: str = "homepage"
    http_status: Optional[int] = None
    load_time_ms: int = 0
    html: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    extracted: dict[str, Any] = field(default_factory=dict)
    desktop_screenshot_b64: Optional[str] = None
    mobile_screenshot_b64: Optional[str] = None
    console_errors: list[str] = field(default_factory=list)
    failed_requests: list[str] = field(default_factory=list)
    mobile_overflow: bool = False
    error: Optional[str] = None


def extract_page_signals(url: str, html: str, headers: dict[str, str], http_status: int, load_time_ms: int) -> dict[str, Any]:
    soup = BeautifulSoup(html or "", "lxml")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    meta_desc_tag = soup.find("meta", attrs={"name": lambda v: v and v.lower() == "description"})
    meta_description = (meta_desc_tag.get("content") or "").strip() if meta_desc_tag else ""
    viewport_tag = soup.find("meta", attrs={"name": lambda v: v and v.lower() == "viewport"})
    has_viewport_meta = viewport_tag is not None
    canonical_tag = soup.find("link", attrs={"rel": lambda v: v and "canonical" in (v if isinstance(v, list) else [v])})
    canonical_url = canonical_tag.get("href") if canonical_tag else None
    html_tag = soup.find("html")
    has_lang = bool(html_tag and html_tag.get("lang"))

    headings = {
        f"h{i}": [h.get_text(" ", strip=True) for h in soup.find_all(f"h{i}") if h.get_text(strip=True)]
        for i in range(1, 5)
    }

    nav_links = []
    for nav in soup.find_all("nav"):
        for a in nav.find_all("a", href=True):
            nav_links.append({"text": a.get_text(" ", strip=True), "href": a["href"]})

    ctas = []
    for el in soup.find_all(["button", "a"]):
        text = el.get_text(" ", strip=True)
        classes = " ".join(el.get("class") or []).lower()
        is_btn = el.name == "button" or "btn" in classes or "button" in classes or "cta" in classes
        if is_btn and text:
            ctas.append({"tag": el.name, "text": text[:100], "href": el.get("href", "")})

    forms = []
    for form in soup.find_all("form"):
        inputs = form.find_all(["input", "select", "textarea"])
        visible_inputs = [i for i in inputs if (i.get("type") or "text").lower() not in ("hidden", "submit", "button")]
        unlabeled = 0
        for inp in visible_inputs:
            inp_id = inp.get("id")
            has_label = bool(inp.get("aria-label") or inp.get("aria-labelledby"))
            if not has_label and inp_id and form.find("label", attrs={"for": inp_id}):
                has_label = True
            if not has_label and inp.find_parent("label"):
                has_label = True
            if not has_label:
                unlabeled += 1
        forms.append(
            {
                "field_count": len(visible_inputs),
                "required_count": sum(1 for i in visible_inputs if i.has_attr("required")),
                "unlabeled_count": unlabeled,
                "has_action": bool(form.get("action")),
            }
        )

    images = soup.find_all("img")
    images_missing_alt = sum(1 for img in images if not (img.get("alt") or "").strip())
    images_missing_dims = sum(1 for img in images if not (img.get("width") and img.get("height")))

    body_text = soup.body.get_text(" ", strip=True) if soup.body else soup.get_text(" ", strip=True)
    body_lower = body_text.lower()
    words = body_text.split()

    trust_keywords = {
        "testimonials": any(k in body_lower for k in ("testimonial", "what our customers say", "customer stories", "reviews")),
        "case_studies": "case stud" in body_lower,
        "privacy_policy": "privacy" in body_lower,
        "refund_or_guarantee": any(k in body_lower for k in ("refund", "money-back", "guarantee", "cancel anytime")),
        "security_info": any(k in body_lower for k in ("soc 2", "gdpr", "encrypted", "ssl", "security")),
        "contact_info": any(k in body_lower for k in ("contact", "support@", "hello@", "address", "phone")),
    }

    pricing_signals = {
        "mentions_pricing": any(k in body_lower for k in ("pricing", "plans", "/month", "/mo", "$", "€", "£")),
        "has_billing_frequency": any(k in body_lower for k in ("per month", "/month", "/mo", "annually", "yearly", "billed")),
        "has_free_or_trial": any(k in body_lower for k in ("free trial", "start free", "free plan", "no credit card")),
        "mentions_contact_sales_only": "contact sales" in body_lower and "/month" not in body_lower and "/mo" not in body_lower,
    }

    parsed = urlparse(url)
    internal_links: list[str] = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:") or href.startswith("javascript:"):
            continue
        full = urljoin(url, href)
        p = urlparse(full)
        if p.scheme in ("http", "https") and p.netloc == parsed.netloc:
            clean = f"{p.scheme}://{p.netloc}{p.path or '/'}"
            if clean not in internal_links and clean != url:
                internal_links.append(clean)

    lower_headers = {k.lower(): v for k, v in headers.items()}

    return {
        "title": title,
        "meta_description": meta_description,
        "canonical_url": canonical_url,
        "has_viewport_meta": has_viewport_meta,
        "has_lang": has_lang,
        "is_https": parsed.scheme == "https",
        "http_status": http_status,
        "load_time_ms": load_time_ms,
        "word_count": len(words),
        "headings": headings,
        "nav_links": nav_links,
        "ctas": ctas,
        "forms": forms,
        "image_count": len(images),
        "images_missing_alt": images_missing_alt,
        "images_missing_dims": images_missing_dims,
        "trust_signals": trust_keywords,
        "pricing_signals": pricing_signals,
        "internal_links": internal_links[:30],
        "has_compression": "gzip" in lower_headers.get("content-encoding", "") or "br" in lower_headers.get("content-encoding", ""),
        "has_cache_control": bool(lower_headers.get("cache-control")),
        "content_bytes": len((html or "").encode("utf-8")),
    }


def _fetch_with_ssrf_redirects(url: str, timeout: int, max_bytes: int) -> tuple[str, int, dict[str, str], str, int]:
    """Fetch URL with manual redirect handling, revalidating SSRF on every hop."""
    current = validate_public_url(url, resolve_dns=True)
    start = time.monotonic()

    with httpx.Client(
        follow_redirects=False,
        timeout=httpx.Timeout(timeout),
        headers={"User-Agent": "LostRevenueBot/1.0 (+https://lostrevenue.app/scanner)"},
    ) as client:
        for _ in range(5):
            resp = client.get(current)
            if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                next_url = urljoin(current, resp.headers["location"])
                current = validate_public_url(next_url, resolve_dns=True)
                continue

            ctype = resp.headers.get("content-type", "").lower()
            if ctype and "text/html" not in ctype and "application/xhtml" not in ctype:
                raise ValueError(f"Unsupported content-type '{ctype}'. Only HTML pages can be audited.")

            raw = resp.content
            if len(raw) > max_bytes:
                raise ValueError(f"Response size ({len(raw)} bytes) exceeds limit ({max_bytes} bytes).")

            elapsed_ms = int((time.monotonic() - start) * 1000)
            return current, resp.status_code, dict(resp.headers), resp.text, elapsed_ms

    raise ValueError("Too many redirects (possible redirect loop).")


def _try_browser_worker(url: str) -> Optional[dict[str, Any]]:
    settings = get_settings()
    if not settings.BROWSER_WORKER_URL:
        return None
    try:
        with httpx.Client(timeout=httpx.Timeout(settings.SCAN_TIMEOUT_SECONDS + 5)) as client:
            resp = client.post(
                f"{settings.BROWSER_WORKER_URL.rstrip('/')}/render",
                json={"url": url, "timeout_ms": settings.SCAN_TIMEOUT_SECONDS * 1000},
                headers={"X-Worker-Token": settings.BROWSER_WORKER_TOKEN},
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        return None
    return None


def scan_demo_website(url: str = "https://demo.lostrevenue.local") -> list[ScannedPage]:
    """Deterministic scan of the built-in demonstration website (clearly labelled as demo)."""
    extracted = extract_page_signals(
        url=url,
        html=DEMO_WEBSITE_HTML,
        headers={"content-type": "text/html; charset=utf-8"},
        http_status=200,
        load_time_ms=1420,
    )
    page = ScannedPage(
        url=url,
        canonical_url=None,
        page_type="homepage",
        http_status=200,
        load_time_ms=1420,
        html=DEMO_WEBSITE_HTML,
        headers={"content-type": "text/html; charset=utf-8"},
        extracted=extracted,
        mobile_overflow=True,
    )
    return [page]


def scan_website(url: str, *, max_pages: int = 3, is_demo: bool = False) -> tuple[list[ScannedPage], dict[str, str]]:
    """Scan a public website with SSRF protection, optional browser worker, and multi-page discovery."""
    if is_demo:
        return scan_demo_website(url), {
            "reachability": "completed",
            "browser_rendering": "completed",
            "technical_inspection": "completed",
            "accessibility": "completed",
            "conversion_analysis": "completed",
        }

    settings = get_settings()
    validated = validate_public_url(url, resolve_dns=True)
    max_pages = max(1, min(max_pages, settings.SCAN_MAX_PAGES))

    component_statuses = {
        "reachability": "completed",
        "browser_rendering": "fallback_http",
        "technical_inspection": "completed",
        "accessibility": "completed",
        "conversion_analysis": "completed",
    }

    pages: list[ScannedPage] = []
    visited: set[str] = set()
    queue: list[tuple[str, str]] = [(validated, "homepage")]

    while queue and len(pages) < max_pages:
        target, page_type = queue.pop(0)
        if target in visited:
            continue
        visited.add(target)

        worker_result = _try_browser_worker(target) if page_type == "homepage" else None
        if worker_result and worker_result.get("html"):
            component_statuses["browser_rendering"] = "completed"
            extracted = extract_page_signals(
                url=worker_result.get("final_url", target),
                html=worker_result["html"],
                headers=worker_result.get("headers", {}),
                http_status=worker_result.get("http_status", 200),
                load_time_ms=worker_result.get("load_time_ms", 0),
            )
            page = ScannedPage(
                url=worker_result.get("final_url", target),
                canonical_url=extracted.get("canonical_url"),
                page_type=page_type,
                http_status=worker_result.get("http_status", 200),
                load_time_ms=worker_result.get("load_time_ms", 0),
                html=worker_result["html"],
                headers=worker_result.get("headers", {}),
                extracted=extracted,
                desktop_screenshot_b64=worker_result.get("desktop_screenshot_b64"),
                mobile_screenshot_b64=worker_result.get("mobile_screenshot_b64"),
                console_errors=worker_result.get("console_errors", []),
                failed_requests=worker_result.get("failed_requests", []),
                mobile_overflow=bool(worker_result.get("mobile_overflow", False)),
            )
            pages.append(page)
        else:
            try:
                final_url, status_code, headers, html, load_ms = _fetch_with_ssrf_redirects(
                    target,
                    timeout=settings.SCAN_TIMEOUT_SECONDS,
                    max_bytes=settings.SCAN_MAX_RESPONSE_BYTES,
                )
            except SSRFError:
                raise
            except Exception as exc:
                if page_type == "homepage":
                    raise RuntimeError(f"Unable to scan {target}: {exc}") from exc
                continue

            extracted = extract_page_signals(
                url=final_url,
                html=html,
                headers=headers,
                http_status=status_code,
                load_time_ms=load_ms,
            )
            page = ScannedPage(
                url=final_url,
                canonical_url=extracted.get("canonical_url"),
                page_type=page_type,
                http_status=status_code,
                load_time_ms=load_ms,
                html=html,
                headers=headers,
                extracted=extracted,
            )
            pages.append(page)

        if page_type == "homepage" and max_pages > 1:
            for link in page.extracted.get("internal_links", []):
                if link not in visited and len(queue) + len(pages) < max_pages:
                    lower = link.lower()
                    inferred = "pricing" if "pricing" in lower else "contact" if "contact" in lower else "inner_page"
                    queue.append((link, inferred))

    return pages, component_statuses
