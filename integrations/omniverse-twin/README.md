# Omniverse twin scaffold

There was no Kit app in NVIDIA-AI-Anomaly. This folder is a placeholder for a future extension that:

1. Connects to `ws://<api>/api/v1/twins/stream`
2. Writes TwinState metrics onto USD prims (`/World/Packets`, `/World/Autoencoder/Bottleneck`, `/World/GAN/G`, `/World/GAN/D`)
3. Avoids a second simulation

See `docs/omniverse-repo-analysis.md`.
