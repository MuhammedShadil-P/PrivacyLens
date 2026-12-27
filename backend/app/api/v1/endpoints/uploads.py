"""APK upload intake endpoints (validate and store only, never execute)."""

import io
import zipfile

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.ownership import get_or_create_owner_key, get_owner_key
from app.database.session import get_db
from app.schemas.upload import APKUploadItem, APKUploadListResponse
from app.services.upload_service import delete_upload, handle_apk_upload, list_uploads

router = APIRouter(prefix="/uploads", tags=["uploads"])


def _build_safe_sample_apk_bytes() -> bytes:
    """Build a tiny, harmless synthetic APK so judges/recruiters can try the full real pipeline."""
    manifest = (
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
        'package="org.privacylens.sample.flashlight" '
        'android:versionCode="12" android:versionName="1.2.0">'
        '<uses-sdk android:minSdkVersion="24" android:targetSdkVersion="34" />'
        '<uses-permission android:name="android.permission.CAMERA" />'
        '<uses-permission android:name="android.permission.INTERNET" />'
        '<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />'
        '<application android:label="Sample Flashlight (Synthetic APK)" android:allowBackup="true">'
        '<activity android:name=".MainActivity" android:exported="true" />'
        '<service android:name=".LocationHelperService" android:exported="false" />'
        "</application></manifest>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("AndroidManifest.xml", manifest.encode("utf-8"))
        zf.writestr("classes.dex", b"dex\n035\x00Lcom/google/firebase/analytics/FirebaseAnalytics;")
        zf.writestr("META-INF/MANIFEST.MF", b"Manifest-Version: 1.0\r\nCreated-By: PrivacyLens Sample\r\n")
    return buf.getvalue()


@router.get("", response_model=APKUploadListResponse)
def get_uploads(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> APKUploadListResponse:
    return list_uploads(db=db, limit=limit, owner_key=owner_key)


@router.post("", response_model=APKUploadItem, status_code=status.HTTP_201_CREATED)
async def upload_apk(
    file: UploadFile = File(..., description="Android .apk binary to validate and queue."),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    owner_key: str = Depends(get_or_create_owner_key),
) -> APKUploadItem:
    return await handle_apk_upload(db=db, upload=file, settings=settings, owner_key=owner_key)


@router.post("/sample", response_model=APKUploadItem, status_code=status.HTTP_201_CREATED)
async def upload_sample_apk(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    owner_key: str = Depends(get_or_create_owner_key),
) -> APKUploadItem:
    """Queue a harmless synthetic sample APK through the REAL upload -> worker -> report flow."""
    sample_upload = UploadFile(
        filename="PrivacyLensSampleDemo.apk",
        file=io.BytesIO(_build_safe_sample_apk_bytes()),
    )
    return await handle_apk_upload(db=db, upload=sample_upload, settings=settings, owner_key=owner_key)


@router.delete("/{upload_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_upload(
    upload_id: str,
    db: Session = Depends(get_db),
    owner_key: str | None = Depends(get_owner_key),
) -> None:
    if not owner_key:
        raise HTTPException(status_code=403, detail="You do not have permission to delete this upload.")
    delete_upload(db=db, upload_id=upload_id, owner_key=owner_key)
