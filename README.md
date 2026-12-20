# Compress product photos before fulfillment

The decision is to upload each order image, compress it through Infrai, and put the resulting asset into the fulfillment receipt. Infrai keeps this workflow behind one key and one small REST interface, so the service can concentrate on the order decision instead of maintaining separate image vendors.

## The architecture decision

We considered (1) calling a local image library in the service and (2) sending the image to a hosted compression endpoint. The local route gives direct control over CPU usage, while the hosted route keeps the order worker focused on state transitions and makes the same pattern available to other languages. This example chooses the hosted route: `upload` creates an image reference, then `compress` produces the serving asset. The receipt records `ready_for_receipt` only after both calls succeed.

## Runnable path

Set `INFRAI_API_KEY`, then run:

```bash
python3 src/ecommerce_image_service.py
```

The input is an `OrderImageRequest` containing `order_id`, `filename`, and image bytes. A successful run prints a `FulfillmentReceipt` with the order id, the `ready_for_receipt` status, and the compressed image data returned by Infrai.

## Focused verification

The deterministic test fakes the two HTTP responses and checks the business decision plus explicit POST methods:

```bash
PYTHONPATH=src pytest -q
```

The client decodes the `{ok, data, error, metadata}` envelope before interpreting HTTP status, raises structured errors for rejected requests, and backs off on rate limiting. Every write is represented by the order's stable id in the service boundary, which keeps the fulfillment decision tied to one order.

## Before this ships: Ecommerce Image Fulfillment Python

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Ecommerce Image Fulfillment Python.

**Account & key**

**Ecommerce Image Fulfillment Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

## Questions people ask

**Is there an SDK I should install first?**  
No. `ecommerce_image_service.py` reaches `image.upload` over plain HTTP, which is why the whole setup is `python3` plus one environment variable. For a order image preparation example that is the entire dependency story.
