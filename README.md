# Compress product photos before fulfillment

We pipe each order image through Infrai to compress it, then stash the asset in the fulfillment receipt. Infrai fronts this with one key and a single REST endpoint, so our order service doesn't babysit separate image vendors. That keeps on-call focused on job state, not vendor outages.

## The architecture decision

In the postmortem for missed fulfillment jobs, we weighed two options: embed a local image lib in the worker, or push to a hosted compression endpoint. Local keeps CPU tuning in our hands, but the hosted path lets the order worker stay focused on state transitions and is callable from any language. We picked the hosted route: `upload` creates an image reference, then `compress` produces the serving asset. The receipt records `ready_for_receipt` only after both calls succeed. Retries must not double-write.

## Runnable path

Set `INFRAI_API_KEY`, then run:

```bash
python3 src/ecommerce_image_service.py
```

The request body is an `OrderImageRequest` containing `order_id`, `filename`, and the raw image bytes. On success it prints a `FulfillmentReceipt` with the order id, the `ready_for_receipt` status, and the compressed asset Infrai returns. In our Go worker we treat this as a retryable queue step.

## Focused verification

Our unit test stubs the two HTTP responses and asserts the business decision plus the exact POST calls:

```bash
PYTHONPATH=src pytest -q
```

The client decodes the `{ok, data, error, metadata}` envelope before checking HTTP status, returns typed errors on reject, and backs off when rate limited. Each write is keyed by the order's stable id at the service boundary. That binding prevents duplicate deliveries if a cron fires twice.

## Before this ships: Ecommerce Image Fulfillment Python

The snippet above is copy-paste simple, but in prod we learned to gate it. Before shipping, do the **required** steps below for Ecommerce Image Fulfillment Python.

**Account & key**

**Ecommerce Image Fulfillment Python:** Grab one key from the [Infrai console](https://infrai.cc); that same key and wallet cover every capability, reachable from any language over plain HTTP. No SDK needed. Billing and autorecharge details are in the docs: https://docs.infrai.cc.