from __future__ import annotations

from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_default_workspace, get_user_workspace_ids
from app.core.database import get_db
from app.models.models import ScanJob, User, Website
from app.security.ssrf import SSRFError, validate_public_url

router = APIRouter(prefix="/websites", tags=["Websites"])


class WebsiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    url: str = Field(min_length=4, max_length=2048)
    business_model: str = Field(default="saas", max_length=48)
    workspace_id: Optional[str] = None


class WebsiteUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    business_model: Optional[str] = Field(default=None, max_length=48)


def _serialize_website(site: Website, latest_scan: ScanJob | None = None) -> dict:
    return {
        "id": site.id,
        "workspace_id": site.workspace_id,
        "name": site.name,
        "url": site.url,
        "domain": site.domain,
        "business_model": site.business_model,
        "is_demo": site.is_demo,
        "latest_score": latest_scan.overall_score if latest_scan else None,
        "latest_scan_status": latest_scan.status if latest_scan else None,
        "latest_scan_id": latest_scan.id if latest_scan else None,
        "created_at": site.created_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_website(
    payload: WebsiteCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_url = payload.url.strip()
    if not raw_url.startswith(("http://", "https://")):
        raw_url = f"https://{raw_url}"

    try:
        validated = validate_public_url(raw_url, resolve_dns=True)
    except SSRFError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    ws_ids = get_user_workspace_ids(db, user.id)
    if payload.workspace_id:
        if payload.workspace_id not in ws_ids:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Workspace access denied.")
        workspace_id = payload.workspace_id
    else:
        workspace_id = get_default_workspace(db, user).id

    domain = (urlparse(validated).hostname or "").lower()
    site = Website(
        workspace_id=workspace_id,
        owner_id=user.id,
        name=payload.name.strip(),
        url=validated,
        domain=domain,
        business_model=payload.business_model,
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return _serialize_website(site)


@router.get("")
def list_websites(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    sites = db.query(Website).filter(Website.workspace_id.in_(ws_ids)).order_by(Website.created_at.desc()).all()
    results = []
    for s in sites:
        latest = (
            db.query(ScanJob)
            .filter(ScanJob.website_id == s.id)
            .order_by(ScanJob.created_at.desc())
            .first()
        )
        results.append(_serialize_website(s, latest))
    return {"items": results, "total": len(results)}


@router.get("/{website_id}")
def get_website(website_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    site = db.query(Website).filter(Website.id == website_id, Website.workspace_id.in_(ws_ids)).first()
    if not site:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")
    latest = db.query(ScanJob).filter(ScanJob.website_id == site.id).order_by(ScanJob.created_at.desc()).first()
    return _serialize_website(site, latest)


@router.put("/{website_id}")
def update_website(
    website_id: str,
    payload: WebsiteUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ws_ids = get_user_workspace_ids(db, user.id)
    site = db.query(Website).filter(Website.id == website_id, Website.workspace_id.in_(ws_ids)).first()
    if not site:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")
    if payload.name is not None:
        site.name = payload.name.strip()
    if payload.business_model is not None:
        site.business_model = payload.business_model
    db.commit()
    db.refresh(site)
    return _serialize_website(site)


@router.delete("/{website_id}")
def delete_website(website_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ws_ids = get_user_workspace_ids(db, user.id)
    site = db.query(Website).filter(Website.id == website_id, Website.workspace_id.in_(ws_ids)).first()
    if not site:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")
    db.delete(site)
    db.commit()
    return {"message": "Website deleted."}
