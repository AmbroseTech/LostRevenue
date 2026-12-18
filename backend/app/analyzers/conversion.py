from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.scanners.engine import ScannedPage

GENERIC_HEADLINE_WORDS = {
    "welcome",
    "next-gen",
    "next generation",
    "solutions",
    "digital transformation",
    "innovate",
    "synergistic",
    "home",
}

VAGUE_CTA_LABELS = {"learn more", "click here", "submit", "get started", "read more", "go"}


@dataclass
class RawFinding:
    affected_page: str
    location: str
    category: str
    finding_type: str  # observed_technical | heuristic_ux | accessibility
    title: str
    description: str
    evidence: str
    why_it_matters: str
    affected_visitors: str
    disrupted_action: str
    recommended_fix: str
    how_to_verify: str
    severity: str       # critical | high | medium | low | informational
    confidence: str     # high | medium | low
    implementation_difficulty: str  # easy | medium | hard


def analyze_pages(pages: list[ScannedPage], business_model: str = "saas") -> list[RawFinding]:
    """Run evidence-based conversion, UX, accessibility, and technical analyzers across scanned pages."""
    findings: list[RawFinding] = []

    for page in pages:
        ext: dict[str, Any] = page.extracted or {}
        url = page.url

        # 1. Technical Health: HTTPS
        if not ext.get("is_https", True):
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Transport / URL Scheme",
                    category="technical",
                    finding_type="observed_technical",
                    title="Page served over insecure HTTP instead of HTTPS",
                    description="The scanned URL uses HTTP rather than HTTPS.",
                    evidence=f"Observed URL scheme is http:// for {url}.",
                    why_it_matters="Browsers display 'Not Secure' warnings on HTTP pages, which sharply reduces visitor trust on signup and checkout flows.",
                    affected_visitors="All visitors",
                    disrupted_action="Form submissions and checkout",
                    recommended_fix="Provision a TLS certificate and enforce permanent 301 redirects from HTTP to HTTPS with HSTS.",
                    how_to_verify="Request http:// and confirm a 301 redirect to https:// with a valid certificate.",
                    severity="critical",
                    confidence="high",
                    implementation_difficulty="easy",
                )
            )

        # 2. Value Proposition Clarity (H1 analysis)
        h1s = (ext.get("headings") or {}).get("h1") or []
        if not h1s:
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Hero / Main Heading",
                    category="messaging",
                    finding_type="observed_technical",
                    title="Missing primary H1 headline",
                    description="No H1 heading element was detected on the page.",
                    evidence=f"Parsed DOM for {url} returned 0 <h1> elements.",
                    why_it_matters="Visitors scanning the page have no immediate visual anchor explaining what you offer, and search engines lose primary topic structure.",
                    affected_visitors="First-time visitors and search traffic",
                    disrupted_action="Understanding the value proposition",
                    recommended_fix="Add a single, clear <h1> headline above the fold stating who the product is for and the concrete outcome it delivers.",
                    how_to_verify="Inspect the rendered DOM and confirm exactly one descriptive <h1> exists above the fold.",
                    severity="high",
                    confidence="high",
                    implementation_difficulty="easy",
                )
            )
        else:
            primary_h1 = h1s[0]
            h1_lower = primary_h1.lower()
            matched_generic = [w for w in GENERIC_HEADLINE_WORDS if w in h1_lower]
            if matched_generic or len(primary_h1.split()) < 3:
                findings.append(
                    RawFinding(
                        affected_page=url,
                        location="Homepage Hero Section",
                        category="messaging",
                        finding_type="heuristic_ux",
                        title="Homepage headline is vague and does not communicate a specific outcome",
                        description="The primary headline uses generic language rather than stating the target customer, problem solved, and tangible result.",
                        evidence=f'Observed H1: "{primary_h1}"' + (f" (contains generic phrasing: {', '.join(matched_generic)})" if matched_generic else ""),
                        why_it_matters="Visitors decide within seconds whether a product is relevant to them; generic buzzwords increase bounce rates.",
                        affected_visitors="Cold paid, social, and organic visitors",
                        disrupted_action="Hero engagement and scroll depth",
                        recommended_fix="Rewrite the H1 to name the target customer, the specific problem eliminated, and the primary outcome (e.g., 'Find why visitors leave your site and fix the leaks').",
                        how_to_verify="Run a 5-second comprehension test with target customers and monitor hero CTA click-through rate.",
                        severity="high",
                        confidence="medium",
                        implementation_difficulty="easy",
                    )
                )

        # 3. Call-to-Action (CTA) Analysis
        ctas = ext.get("ctas") or []
        if not ctas:
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Above the fold / Primary Action",
                    category="conversion_friction",
                    finding_type="observed_technical",
                    title="No clear Call-to-Action button detected",
                    description="No button or styled CTA link was found on the page.",
                    evidence=f"Detected 0 button/CTA elements on {url}.",
                    why_it_matters="Without an obvious next step, interested visitors stall and leave without converting.",
                    affected_visitors="High-intent visitors",
                    disrupted_action="Primary conversion action",
                    recommended_fix="Add one high-contrast primary CTA above the fold with action-oriented copy describing what happens next.",
                    how_to_verify="Verify a visible, high-contrast primary CTA appears above the fold on both desktop and mobile.",
                    severity="critical",
                    confidence="medium",
                    implementation_difficulty="easy",
                )
            )
        else:
            vague = [c["text"] for c in ctas if c["text"].strip().lower() in VAGUE_CTA_LABELS]
            if len(ctas) >= 3 and len(vague) >= 2:
                findings.append(
                    RawFinding(
                        affected_page=url,
                        location="Hero & Primary Sections",
                        category="conversion_friction",
                        finding_type="heuristic_ux",
                        title="Competing and vague Call-to-Action labels create decision friction",
                        description="Multiple CTAs use non-specific labels that do not clarify what happens after clicking.",
                        evidence=f"Detected {len(ctas)} CTA elements including vague labels: {', '.join(repr(v) for v in vague[:5])}.",
                        why_it_matters="Competing buttons split visitor attention and vague labels like 'Click here' or 'Submit' create hesitation about commitment.",
                        affected_visitors="Visitors ready to take the next step",
                        disrupted_action="Primary CTA click-through",
                        recommended_fix="Establish one visually dominant primary CTA with outcome-focused text (e.g., 'Start Free Audit') and demote secondary links visually.",
                        how_to_verify="Track primary CTA click rate before and after consolidating competing hero buttons.",
                        severity="high",
                        confidence="medium",
                        implementation_difficulty="easy",
                    )
                )

        # 4. Form Analysis (passive inspection)
        for idx, form in enumerate(ext.get("forms") or [], start=1):
            field_count = form.get("field_count", 0)
            unlabeled = form.get("unlabeled_count", 0)
            if field_count >= 6:
                findings.append(
                    RawFinding(
                        affected_page=url,
                        location=f"Form #{idx}",
                        category="forms",
                        finding_type="heuristic_ux",
                        title=f"High-friction form requests {field_count} input fields",
                        description="Long forms asking for many details upfront discourage completion, especially on mobile.",
                        evidence=f"Form #{idx} contains {field_count} visible fields ({form.get('required_count', 0)} marked required).",
                        why_it_matters="Each additional required field increases perceived effort and form abandonment.",
                        affected_visitors="Leads and prospective customers",
                        disrupted_action="Form completion",
                        recommended_fix="Reduce the initial form to essential fields (e.g., work email and name) and collect qualification details progressively after signup.",
                        how_to_verify="Measure form start-to-submit completion rate before and after trimming non-essential fields.",
                        severity="high" if field_count >= 8 else "medium",
                        confidence="high",
                        implementation_difficulty="medium",
                    )
                )
            if unlabeled > 0:
                findings.append(
                    RawFinding(
                        affected_page=url,
                        location=f"Form #{idx}",
                        category="accessibility",
                        finding_type="accessibility",
                        title=f"Form #{idx} has {unlabeled} input(s) missing programmatic labels",
                        description="Inputs rely only on placeholders or lack associated <label> / aria-label attributes.",
                        evidence=f"{unlabeled} of {field_count} inputs in Form #{idx} lack a <label for>, wrapping <label>, or aria-label.",
                        why_it_matters="Placeholders disappear while typing, confusing mobile users, and screen readers cannot announce what information is required.",
                        affected_visitors="Keyboard, screen-reader, and mobile users",
                        disrupted_action="Form completion",
                        recommended_fix="Attach an explicit <label for='...'> element to every visible form input.",
                        how_to_verify="Run axe-core form-field accessibility checks and verify zero missing-label violations.",
                        severity="medium",
                        confidence="high",
                        implementation_difficulty="easy",
                    )
                )

        # 5. Trust & Credibility Analysis
        trust = ext.get("trust_signals") or {}
        missing_trust = [k.replace("_", " ") for k, present in trust.items() if not present]
        if len(missing_trust) >= 4:
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Page Content & Footer",
                    category="trust",
                    finding_type="heuristic_ux",
                    title="Key trust and credibility signals are missing",
                    description="The page lacks verifiable proof points and risk-reversal information visitors look for before converting.",
                    evidence=f"No detectable signals for: {', '.join(missing_trust)}.",
                    why_it_matters="Visitors unfamiliar with your brand hesitate to share contact details or payment information without credible proof and clear policies.",
                    affected_visitors="New prospects evaluating credibility",
                    disrupted_action="Signup, demo request, or purchase",
                    recommended_fix="Add real customer quotes or case studies, link a clear privacy policy, and state cancellation/refund terms near primary CTAs.",
                    how_to_verify="Confirm authentic social proof and policy links are visible near conversion points.",
                    severity="high",
                    confidence="medium",
                    implementation_difficulty="medium",
                )
            )

        # 6. Pricing Clarity
        pricing = ext.get("pricing_signals") or {}
        if pricing.get("mentions_pricing") and (not pricing.get("has_billing_frequency") or pricing.get("mentions_contact_sales_only")):
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Pricing Section",
                    category="pricing",
                    finding_type="heuristic_ux",
                    title="Pricing presentation lacks billing cadence or transparent plan comparison",
                    description="Pricing is mentioned without clear monthly/annual billing cadence or self-serve plan expectations.",
                    evidence=f"Pricing signals on {url}: billing_frequency={pricing.get('has_billing_frequency')}, contact_sales_only={pricing.get('mentions_contact_sales_only')}.",
                    why_it_matters="Hidden billing terms or 'Contact sales' barriers cause self-serve buyers to exit to more transparent competitors.",
                    affected_visitors="Evaluation-stage buyers",
                    disrupted_action="Plan selection and checkout initiation",
                    recommended_fix="Display explicit billing intervals (monthly/annual), clear tier differences, and what is included at each price point.",
                    how_to_verify="Review pricing page exit rate and click-through to checkout after clarifying plan cards.",
                    severity="medium",
                    confidence="medium",
                    implementation_difficulty="medium",
                )
            )

        # 7. Navigation Friction
        nav_links = ext.get("nav_links") or []
        if len(nav_links) > 7:
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Top Navigation Bar",
                    category="navigation",
                    finding_type="heuristic_ux",
                    title=f"Navigation bar contains {len(nav_links)} links, creating choice overload",
                    description="Too many top-level navigation items dilute attention away from core conversion paths.",
                    evidence=f"Detected {len(nav_links)} links inside <nav> elements (recommended maximum: 5–7 top-level items).",
                    why_it_matters="Excessive top-level choices slow down visitor orientation and cause mobile menus to wrap or overflow.",
                    affected_visitors="All visitors",
                    disrupted_action="Finding product, pricing, and signup pages",
                    recommended_fix="Consolidate secondary links (Careers, Blog, Company) into the footer or a single grouped menu, keeping 4–6 core items in the header.",
                    how_to_verify="Confirm header contains <= 6 top-level links plus one distinct primary CTA.",
                    severity="medium",
                    confidence="high",
                    implementation_difficulty="easy",
                )
            )

        # 8. Mobile Experience
        if not ext.get("has_viewport_meta", False):
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Document <head>",
                    category="mobile",
                    finding_type="observed_technical",
                    title="Missing responsive mobile viewport meta tag",
                    description="The document does not declare <meta name='viewport' content='width=device-width, initial-scale=1'>.",
                    evidence=f"No <meta name='viewport'> tag found in HTML head of {url}.",
                    why_it_matters="Mobile browsers render the desktop layout zoomed out, making text unreadable and buttons difficult to tap.",
                    affected_visitors="Mobile visitors",
                    disrupted_action="Mobile browsing and conversion",
                    recommended_fix="Add <meta name='viewport' content='width=device-width, initial-scale=1' /> inside <head>.",
                    how_to_verify="Re-scan on a 390px mobile viewport and confirm readable typography without pinch-zooming.",
                    severity="critical",
                    confidence="high",
                    implementation_difficulty="easy",
                )
            )

        if page.mobile_overflow:
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Mobile Viewport (390px)",
                    category="mobile",
                    finding_type="observed_technical",
                    title="Horizontal layout overflow detected on mobile viewport",
                    description="Rendered content extends wider than the mobile viewport, forcing horizontal scrolling.",
                    evidence="Observed document scrollWidth > clientWidth during mobile inspection.",
                    why_it_matters="Horizontal overflow breaks mobile ergonomics and frequently clips primary CTA buttons or pricing tables.",
                    affected_visitors="Mobile visitors",
                    disrupted_action="Reading content and tapping CTAs",
                    recommended_fix="Inspect wide containers, fixed-width tables, or unwrapped navigation items and apply responsive max-w-full / flex-wrap rules.",
                    how_to_verify="Verify scrollWidth <= innerWidth at 375px and 390px viewport widths.",
                    severity="high",
                    confidence="high",
                    implementation_difficulty="medium",
                )
            )

        # 9. Accessibility (Images & Lang)
        missing_alt = ext.get("images_missing_alt", 0)
        if missing_alt > 0:
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Page Images",
                    category="accessibility",
                    finding_type="accessibility",
                    title=f"{missing_alt} image(s) missing alt text",
                    description="One or more <img> elements lack descriptive alt attributes.",
                    evidence=f"Detected {missing_alt} of {ext.get('image_count', 0)} <img> tags with empty or missing alt text.",
                    why_it_matters="Screen-reader users miss visual context, and broken images display without fallback meaning.",
                    affected_visitors="Assistive technology users and slow-connection visitors",
                    disrupted_action="Product comprehension",
                    recommended_fix="Add concise descriptive alt text for informative images and alt='' for purely decorative images.",
                    how_to_verify="Run automated accessibility audit and confirm 0 missing-alt violations.",
                    severity="medium",
                    confidence="high",
                    implementation_difficulty="easy",
                )
            )

        if not ext.get("has_lang", False):
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Document Root <html>",
                    category="accessibility",
                    finding_type="accessibility",
                    title="Document missing HTML lang attribute",
                    description="The <html> tag does not specify a language attribute.",
                    evidence="No lang attribute observed on <html> element.",
                    why_it_matters="Screen readers need the page language to select the correct pronunciation profile.",
                    affected_visitors="Screen-reader users",
                    disrupted_action="Content comprehension",
                    recommended_fix="Set <html lang='en'> (or the appropriate ISO language code).",
                    how_to_verify="Inspect the root HTML element for a valid lang attribute.",
                    severity="low",
                    confidence="high",
                    implementation_difficulty="easy",
                )
            )

        # 10. Technical / SEO & Performance
        if not ext.get("meta_description"):
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Document <head>",
                    category="technical",
                    finding_type="observed_technical",
                    title="Missing meta description",
                    description="No <meta name='description'> tag was detected.",
                    evidence=f"Empty or absent meta description on {url}.",
                    why_it_matters="Search engines generate arbitrary snippets when no description is provided, reducing organic click-through rate.",
                    affected_visitors="Organic search visitors",
                    disrupted_action="Search click-through to landing page",
                    recommended_fix="Add a 140–160 character meta description summarizing the offer and primary benefit.",
                    how_to_verify="Confirm <meta name='description'> is present in page source.",
                    severity="low",
                    confidence="high",
                    implementation_difficulty="easy",
                )
            )

        load_ms = ext.get("load_time_ms", 0)
        if load_ms > 2000:
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="Network / Page Load",
                    category="performance",
                    finding_type="observed_technical",
                    title=f"Slow server/page response time ({load_ms} ms)",
                    description="Initial page load exceeded the 2000 ms responsiveness threshold.",
                    evidence=f"Observed response time: {load_ms} ms for {url}.",
                    why_it_matters="Slow pages increase abandonment before visitors ever see your value proposition, especially on mobile networks.",
                    affected_visitors="All visitors, particularly mobile users",
                    disrupted_action="Initial page engagement",
                    recommended_fix="Enable HTTP compression (Brotli/gzip), configure CDN caching headers, and optimize render-blocking assets.",
                    how_to_verify="Re-measure TTFB and load time across repeated requests and verify < 1000 ms.",
                    severity="high" if load_ms > 3500 else "medium",
                    confidence="high",
                    implementation_difficulty="medium",
                )
            )

        if not ext.get("has_compression", False) and ext.get("content_bytes", 0) > 1024:
            findings.append(
                RawFinding(
                    affected_page=url,
                    location="HTTP Response Headers",
                    category="performance",
                    finding_type="observed_technical",
                    title="Response compression (gzip/Brotli) not detected",
                    description="The HTML response did not include a gzip or br Content-Encoding header.",
                    evidence=f"Content-Encoding header absent for {ext.get('content_bytes', 0)}-byte HTML payload.",
                    why_it_matters="Uncompressed assets transfer more bytes over mobile networks and delay First Contentful Paint.",
                    affected_visitors="All visitors",
                    disrupted_action="Page load speed",
                    recommended_fix="Enable Brotli and gzip compression in Nginx or your CDN.",
                    how_to_verify="Inspect response headers and confirm Content-Encoding: br or gzip.",
                    severity="low",
                    confidence="high",
                    implementation_difficulty="easy",
                )
            )

    return findings
