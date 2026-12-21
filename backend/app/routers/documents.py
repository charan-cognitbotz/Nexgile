import hashlib
import io
import os
from pathlib import Path
from typing import List, Optional
import uuid
import zipfile
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies.auth import require_permissions
from app.models.auth import User
from app.models.collaboration import Comment, Document, DocumentVersion, KnowledgeArticle

router = APIRouter(prefix="/documents", tags=["Collaboration & Documents"])
settings = get_settings()

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".csv", ".txt", ".xlsx", ".docx", ".zip", ".json"}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


class ApprovalRequest(BaseModel):
    approval_status: str  # draft | in_review | approved | rejected


class CommentCreate(BaseModel):
    entity_type: str = "project"
    entity_id: int
    body: str
    parent_id: Optional[int] = None


class BulkPackageRequest(BaseModel):
    document_ids: List[int]


class KnowledgeCreate(BaseModel):
    title: str
    category: str
    content: str
    tags: Optional[str] = None


def _ensure_upload_dir() -> Path:
    p = Path(settings.UPLOAD_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


@router.get("")
def list_documents(
    category: Optional[str] = Query(None),
    project_id: Optional[int] = Query(None),
    current_user: User = Depends(require_permissions("documents:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Document)
    if category and category != "all":
        q = q.filter(Document.category == category)
    if project_id:
        q = q.filter(Document.project_id == project_id)
    docs = q.order_by(Document.updated_at.desc()).all()
    return [
        {
            "id": d.id,
            "doc_number": d.doc_number,
            "title": d.title,
            "category": d.category,
            "project_id": d.project_id,
            "current_version": d.current_version,
            "approval_status": d.approval_status,
            "updated_at": d.updated_at.isoformat(),
        }
        for d in docs
    ]


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    title: str = Form(...),
    doc_number: str = Form(...),
    category: str = Form("engineering"),
    project_id: Optional[int] = Form(None),
    change_notes: Optional[str] = Form("Initial upload"),
    file: UploadFile = File(...),
    current_user: User = Depends(require_permissions("documents:write")),
    db: Session = Depends(get_db),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"File type '{ext}' is not permitted.")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 15 MB size limit.")

    upload_dir = _ensure_upload_dir()
    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest = upload_dir / safe_name
    dest.write_bytes(content)
    checksum = hashlib.sha256(content).hexdigest()

    existing = db.query(Document).filter(Document.doc_number == doc_number).first()
    if existing:
        existing.current_version += 1
        existing.approval_status = "in_review"
        doc = existing
    else:
        doc = Document(
            doc_number=doc_number,
            title=title,
            category=category,
            project_id=project_id,
            current_version=1,
            approval_status="in_review",
            uploaded_by_id=current_user.id,
        )
        db.add(doc)
        db.flush()

    ver = DocumentVersion(
        document_id=doc.id,
        version_number=doc.current_version,
        file_name=file.filename or safe_name,
        file_path=str(dest),
        file_size=len(content),
        mime_type=file.content_type,
        checksum=checksum,
        change_notes=change_notes,
        uploaded_by_id=current_user.id,
    )
    db.add(ver)
    db.commit()
    db.refresh(doc)
    return {"id": doc.id, "doc_number": doc.doc_number, "version": doc.current_version}


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    current_user: User = Depends(require_permissions("documents:read")),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    ver = (
        db.query(DocumentVersion)
        .filter(DocumentVersion.document_id == doc.id)
        .order_by(DocumentVersion.version_number.desc())
        .first()
    )
    if not ver or not os.path.exists(ver.file_path):
        raise HTTPException(status_code=404, detail="No uploaded file available for this document.")
    return FileResponse(path=ver.file_path, filename=ver.file_name, media_type=ver.mime_type or "application/octet-stream")


@router.patch("/{doc_id}/approval")
def update_approval(
    doc_id: int,
    payload: ApprovalRequest,
    current_user: User = Depends(require_permissions("documents:write")),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    doc.approval_status = payload.approval_status
    db.commit()
    return {"id": doc.id, "approval_status": doc.approval_status}


@router.post("/bulk-package")
def bulk_download_package(
    payload: BulkPackageRequest,
    current_user: User = Depends(require_permissions("documents:read")),
    db: Session = Depends(get_db),
):
    buf = io.BytesIO()
    added = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for doc_id in payload.document_ids:
            doc = db.query(Document).filter(Document.id == doc_id).first()
            if not doc:
                continue
            ver = (
                db.query(DocumentVersion)
                .filter(DocumentVersion.document_id == doc.id)
                .order_by(DocumentVersion.version_number.desc())
                .first()
            )
            if ver and os.path.exists(ver.file_path):
                zf.write(ver.file_path, arcname=f"{doc.doc_number}_v{ver.version_number}_{ver.file_name}")
                added += 1
        if added == 0:
            zf.writestr("README.txt", "No downloadable files were attached to the selected documents.")
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=factoryiq_document_package.zip"},
    )


@router.get("/comments/list")
def list_comments(
    entity_type: str = Query("project"),
    entity_id: int = Query(...),
    current_user: User = Depends(require_permissions("documents:read")),
    db: Session = Depends(get_db),
):
    users = {u.id: u.full_name for u in db.query(User).all()}
    comments = (
        db.query(Comment)
        .filter(Comment.entity_type == entity_type, Comment.entity_id == entity_id)
        .order_by(Comment.created_at.desc())
        .all()
    )
    return [
        {
            "id": c.id,
            "author_name": users.get(c.author_id, "Unknown"),
            "body": c.body,
            "parent_id": c.parent_id,
            "created_at": c.created_at.isoformat(),
        }
        for c in comments
    ]


@router.post("/comments", status_code=status.HTTP_201_CREATED)
def create_comment(
    payload: CommentCreate,
    current_user: User = Depends(require_permissions("documents:read")),
    db: Session = Depends(get_db),
):
    c = Comment(**payload.model_dump(), author_id=current_user.id)
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "body": c.body}


@router.get("/knowledge-base/list")
def list_knowledge_base(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(require_permissions("documents:read")),
    db: Session = Depends(get_db),
):
    q = db.query(KnowledgeArticle)
    if category and category != "all":
        q = q.filter(KnowledgeArticle.category == category)
    if search:
        q = q.filter(KnowledgeArticle.title.ilike(f"%{search}%"))
    return [
        {
            "id": a.id,
            "title": a.title,
            "category": a.category,
            "content": a.content,
            "tags": a.tags,
            "created_at": a.created_at.isoformat(),
        }
        for a in q.order_by(KnowledgeArticle.id.desc()).all()
    ]


@router.post("/knowledge-base", status_code=status.HTTP_201_CREATED)
def create_knowledge_article(
    payload: KnowledgeCreate,
    current_user: User = Depends(require_permissions("documents:write")),
    db: Session = Depends(get_db),
):
    art = KnowledgeArticle(**payload.model_dump(), author_id=current_user.id)
    db.add(art)
    db.commit()
    db.refresh(art)
    return {"id": art.id, "title": art.title}
