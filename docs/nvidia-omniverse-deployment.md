# NVIDIA Omniverse deployment

Keep streaming/NVCF **separate** from `docker compose` web.

Suggested:

1. Kit app from `integrations/omniverse-twin` on a GPU workstation or NVCF.
2. Set `OMNIVERSE_BRIDGE_URL`.
3. Web continues if the socket is down (status: Offline).

Do not bake Omniverse into Vercel.
