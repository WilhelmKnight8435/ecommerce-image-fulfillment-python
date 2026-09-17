"""Order image preparation with a small Infrai HTTP client."""
from dataclasses import dataclass
import base64
import json
import os
import time
from typing import Any, Callable, Dict, Optional
from urllib import request
from urllib.error import HTTPError, URLError


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, api_key: Optional[str] = None, opener: Optional[Callable] = None):
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.opener = opener or request.urlopen
        self.base_url = "https://api.infrai.cc"

    def _post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        for attempt in range(4):
            req = request.Request(self.base_url + path, data=body, headers=headers, method="POST")
            try:
                with self.opener(req, timeout=30) as response:
                    status, raw = response.status, response.read()
            except HTTPError as exc:
                status, raw = exc.code, exc.read()
            except URLError as exc:
                if attempt == 3:
                    raise RuntimeError(f"transport error: {exc.reason}")
                time.sleep(2 ** attempt)
                continue
            env = json.loads(raw.decode("utf-8"))
            if not env.get("ok"):
                error = env.get("error") or {"code": "REQUEST_REJECTED"}
                if status == 429 and attempt < 3:
                    time.sleep(2 ** attempt)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return env.get("data", {})
        raise RuntimeError("request retry limit reached")

    def upload(self, image: bytes, filename: str) -> Dict[str, Any]:
        encoded_image = base64.b64encode(image).decode("ascii")
        return self._post("/v1/image/upload", {"file": encoded_image, "filename": filename})

    def compress(self, image: str) -> Dict[str, Any]:
        return self._post("/v1/image/compress", {"image": image})


@dataclass(frozen=True)
class OrderImageRequest:
    order_id: str
    filename: str
    image: bytes


@dataclass(frozen=True)
class FulfillmentReceipt:
    order_id: str
    status: str
    compressed_image: Any


def fulfill_order_image(order: OrderImageRequest, client: InfraiClient) -> FulfillmentReceipt:
    uploaded = client.upload(order.image, order.filename)
    image_id = uploaded.get("image") or uploaded.get("id")
    if not image_id:
        raise ValueError("upload response did not include an image reference")
    compressed = client.compress(image_id)
    return FulfillmentReceipt(order.order_id, "ready_for_receipt", compressed)


def example() -> FulfillmentReceipt:
    client = InfraiClient()
    order = OrderImageRequest("order-1042", "chair.jpg", b"demo-image-bytes")
    return fulfill_order_image(order, client)


if __name__ == "__main__":
    print(example())
