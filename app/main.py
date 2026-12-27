import os
import secrets
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, HttpUrl, field_validator
from supabase import create_client, Client

from app.testimonial_agent import process_testimonial
from app.github_agent import publish_approved_testimonial

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "").strip()
admin_bearer = HTTPBearer(auto_error=False)
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "ALLOWED_ORIGINS",
        "https://shilpah123.github.io"
    ).split(",")
    if origin.strip()
]

app = FastAPI(
    title="AI Testimonial Agent",
    description="Collects, validates, categorizes and publishes testimonials after owner approval.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

def get_db() -> Client:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise HTTPException(
            status_code=503,
            detail="Submission storage is not configured yet."
        )
    return create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)

def require_admin(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(admin_bearer)
):
    if not ADMIN_TOKEN:
        raise HTTPException(status_code=503, detail="Admin access is not configured.")
    if (
        not credentials
        or credentials.scheme.lower() != "bearer"
        or not secrets.compare_digest(credentials.credentials, ADMIN_TOKEN)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )

class TestimonialSubmission(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    role: str = Field(min_length=2, max_length=120)
    company: str = Field(default="", max_length=120)
    linkedin: str = Field(default="", max_length=300)
    testimonial: str = Field(min_length=30, max_length=2000)
    website: str = Field(default="", max_length=200)  # Honeypot: must remain empty.

    @field_validator("name", "role", "company", "testimonial")
    @classmethod
    def trim_text(cls, value):
        return value.strip()

    @field_validator("linkedin")
    @classmethod
    def validate_linkedin(cls, value):
        value = value.strip()
        if not value:
            return value
        parsed = urlparse(value)
        if parsed.scheme not in ("http", "https") or parsed.netloc.lower() not in ("linkedin.com", "www.linkedin.com"):
            raise ValueError("Please provide a valid LinkedIn profile URL.")
        return value

@app.get("/")
def health():
    return {"status": "ok", "service": "AI Testimonial Agent"}

@app.post("/submit", status_code=202)
def submit(payload: TestimonialSubmission):
    if payload.website:
        # Silently accept honeypot submissions without storing them.
        return {"message": "Thank you. Your testimonial has been submitted for review."}

    db = get_db()
    testimonial_data = payload.model_dump(exclude={"website"})
    processed = process_testimonial(testimonial_data)
    record = {
        **testimonial_data,
        "date": datetime.now(timezone.utc).date().isoformat(),
        "categories": processed["categories"],
        "validation": processed["validation"],
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    db.table("testimonials").insert(record).execute()
    return {"message": "Thank you. Your testimonial has been submitted for review."}

@app.get("/admin/submissions")
def list_submissions(status_filter: str = "pending", _=Depends(require_admin)):
    if status_filter not in ("pending", "approved", "rejected", "all"):
        raise HTTPException(status_code=400, detail="Invalid status filter.")
    query = get_db().table("testimonials").select("*").order("created_at", desc=True)
    if status_filter != "all":
        query = query.eq("status", status_filter)
    return query.execute().data

@app.post("/admin/submissions/{submission_id}/approve")
def approve_submission(submission_id: str, _=Depends(require_admin)):
    db = get_db()
    result = db.table("testimonials").select("*").eq("id", submission_id).limit(1).execute().data
    if not result:
        raise HTTPException(status_code=404, detail="Submission not found.")
    item = result[0]
    if item["status"] != "pending":
        raise HTTPException(status_code=409, detail="Only pending submissions can be approved.")
    public_entry = {
        "name": item["name"],
        "role": item["role"],
        "company": item.get("company", ""),
        "linkedin": item.get("linkedin", ""),
        "testimonial": item["testimonial"],
        "date": item["date"],
        "categories": item.get("categories", []),
        "approved": True,
    }
    try:
        publish_approved_testimonial(public_entry)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"GitHub publishing failed: {str(exc)}")
    db.table("testimonials").update({
        "status": "approved",
        "approved_at": datetime.now(timezone.utc).isoformat()
    }).eq("id", submission_id).execute()
    return {"message": "Testimonial approved and published."}

@app.post("/admin/submissions/{submission_id}/reject")
def reject_submission(submission_id: str, _=Depends(require_admin)):
    db = get_db()
    result = db.table("testimonials").select("id,status").eq("id", submission_id).limit(1).execute().data
    if not result:
        raise HTTPException(status_code=404, detail="Submission not found.")
    if result[0]["status"] != "pending":
        raise HTTPException(status_code=409, detail="Only pending submissions can be rejected.")
    db.table("testimonials").update({
        "status": "rejected",
        "rejected_at": datetime.now(timezone.utc).isoformat()
    }).eq("id", submission_id).execute()
    return {"message": "Submission rejected."}

@app.delete("/admin/submissions/{submission_id}")
def delete_submission(submission_id: str, _=Depends(require_admin)):
    result = get_db().table("testimonials").delete().eq("id", submission_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Submission not found.")
    return {"message": "Submission deleted."}
