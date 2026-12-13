"""Private learning-material storage.

Local disk is used for development/tests. In production Supabase Storage is
used through its private object API with the server-side service-role key.
The frontend never receives that key or a storage path.
"""

from __future__ import annotations

import re
import time
from pathlib import Path, PurePosixPath
from urllib.parse import quote

import httpx


class StorageError(RuntimeError):
    """A safe storage error that never contains credentials."""

    def __init__(self, message: str, *, code: str = "storage-error", status_code: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def delete_object_with_retry(storage, key: str, attempts: int = 3) -> bool:
    if not key:
        return False
    last_error: StorageError | None = None
    for attempt in range(attempts):
        try:
            return storage.delete(key)
        except StorageError as exc:
            last_error = exc
            if attempt < attempts - 1:
                time.sleep(0.2 * (attempt + 1))
    raise last_error or StorageError("Stored material could not be deleted.")


def safe_filename(filename: str, fallback: str = "material.pdf") -> str:
    name = Path(filename or "").name
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return name[:160] or fallback


def safe_segment(value: str, fallback: str = "unknown") -> str:
    segment = re.sub(r"[^A-Za-z0-9._-]+", "_", (value or "").strip()).strip("._")
    return segment[:120] or fallback


def material_storage_key(owner_id: str, material_id: str, filename: str) -> str:
    return (
        f"users/{safe_segment(owner_id)}/materials/"
        f"{safe_segment(material_id)}/{safe_filename(filename)}"
    )


def validate_storage_key(key: str) -> str:
    if not key or key.startswith("/") or "\\" in key:
        raise StorageError("Invalid storage object key.")
    parts = PurePosixPath(key).parts
    if any(part in {"", ".", ".."} for part in parts):
        raise StorageError("Invalid storage object key.")
    return key


class LocalStorage:
    backend = "local"

    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        validate_storage_key(key)
        path = (self.root / key).resolve()
        if not path.is_relative_to(self.root):
            raise StorageError("Storage path escapes the configured root.")
        return path

    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return key

    def get(self, key: str) -> bytes:
        path = self._path(key)
        if not path.is_file():
            raise StorageError("Stored material was not found.")
        return path.read_bytes()

    def delete(self, key: str) -> bool:
        path = self._path(key)
        if not path.exists():
            return False
        path.unlink()
        return True

    def health(self) -> bool:
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            return self.root.is_dir()
        except OSError:
            return False


class SupabaseStorage:
    backend = "supabase"

    def __init__(
        self,
        url: str,
        service_role_key: str,
        bucket: str,
        timeout_seconds: int = 20,
        client: httpx.Client | None = None,
    ) -> None:
        if not url.startswith("https://") or not service_role_key.strip():
            raise StorageError("Supabase Storage configuration is incomplete.", code="invalid-config")
        if not re.fullmatch(r"[A-Za-z0-9._-]+", bucket or ""):
            raise StorageError("SUPABASE_STORAGE_BUCKET contains invalid characters.", code="invalid-config")
        # Accept either the project base URL or a copied Storage API URL.
        normalized = url.strip().rstrip("/")
        if normalized.endswith("/storage/v1"):
            normalized = normalized[: -len("/storage/v1")]
        self.base_url = normalized
        self._key = service_role_key.strip()
        self.bucket = bucket
        self._client = client or httpx.Client(timeout=timeout_seconds)

    def _headers(self, content_type: str | None = None) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._key}",
            "apikey": self._key,
        }
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    def _object_url(self, key: str) -> str:
        validate_storage_key(key)
        return f"{self.base_url}/storage/v1/object/{self.bucket}/{quote(key, safe='/')}"

    def bucket_exists(self) -> bool:
        try:
            response = self._client.get(
                f"{self.base_url}/storage/v1/bucket/{self.bucket}",
                headers=self._headers(),
                timeout=5,
            )
        except httpx.TimeoutException as exc:
            raise StorageError("Supabase Storage timed out.", code="timeout") from exc
        except httpx.RequestError as exc:
            raise StorageError("Supabase Storage could not be reached.", code="unavailable") from exc

        if response.status_code == 200:
            return True
        if response.status_code == 404:
            return False
        if response.status_code in (401, 403):
            raise StorageError(
                "Supabase Storage rejected the server credentials.",
                code="permission",
                status_code=response.status_code,
            )
        raise StorageError(
            f"Supabase Storage bucket check failed (HTTP {response.status_code}).",
            code="storage-error",
            status_code=response.status_code,
        )

    def put(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        try:
            response = self._client.post(
                self._object_url(key),
                headers={**self._headers(content_type), "x-upsert": "true"},
                content=data,
            )
        except httpx.TimeoutException as exc:
            raise StorageError("Supabase Storage upload timed out.", code="timeout") from exc
        except httpx.RequestError as exc:
            raise StorageError("Supabase Storage could not be reached.", code="unavailable") from exc

        if response.status_code in (200, 201):
            return key
        if response.status_code == 404:
            if not self.bucket_exists():
                raise StorageError(
                    f"The configured Supabase Storage bucket '{self.bucket}' was not found.",
                    code="bucket-not-found",
                    status_code=404,
                )
            raise StorageError(
                "The Supabase Storage upload endpoint was not found. Verify SUPABASE_URL is the project base URL and the bucket name is correct.",
                code="object-path-not-found",
                status_code=404,
            )
        if response.status_code in (401, 403):
            raise StorageError(
                "Supabase Storage denied the upload. Verify the server-side service role key.",
                code="permission",
                status_code=response.status_code,
            )
        if response.status_code == 413:
            raise StorageError("The uploaded file is too large for Supabase Storage.", code="too-large", status_code=413)
        raise StorageError(
            f"Supabase Storage upload failed (HTTP {response.status_code}).",
            code="upload-failed",
            status_code=response.status_code,
        )

    def get(self, key: str) -> bytes:
        try:
            response = self._client.get(self._object_url(key), headers=self._headers())
        except httpx.TimeoutException as exc:
            raise StorageError("Supabase Storage download timed out.", code="timeout") from exc
        except httpx.RequestError as exc:
            raise StorageError("Supabase Storage could not be reached.", code="unavailable") from exc
        if response.status_code == 404:
            raise StorageError("Stored material was not found.", code="not-found", status_code=404)
        if response.status_code in (401, 403):
            raise StorageError("Supabase Storage denied the download.", code="permission", status_code=response.status_code)
        if response.status_code != 200:
            raise StorageError(
                f"Supabase Storage download failed (HTTP {response.status_code}).",
                code="download-failed",
                status_code=response.status_code,
            )
        return response.content

    def delete(self, key: str) -> bool:
        try:
            response = self._client.delete(self._object_url(key), headers=self._headers())
        except httpx.TimeoutException as exc:
            raise StorageError("Supabase Storage delete timed out.", code="timeout") from exc
        except httpx.RequestError as exc:
            raise StorageError("Supabase Storage could not be reached.", code="unavailable") from exc
        if response.status_code == 404:
            return False
        if response.status_code in (401, 403):
            raise StorageError("Supabase Storage denied the delete.", code="permission", status_code=response.status_code)
        if response.status_code not in (200, 204):
            raise StorageError(
                f"Supabase Storage delete failed (HTTP {response.status_code}).",
                code="delete-failed",
                status_code=response.status_code,
            )
        return True

    def health(self) -> bool:
        try:
            return self.bucket_exists()
        except StorageError:
            return False
