import httpx
import pytest

from app.services.storage_service import (
    LocalStorage,
    StorageError,
    SupabaseStorage,
    material_storage_key,
    safe_filename,
)


def test_local_storage_roundtrip_and_cleanup(tmp_path):
    storage = LocalStorage(str(tmp_path / "uploads"))
    key = material_storage_key("owner-1", "material-1", "notes.pdf")
    storage.put(key, b"%PDF-1.4 data", "application/pdf")

    assert storage.get(key) == b"%PDF-1.4 data"
    assert storage.health() is True
    assert storage.delete(key) is True
    assert storage.delete(key) is False
    with pytest.raises(StorageError):
        storage.get(key)


def test_storage_keys_are_sanitised_and_traversal_is_rejected(tmp_path):
    storage = LocalStorage(str(tmp_path / "uploads"))
    assert safe_filename("../../evil name.pdf") == "evil_name.pdf"
    key = material_storage_key("../owner", "material/1", "../notes.pdf")
    assert key == "users/owner/materials/material_1/notes.pdf"

    with pytest.raises(StorageError):
        storage.put("../escape.txt", b"no")


def test_supabase_storage_uses_private_object_api(monkeypatch):
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "POST":
            return httpx.Response(200, json={"Key": "ok"})
        if request.method == "GET" and "/bucket/" in request.url.path:
            return httpx.Response(200, json={"name": "materials"})
        if request.method == "GET":
            return httpx.Response(200, content=b"%PDF-1.4")
        if request.method == "DELETE":
            return httpx.Response(200, json={"message": "deleted"})
        return httpx.Response(500)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    storage = SupabaseStorage(
        url="https://example.supabase.co",
        service_role_key="server-secret",
        bucket="materials",
        client=client,
    )
    key = "users/u1/materials/m1/notes.pdf"
    storage.put(key, b"%PDF-1.4", "application/pdf")
    assert storage.get(key) == b"%PDF-1.4"
    assert storage.delete(key) is True
    assert storage.health() is True

    assert all(request.headers["authorization"] == "Bearer server-secret" for request in requests)
    assert all("server-secret" not in str(request.url) for request in requests)
    assert requests[0].url.path == "/storage/v1/object/materials/users/u1/materials/m1/notes.pdf"


def test_supabase_storage_does_not_leak_key_on_failure():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"message": "denied"})

    storage = SupabaseStorage(
        url="https://example.supabase.co",
        service_role_key="server-secret",
        bucket="materials",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    with pytest.raises(StorageError) as exc:
        storage.put("users/u1/materials/m1/notes.pdf", b"data", "application/pdf")
    assert "server-secret" not in str(exc.value)
    assert "denied" in str(exc.value).lower()
    assert exc.value.status_code == 403
    assert exc.value.code == "permission"


def test_storage_404_distinguishes_missing_bucket_from_bad_endpoint():
    def missing_bucket(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(404, json={"message": "not found"})
        return httpx.Response(404, json={"message": "bucket not found"})

    storage = SupabaseStorage(
        url="https://example.supabase.co",
        service_role_key="server-secret",
        bucket="noevanta-materials",
        client=httpx.Client(transport=httpx.MockTransport(missing_bucket)),
    )
    with pytest.raises(StorageError) as exc:
        storage.put("users/u1/materials/m1/notes.pdf", b"data", "application/pdf")
    assert exc.value.code == "bucket-not-found"
    assert "noevanta-materials" in str(exc.value)

    def existing_bucket(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(404, json={"message": "not found"})
        return httpx.Response(200, json={"name": "noevanta-materials"})

    storage = SupabaseStorage(
        url="https://example.supabase.co",
        service_role_key="server-secret",
        bucket="noevanta-materials",
        client=httpx.Client(transport=httpx.MockTransport(existing_bucket)),
    )
    with pytest.raises(StorageError) as exc:
        storage.put("users/u1/materials/m1/notes.pdf", b"data", "application/pdf")
    assert exc.value.code == "object-path-not-found"


def test_storage_timeout_and_url_normalization():
    def timeout(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("timed out", request=request)

    storage = SupabaseStorage(
        url="https://example.supabase.co/storage/v1/",
        service_role_key="server-secret",
        bucket="materials",
        client=httpx.Client(transport=httpx.MockTransport(timeout)),
    )
    assert storage.base_url == "https://example.supabase.co"
    with pytest.raises(StorageError) as exc:
        storage.put("users/u1/materials/m1/notes.pdf", b"data", "application/pdf")
    assert exc.value.code == "timeout"
