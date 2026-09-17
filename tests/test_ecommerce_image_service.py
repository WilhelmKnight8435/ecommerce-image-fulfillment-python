import json
from ecommerce_image_service import InfraiClient, OrderImageRequest, fulfill_order_image


class Response:
    def __init__(self, payload, status=200):
        self.status, self.payload = status, payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return json.dumps(self.payload).encode()


def test_fulfillment_compresses_uploaded_image():
    calls = []
    def opener(req, timeout=30):
        calls.append((req.method, req.full_url, json.loads(req.data)))
        if req.full_url.endswith("/upload"):
            return Response({"ok": True, "data": {"image": "img-7"}})
        return Response({"ok": True, "data": {"url": "compressed/img-7"}})

    client = InfraiClient(api_key="test-key", opener=opener)
    receipt = fulfill_order_image(OrderImageRequest("o-1", "shoe.jpg", b"raw"), client)
    assert receipt.status == "ready_for_receipt"
    assert receipt.compressed_image["url"] == "compressed/img-7"
    assert [c[0] for c in calls] == ["POST", "POST"]
    assert calls[1][2] == {"image": "img-7"}
