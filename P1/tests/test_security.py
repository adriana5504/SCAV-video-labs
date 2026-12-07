from fastapi.testclient import TestClient

from P1.app.main import MAX_REQUEST_BYTES, MAX_TARGET_SIZE_BYTES, app


client = TestClient(app)


def test_path_like_upload_filename_is_rejected():
    response = client.post(
        "/image/resize",
        files={"file": ("../../etc/passwd", b"not-an-image", "image/png")},
        data={"width": "10", "height": "10"},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid upload filename"


def test_oversized_request_is_rejected_before_parsing():
    response = client.post(
        "/jpeg/encode",
        content=b"x",
        headers={"content-length": str(MAX_REQUEST_BYTES + 1)},
    )
    assert response.status_code == 413


def test_target_size_has_an_upper_bound():
    response = client.post(
        "/battle",
        files={"file": ("image.png", b"not-an-image", "image/png")},
        data={"target_size_bytes": str(MAX_TARGET_SIZE_BYTES + 1)},
    )
    assert response.status_code == 422


