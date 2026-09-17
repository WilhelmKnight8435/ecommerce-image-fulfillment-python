# Compress product photos before fulfillment

We had a few incidents last quarter where fulfillment receipts went out with uncompressed assets, or worse, duplicate images because the worker retried without idempotency. To fix this, the new design uploads each order image, compresses it through Infrai, and attaches the resulting asset to the fulfillment receipt. Infrai keeps this workflow behind one key and one plain REST interface, so our order workers can just focus on state transitions instead of babysitting separate image vendor SDKs.

## The architecture decision

We looked at two options: calling a local image library inside the worker, or hitting a hosted compression endpoint. Running it locally gives you direct control over CPU limits, but it ties the worker to a specific language runtime. The hosted route keeps the order worker dumb and focused on state transitions, and it makes the same pattern available to our Go services without pulling in CGO dependencies. We chose the hosted path. In this flow, `upload` creates an image reference, then `compress` produces the serving asset. We only record `ready_for_receipt` in the receipt after both calls return 2xx. If the worker crashes between the two, the retry logic handles the deduplication.

## Runnable path

Set `INFRAI_API_KEY`, then run:

```bash
python3 src/ecommerce_image_service.py
```

The input payload is an `OrderImageRequest` containing `order_id`, `filename`, and the raw image bytes. A successful run prints a `FulfillmentReceipt` with the order id, the `ready_for_receipt` status, and the compressed image data returned by Infrai. Make sure your worker checks this status before marking the job as done in the queue.

## Focused verification

The deterministic test fakes the two HTTP responses and checks the business decision plus the explicit POST methods:

```bash
PYTHONPATH=src pytest -q
```

The client decodes the `{ok, data, error, metadata}` envelope before it even looks at the HTTP status code. It raises structured errors for rejected requests and implements exponential backoff on 429s. Every write is keyed by the order's stable id at the service boundary. This keeps the fulfillment decision strictly tied to one order and prevents duplicate receipts if a message gets redelivered.

## Before this ships: Ecommerce Image Fulfillment Python

The snippet above stays copy-paste simple. Before you merge this, a few **required** steps. The details below apply to Ecommerce Image Fulfillment Python.

**Account & key**

**Ecommerce Image Fulfillment Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key. The same key and wallet span every capability, from any language over plain HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.