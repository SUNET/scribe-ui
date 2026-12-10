# Copyright (c) 2025-2026 Sunet.
# Contributor: Kristofer Hallin
#
# This file is part of Sunet Scribe.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import json
import logging
import httpx

from fastapi import Request
from fastapi.responses import Response, StreamingResponse
from nicegui import app
from utils.common import get_auth_header
from utils.helpers import storage_decrypt
from utils.settings import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


# Both pages that show a recording -- the editor and the read-only view --
# ask for this route at import time, and each of them has to, since either
# can be the only one imported. Registering it twice is not an error in
# FastAPI, it just leaves a second route nothing will ever match; the flag
# keeps the route table saying what it means.
_video_proxy_registered = False


def create_video_proxy() -> Response:
    """
    Create a video proxy endpoint to handle video streaming requests
    with token authentication.

    This function sets up the FastAPI route for video streaming.
    """

    global _video_proxy_registered

    if _video_proxy_registered:
        return

    _video_proxy_registered = True

    @app.get("/video/{job_id}")
    async def video_proxy(request: Request, job_id: str) -> Response:
        headers = dict(request.headers)
        headers_auth = get_auth_header()

        if not headers_auth:
            return Response(
                content="Unauthorized",
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )

        encryption_password = storage_decrypt(
            app.storage.user.get("encryption_password"),
        )

        headers["Authorization"] = headers_auth.get("Authorization", "")

        # Streamed, not read whole: a recording can be hundreds of MB, and
        # buffering it held all of it in memory and turned a backend that
        # dropped the connection part way (RemoteProtocolError) into a 500
        # traceback.
        client = httpx.AsyncClient()

        try:
            upstream = await client.send(
                client.build_request(
                    "GET",
                    f"{settings.API_URL}/api/v1/transcriber/{job_id}/videostream",
                    headers={**headers, "Content-Type": "application/json"},
                    content=json.dumps({"encryption_password": encryption_password or ""}),
                ),
                stream=True,
            )
        except httpx.HTTPError:
            await client.aclose()
            return Response(
                content="Error streaming video",
                status_code=502,
            )

        async def body():
            try:
                async for chunk in upstream.aiter_raw():
                    yield chunk
            except httpx.HTTPError:
                # Backend went away mid-body. Headers are sent already, so
                # all that is left is to end the stream; the player retries.
                logger.warning("video stream for job %s cut short", job_id)
            finally:
                await upstream.aclose()
                await client.aclose()

        hop_by_hop = {"transfer-encoding", "connection"}

        return StreamingResponse(
            body(),
            media_type=upstream.headers.get("content-type"),
            headers={
                k: v for k, v in upstream.headers.items() if k.lower() not in hop_by_hop
            },
            status_code=206,
        )
