# Step 7 — Docker

Ship it with a **Dockerfile** + **docker-compose.yml**. The compose file binds the port to **127.0.0.1:8080 only**. Our very first build listened on **0.0.0.0** (every interface) — that exposed the vulnerable app to the whole network; we fixed it to localhost. **Lesson:** never put a deliberately vulnerable app on the network.

The finished code for this step lives in `../../app/server.py`. Build on the previous step.
