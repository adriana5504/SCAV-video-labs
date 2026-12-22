from fastapi.testclient import TestClient
from P2.app.main import app
import pytest
import cv2
import numpy as np

client = TestClient(app)


def test_rgb_to_yuv():
    response = client.post(
        "/color/rgb-to-yuv",
        json={"r": 255, "g": 0, "b": 0}
    )

    assert response.status_code == 200

    assert response.json() == {
        "y": 82,
        "u": 90,
        "v": 240
    }


def test_invalid_rgb():
    response = client.post(
        "/color/rgb-to-yuv",
        json={"r": 300, "g": 0, "b": 0}
    )

    assert response.status_code == 422

def test_resize():
    import cv2
    import numpy as np

    # Create a synthetic image
    image = np.zeros((100, 100, 3), dtype=np.uint8)

    # Encode the image into PNG bytes
    success, buffer = cv2.imencode(".png", image)
    assert success

    # Send it to the API
    response = client.post(
        "/image/resize",
        files={
            "file": ("test.png", buffer.tobytes(), "image/png")
        },
        data={
            "width": "50",
            "height": "50"
        }
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"

    # Decode the returned image
    result = cv2.imdecode(
        np.frombuffer(response.content, dtype=np.uint8),
        cv2.IMREAD_COLOR
    )

    assert result is not None
    assert result.shape == (50, 50, 3)

@pytest.mark.parametrize("mode", ["4:4:4", "4:2:2", "4:2:0"])
def test_chroma(mode):
    # Create a synthetic color image
    image = np.zeros((100, 100, 3), dtype=np.uint8)

    # Add different colors to make subsampling meaningful
    image[:, :50] = [255, 0, 0]
    image[:, 50:] = [0, 0, 255]

    # Convert image to PNG bytes
    success, buffer = cv2.imencode(".png", image)
    assert success

    # Send image and chroma mode to the API
    response = client.post(
        "/image/chroma",
        files={
            "file": ("test.png", buffer.tobytes(), "image/png")
        },
        data={"mode": mode}
    )

    # Verify response
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"

    # Decode returned image
    result = cv2.imdecode(
        np.frombuffer(response.content, dtype=np.uint8),
        cv2.IMREAD_COLOR
    )

    assert result is not None
    assert result.shape == image.shape

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_jpeg_encode():
    image = np.random.randint(0, 256, (64, 64, 3), dtype=np.uint8)
    success, buffer = cv2.imencode(".png", image)
    assert success

    response = client.post(
        "/jpeg/encode",
        files={"file": ("test.png", buffer.tobytes(), "image/png")},
        data={"quality": "50"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["quality"] == 50
    assert body["original_shape"] == [64, 64]
    assert body["compressed_size_bytes"] > 0
    assert body["psnr_db"] is not None


def test_battle():
    # Create a synthetic gradient/color image so JPEG and JPEG2000 compress meaningfully
    image = np.zeros((100, 100, 3), dtype=np.uint8)
    image[:, :50] = [255, 0, 0]
    image[:, 50:] = [0, 255, 0]

    success, buffer = cv2.imencode(".png", image)
    assert success

    response = client.post(
        "/battle",
        files={"file": ("test.png", buffer.tobytes(), "image/png")},
        data={"target_size_bytes": "5000"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["target_size_bytes"] == 5000
    assert "jpeg" in body and "jpeg2000" in body
    assert body["jpeg"]["actual_size_bytes"] > 0
    assert body["jpeg2000"]["actual_size_bytes"] > 0
    assert body["jpeg"]["ssim"] is not None
    assert body["jpeg2000"]["ssim"] is not None

def test_invalid_inputs():
    # Empty file on /battle -> 400
    res_empty = client.post(
        "/battle",
        files={"file": ("empty.png", b"", "image/png")},
        data={"target_size_bytes": "5000"},
    )
    assert res_empty.status_code == 400

    # Corrupt image bytes on /jpeg/encode -> 400
    res_corrupt = client.post(
        "/jpeg/encode",
        files={"file": ("bad.png", b"not-an-image", "image/png")},
        data={"quality": "50"},
    )
    assert res_corrupt.status_code == 400
