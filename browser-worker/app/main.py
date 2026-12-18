from __future__ import annotations

import base64
import ipaddress
import os
import socket
import time
from urllib.parse import urlparse

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="LostRevenue Isolated Browser Worker", version="1.0.0")
WORKER_TOKEN = os.getenv("BROWSER_WORKER_TOKEN", "dev-browser-worker-token")

BLOCKED_HOSTS = {
    "localhost",
    "postgres",
    "redis",
    "backend",
    "frontend",
    "ollama",
    "nginx",
    "metadata.google.internal",
    "host.docker.internal",
}


class RenderRequest(BaseModel):
    url: str
    timeout_ms: int = 20000


def _assert_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=400, detail="Only public http/https URLs are permitted.")
    host = parsed.hostname.lower().rstrip(".")
    if host in BLOCKED_HOSTS or host.endswith(".internal") or host.endswith(".local"):
        raise HTTPException(status_code=400, detail="Blocked internal destination.")
    infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise HTTPException(status_code=400, detail="Destination resolves to restricted network.")


@app.get("/health")
def health():
    return {"status": "ok", "service": "browser-worker"}


@app.post("/render")
async def render_page(payload: RenderRequest, x_worker_token: str = Header(default="")):
    if x_worker_token != WORKER_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid worker token.")
    _assert_public_url(payload.url)

    from playwright.async_api import async_playwright

    start = time.monotonic()
    console_errors: list[str] = []
    failed_requests: list[str] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        try:
            context = await browser.new_context(viewport={"width": 1440, "height": 900}, ignore_https_errors=False)
            page = await context.new_page()
            page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
            page.on("requestfailed", lambda req: failed_requests.append(req.url))

            resp = await page.goto(payload.url, wait_until="domcontentloaded", timeout=payload.timeout_ms)
            final_url = page.url
            _assert_public_url(final_url)

            html = await page.content()
            desktop_png = await page.screenshot(full_page=False, type="png")

            await page.set_viewport_size({"width": 390, "height": 844})
            mobile_overflow = await page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
            mobile_png = await page.screenshot(full_page=False, type="png")

            return {
                "final_url": final_url,
                "http_status": resp.status if resp else 200,
                "headers": dict(resp.headers) if resp else {},
                "load_time_ms": int((time.monotonic() - start) * 1000),
                "html": html,
                "desktop_screenshot_b64": base64.b64encode(desktop_png).decode("ascii"),
                "mobile_screenshot_b64": base64.b64encode(mobile_png).decode("ascii"),
                "console_errors": console_errors[:25],
                "failed_requests": failed_requests[:25],
                "mobile_overflow": bool(mobile_overflow),
            }
        finally:
            await browser.close()
