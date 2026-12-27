"""Isolated subprocess entrypoint for running one APK analysis job.

Enforces OS resource limits (memory, CPU time, file size) on Linux workers
and writes structured JSON output to a temporary file without touching the DB.
"""

import json
import os
from pathlib import Path
import sys

from app.analyzer import ANALYZER_ENGINE_VERSION
from app.analyzer.models import ApkAnalysisPayload
from app.analyzer.orchestrator import analyze_apk_file


def _apply_posix_resource_limits(max_memory_mb: int, max_cpu_seconds: int) -> None:
    try:
        import resource
    except ImportError:
        return  # Windows host test environment

    try:
        mem_bytes = max_memory_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
    except (ValueError, OSError):
        pass

    try:
        resource.setrlimit(resource.RLIMIT_CPU, (max_cpu_seconds, max_cpu_seconds))
    except (ValueError, OSError):
        pass

    try:
        max_out_bytes = 32 * 1024 * 1024  # 32 MiB JSON output ceiling
        resource.setrlimit(resource.RLIMIT_FSIZE, (max_out_bytes, max_out_bytes))
    except (ValueError, OSError):
        pass

    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    except (ValueError, OSError):
        pass


def main() -> int:
    if len(sys.argv) != 3:
        sys.stderr.write("Usage: python -m app.analyzer.runner <apk_path> <output_json>\n")
        return 2

    os.umask(0o077)
    apk_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    if apk_path.is_symlink() or not apk_path.is_file():
        sys.stderr.write("Invalid APK path.\n")
        return 3
    if output_path.is_symlink():
        sys.stderr.write("Refusing symlink output path.\n")
        return 3

    max_file_mb = int(os.environ.get("MAX_UPLOAD_SIZE_MB", "100"))
    max_mem_mb = int(os.environ.get("ANALYZER_MAX_MEMORY_MB", "450"))
    max_cpu_sec = int(os.environ.get("ANALYZER_TIMEOUT_SECONDS", "60"))

    _apply_posix_resource_limits(max_memory_mb=max_mem_mb, max_cpu_seconds=max_cpu_sec)

    try:
        payload = analyze_apk_file(apk_path, max_file_bytes=max_file_mb * 1024 * 1024)
    except MemoryError:
        payload = ApkAnalysisPayload(
            engine_version=ANALYZER_ENGINE_VERSION,
            overall_status="failed",
            error_code="memory_limit_exceeded",
            error_message="Static analysis exceeded the worker memory safety limit.",
            summary="Analysis halted due to memory safety limit.",
        )
    except Exception:
        payload = ApkAnalysisPayload(
            engine_version=ANALYZER_ENGINE_VERSION,
            overall_status="failed",
            error_code="analyzer_error",
            error_message="Static analyzer encountered an unexpected error while inspecting the APK.",
            summary="Analysis failed due to an unexpected parser error.",
        )

    output_path.write_text(json.dumps(payload.to_dict()), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
