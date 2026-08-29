# Omniverse repository analysis

## Finding

This GitHub repository (`NVIDIA-AI-Anomaly`) **does not contain** an NVIDIA Omniverse Kit application, OpenUSD stages, or streaming client. A recursive inventory of the original tree found only DLI notebooks, PPTX decks, preprocess scripts, images, and `data.tar.gz`.

There is therefore **nothing to reuse in-place**. We do **not** invent a fake production Omniverse app.

## Integration strategy (honest)

```
Web application  →  TwinStateEngine (canonical JSON)  →  Web 2D twins (this repo)
                                              └→  Omniverse bridge (WebSocket)
                                                    └→  optional Kit / OpenUSD (deployed separately)
```

| Layer | Status in this repo |
|-------|---------------------|
| Canonical `TwinStateEngine` | Implemented in `services/twin-engine` |
| Web digital twins | Implemented in `apps/web` |
| WebSocket/SSE state pump | `services/omniverse-bridge` |
| Kit extension + USD stages | **Scaffold only** under `integrations/omniverse-twin` |
| Omniverse Streaming / NVCF | Documented in `docs/nvidia-omniverse-deployment.md`; **not required** for the academy |

## Visual language (when a Kit app is connected)

Every 3D object must correspond to a TwinState field:

| Visual | Maps to |
|--------|---------|
| Packet motes (green/red) | `is_anomaly` / discriminator or reconstruction score |
| Feature rails (basic / content / traffic) | KDD feature groups |
| GPU tree farm | XGBoost boosting rounds / `tree_method` |
| Hourglass bottleneck | Autoencoder `latent_dim` |
| Twin towers G / D | GAN generator vs discriminator |
| Threshold plane | Detection threshold |
| Confusion-matrix floor tiles | TP/FP/FN/TN counts |
| Queue of unlabeled packets | Analyst labeling bottleneck (zero-day narrative) |

## Changes required later

1. Create a Kit extension that subscribes to `ws://…/twins/stream`.
2. Bind USD prim attributes to TwinState keys (no second simulation).
3. Deploy via Omniverse Streaming or NVCF independently of Vercel/Modal.

Until then, the web twins **are** the digital twin. The bridge idles with `Omniverse: Offline` on the provider status screen.
