"""Bound request bodies before Starlette parses JSON or multipart data."""
from starlette.datastructures import Headers
from starlette.responses import JSONResponse


class RequestBodyLimit:
    def __init__(self, app, upload_limit: int, json_limit: int = 128 * 1024):
        self.app = app
        self.upload_limit = upload_limit
        self.json_limit = json_limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH", "DELETE"}:
            return await self.app(scope, receive, send)

        limit = self.upload_limit if scope["path"] == "/api/ai/predict" else self.json_limit
        response = JSONResponse({"detail": "Du lieu gui len vuot gioi han."}, status_code=413)
        declared_size = Headers(scope=scope).get("content-length")
        if declared_size is not None:
            try:
                size = int(declared_size)
            except ValueError:
                size = -1
            if size < 0:
                bad_length = JSONResponse({"detail": "Content-Length khong hop le."}, status_code=400)
                return await bad_length(scope, receive, send)
            if size > limit:
                return await response(scope, receive, send)

        body = bytearray()
        while True:
            packet = await receive()
            if packet["type"] == "http.disconnect":
                return
            chunk = packet.get("body", b"")
            if len(body) + len(chunk) > limit:
                return await response(scope, receive, send)
            body.extend(chunk)
            if not packet.get("more_body", False):
                break

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            message = {"type": "http.request", "body": bytes(body), "more_body": False}
            body = None
            return message

        return await self.app(scope, replay, send)
