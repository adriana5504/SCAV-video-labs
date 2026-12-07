"""Small reproducible probe used for Exercise 10 evidence."""

import concurrent.futures
import time

import cv2
import httpx
import numpy as np


BASE = "http://127.0.0.1:8000"


def one_jpeg_request(payload):
    try:
        response = httpx.post(
            f"{BASE}/jpeg/encode",
            files={"file": ("img.png", payload, "image/png")},
            data={"quality": "50"},
            timeout=15,
        )
        return response.status_code
    except Exception as error:  # evidence should report a client timeout too
        return type(error).__name__


def main():
    cases = [
        (
            "path_traversal",
            lambda: httpx.post(
                f"{BASE}/image/resize",
                files={"file": ("../../etc/passwd", b"not-image", "image/png")},
                data={"width": "10", "height": "10"},
                timeout=10,
            ),
        ),
        (
            "corrupt",
            lambda: httpx.post(
                f"{BASE}/jpeg/encode",
                files={"file": ("bad.png", b"not-image", "image/png")},
                data={"quality": "50"},
                timeout=10,
            ),
        ),
        (
            "huge_target",
            lambda: httpx.post(
                f"{BASE}/battle",
                files={"file": ("bad.png", b"not-image", "image/png")},
                data={"target_size_bytes": "50000001"},
                timeout=10,
            ),
        ),
        (
            "oversized_upload",
            lambda: httpx.post(
                f"{BASE}/jpeg/encode",
                files={
                    "file": (
                        "huge.bin",
                        b"x" * (10 * 1024 * 1024 + 1),
                        "application/octet-stream",
                    )
                },
                data={"quality": "50"},
                timeout=20,
            ),
        ),
    ]
    for name, request in cases:
        response = request()
        print(name, response.status_code, response.text[:120])

    image = np.zeros((256, 256, 3), dtype=np.uint8)
    success, buffer = cv2.imencode(".png", image)
    assert success
    payload = buffer.tobytes()
    start = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=100) as executor:
        statuses = list(executor.map(one_jpeg_request, [payload] * 100))
    print(
        "concurrency_100",
        {status: statuses.count(status) for status in set(statuses)},
        "seconds",
        round(time.time() - start, 2),
    )


if __name__ == "__main__":
    main()
