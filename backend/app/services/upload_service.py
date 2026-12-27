"""Secure APK upload intake service (never executes uploaded binaries)."""

import logging
import os
from pathlib import Path
import tempfile
import uuid

from fastapi import HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.analyzer import ANALYZER_ENGINE_VERSION
from app.core.config import Settings
from app.core.ownership import can_write_record
from app.core.security import (
    FileValidationError,
    inspect_zip_archive_safety,
    new_sha256_hasher,
    resolve_safe_storage_path,
    sanitize_filename,
    validate_apk_extension,
    validate_zip_magic_bytes,
)
from app.models import APKFile, AnalysisJob
from app.schemas.upload import APKUploadItem, APKUploadListResponse
from app.services.queue_dispatcher import dispatch_analysis_job

logger = logging.getLogger("privacylens.uploads")

CHUNK_SIZE = 1024 * 1024  # 1 MiB streaming chunks
INTAKE_NOTE = (
    "File passed intake checks (extension, size, ZIP header, symlink & central directory safety) "
    "and was queued for isolated static APK analysis without execution."
)
INLINE_INTAKE_NOTE = (
    "File passed intake checks and was queued for single-job isolated static APK analysis "
    "(runs in a stripped-environment subprocess; never executed)."
)
MANUAL_START_NOTE = (
    "File passed intake checks and was stored safely without execution. "
    "Click 'Start analysis' to enqueue static inspection when an analyzer worker is available."
)
QUEUED_STEP_NOTE = "Queued for isolated static analyzer worker"


async def handle_apk_upload(
    db: Session,
    upload: UploadFile,
    settings: Settings,
    owner_key: str,
) -> APKUploadItem:
    """Validate, inspect ZIP metadata safely, hash, store atomically, and queue a job."""
    safe_name = sanitize_filename(upload.filename)
    validate_apk_extension(safe_name)

    upload_root = settings.upload_path
    upload_root.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex}.apk"
    final_path = resolve_safe_storage_path(upload_root, stored_filename)

    tmp_fd, tmp_name = tempfile.mkstemp(prefix=".incoming_", suffix=".tmp", dir=upload_root)
    tmp_path = resolve_safe_storage_path(upload_root, os.path.basename(tmp_name))

    hasher = new_sha256_hasher()
    total_bytes = 0
    header_buf = bytearray()
    header_verified = False
    moved_to_final = False

    try:
        with os.fdopen(tmp_fd, "wb") as dest:
            while True:
                chunk = await upload.read(CHUNK_SIZE)
                if not chunk:
                    break

                if not header_verified:
                    needed = 8 - len(header_buf)
                    header_buf.extend(chunk[:needed])
                    if len(header_buf) >= 4:
                        if not validate_zip_magic_bytes(bytes(header_buf)):
                            raise FileValidationError(
                                "File content does not match a valid APK/ZIP archive header.",
                                status_code=400,
                            )
                        header_verified = True

                total_bytes += len(chunk)
                if total_bytes > settings.max_upload_size_bytes:
                    raise FileValidationError(
                        f"File exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.",
                        status_code=413,
                    )

                hasher.update(chunk)
                dest.write(chunk)

        if total_bytes == 0:
            raise FileValidationError("Uploaded file is empty.", status_code=400)

        if not header_verified:
            raise FileValidationError(
                "File content does not match a valid APK/ZIP archive header.",
                status_code=400,
            )

        # Static metadata-only ZIP inspection (never extracts or executes members)
        zip_meta = inspect_zip_archive_safety(tmp_path)

        # Atomically move validated file into UUID storage path, readable by worker GID only (no exec)
        os.replace(tmp_path, final_path)
        moved_to_final = True
        try:
            if hasattr(os, "chown"):
                os.chown(final_path, -1, settings.analyzer_worker_gid)
                os.chmod(final_path, 0o640)
            else:
                os.chmod(final_path, 0o644)
        except OSError:
            try:
                os.chmod(final_path, 0o644)
            except OSError:
                pass

        sha256_hex = hasher.hexdigest()
        validation_notes = (
            f"Extension (.apk), size limit, ZIP header, and metadata-only archive checks passed "
            f"({zip_meta.entry_count} entries, {zip_meta.total_uncompressed_bytes} bytes uncompressed). "
            "Queued for Androguard static APK parsing in isolated worker."
        )
        if zip_meta.has_encrypted_entries:
            validation_notes += " Warning: archive declares encrypted entries."

        apk_record = APKFile(
            original_filename=safe_name,
            stored_filename=stored_filename,
            storage_path=str(final_path),
            file_size_bytes=total_bytes,
            sha256_hash=sha256_hex,
            content_type="application/vnd.android.package-archive",
            validation_status="validated_with_warnings" if zip_meta.has_encrypted_entries else "validated",
            validation_notes=validation_notes,
            owner_key=owner_key,
            is_demo=False,
        )
        db.add(apk_record)
        db.flush()

        backend_mode = settings.queue_backend.lower()
        default_note = INLINE_INTAKE_NOTE if backend_mode == "inline" else INTAKE_NOTE
        initial_status = "queued" if settings.auto_analyze_on_upload else "awaiting_start"
        initial_message = default_note if settings.auto_analyze_on_upload else MANUAL_START_NOTE
        job = AnalysisJob(
            apk_file_id=apk_record.id,
            status=initial_status,
            progress_pct=0,
            current_step=QUEUED_STEP_NOTE if settings.auto_analyze_on_upload else "Awaiting start",
            status_message=initial_message,
            engine_version=ANALYZER_ENGINE_VERSION,
            owner_key=owner_key,
            is_demo=False,
        )
        db.add(job)
        db.commit()
        db.refresh(apk_record)
        db.refresh(job)
    except Exception:
        db.rollback()
        for candidate in (tmp_path, final_path if moved_to_final else None):
            if candidate is not None and candidate.exists():
                try:
                    candidate.unlink()
                except OSError:
                    pass
        raise

    logger.info(
        "Validated APK upload stored safely",
        extra={"upload_id": apk_record.id},
    )

    analysis_note = (
        (INLINE_INTAKE_NOTE if backend_mode == "inline" else INTAKE_NOTE)
        if settings.auto_analyze_on_upload
        else MANUAL_START_NOTE
    )
    if settings.auto_analyze_on_upload:
        dispatched = dispatch_analysis_job(job.id, settings)
        if backend_mode == "celery" and not dispatched:
            analysis_note = (
                "File passed intake checks and was saved in the database queue, "
                "but Redis/Celery broker dispatch failed. Retry once the queue broker is reachable."
            )
            job.status_message = analysis_note
            db.commit()
            db.refresh(job)
        elif backend_mode == "inline" and not dispatched:
            analysis_note = (
                "File passed intake checks and was saved, but the inline analyzer queue is currently full. "
                "Retry shortly using 'Start analysis'."
            )
            job.status = "awaiting_start"
            job.current_step = "Queue busy — retry shortly"
            job.status_message = analysis_note
            db.commit()
            db.refresh(job)

    return APKUploadItem(
        id=apk_record.id,
        original_filename=apk_record.original_filename,
        file_size_bytes=apk_record.file_size_bytes,
        sha256_hash=apk_record.sha256_hash,
        validation_status=apk_record.validation_status,
        validation_notes=apk_record.validation_notes,
        binary_deleted=bool(apk_record.binary_deleted),
        binary_deleted_at=apk_record.binary_deleted_at,
        analysis_job_id=job.id,
        analysis_status=job.status,
        analysis_note=analysis_note,
        created_at=apk_record.created_at,
    )


def list_uploads(db: Session, limit: int = 20, owner_key: str | None = None) -> APKUploadListResponse:
    if not owner_key:
        return APKUploadListResponse(items=[], total=0)

    total = db.scalar(
        select(func.count()).select_from(APKFile).where(APKFile.owner_key == owner_key)
    ) or 0
    rows = db.scalars(
        select(APKFile)
        .where(APKFile.owner_key == owner_key)
        .options(joinedload(APKFile.analysis_jobs))
        .order_by(APKFile.created_at.desc())
        .limit(limit)
    ).unique().all()

    items: list[APKUploadItem] = []
    for apk in rows:
        job = max(apk.analysis_jobs, key=lambda j: j.created_at) if apk.analysis_jobs else None
        items.append(
            APKUploadItem(
                id=apk.id,
                original_filename=apk.original_filename,
                file_size_bytes=apk.file_size_bytes,
                sha256_hash=apk.sha256_hash,
                validation_status=apk.validation_status,
                validation_notes=apk.validation_notes,
                binary_deleted=bool(apk.binary_deleted),
                binary_deleted_at=apk.binary_deleted_at,
                analysis_job_id=job.id if job else None,
                analysis_status=job.status if job else "awaiting_start",
                analysis_note=job.status_message if job and job.status_message else INTAKE_NOTE,
                created_at=apk.created_at,
            )
        )

    return APKUploadListResponse(items=items, total=total)


def delete_upload(db: Session, upload_id: str, owner_key: str) -> None:
    apk = db.get(APKFile, upload_id)
    if not apk:
        raise HTTPException(status_code=404, detail="Uploaded APK record not found.")
    if not can_write_record(apk.owner_key, owner_key, apk.is_demo):
        raise HTTPException(status_code=403, detail="You do not have permission to delete this upload.")

    for job in list(apk.analysis_jobs):
        if job.status == "processing":
            raise HTTPException(status_code=409, detail="Cannot delete an upload while analysis is running.")
        db.delete(job)

    storage_path = apk.storage_path
    db.delete(apk)
    db.commit()

    if storage_path:
        try:
            candidate = Path(storage_path)
            if candidate.exists() and candidate.is_file():
                candidate.unlink()
        except OSError:
            pass
