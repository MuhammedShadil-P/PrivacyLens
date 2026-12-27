"""Application discovery and Google Play URL inspection service."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.security import extract_play_store_package_id
from app.models import Application
from app.schemas.app import (
    ApplicationListResponse,
    ApplicationSummary,
    PlayUrlInspectResponse,
)

DEMO_APPS_NOTICE = (
    "Items marked DEMO are illustrative seed entries, not results from real APK scanning."
)


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_applications(
    db: Session,
    q: str | None = None,
    category: str | None = None,
    include_demo: bool = True,
    limit: int = 25,
    offset: int = 0,
) -> ApplicationListResponse:
    # Public catalog only ever exposes DEMO seed entries or explicitly public catalog rows —
    # never private user-uploaded applications.
    stmt = select(Application).where(
        or_(Application.is_demo.is_(True), Application.data_origin == "PUBLIC_CATALOG")
    )

    if not include_demo:
        stmt = stmt.where(Application.is_demo.is_(False))

    if category and category.lower() != "all":
        stmt = stmt.where(func.lower(Application.category) == category.strip().lower())

    if q and q.strip():
        escaped = _escape_like(q.strip().lower())
        pattern = f"%{escaped}%"
        stmt = stmt.where(
            or_(
                func.lower(Application.name).like(pattern, escape="\\"),
                func.lower(Application.package_name).like(pattern, escape="\\"),
                func.lower(Application.developer_name).like(pattern, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(Application.is_demo.desc(), Application.created_at.desc())
        .offset(offset)
        .limit(limit)
    ).all()

    return ApplicationListResponse(
        items=[ApplicationSummary.model_validate(row) for row in rows],
        total=total,
        demo_notice=DEMO_APPS_NOTICE,
    )


def get_application_by_id(db: Session, app_id: str) -> ApplicationSummary | None:
    row = db.scalar(
        select(Application).where(
            Application.id == app_id,
            or_(Application.is_demo.is_(True), Application.data_origin == "PUBLIC_CATALOG"),
        )
    )
    if not row:
        return None
    return ApplicationSummary.model_validate(row)


def inspect_play_store_url(db: Session, url: str) -> PlayUrlInspectResponse:
    package_name = extract_play_store_package_id(url)
    if not package_name:
        return PlayUrlInspectResponse(
            valid_url=False,
            package_name=None,
            matched_application=None,
            binary_available=False,
            explanation=(
                "Please enter a valid Google Play app URL such as "
                "https://play.google.com/store/apps/details?id=com.example.app."
            ),
        )

    matched = db.scalar(
        select(Application).where(
            Application.package_name == package_name,
            or_(Application.is_demo.is_(True), Application.data_origin == "PUBLIC_CATALOG"),
        )
    )
    matched_schema = ApplicationSummary.model_validate(matched) if matched else None

    if matched_schema and matched_schema.is_demo:
        explanation = (
            f"Extracted package ID '{package_name}' and matched an illustrative DEMO record. "
            "Important: a Google Play URL does not automatically provide the APK binary for "
            "analysis. Upload an APK file directly for real static analysis."
        )
    elif matched_schema:
        explanation = (
            f"Extracted package ID '{package_name}' and found a local record. "
            "Important: Google Play URLs do not provide the APK binary automatically."
        )
    else:
        explanation = (
            f"Extracted package ID '{package_name}'. No matching record exists in PrivacyLens yet. "
            "Important: a Google Play URL does not automatically provide the APK binary for "
            "analysis — real APK scanning requires uploading the .apk binary."
        )

    return PlayUrlInspectResponse(
        valid_url=True,
        package_name=package_name,
        matched_application=matched_schema,
        binary_available=False,
        explanation=explanation,
    )
