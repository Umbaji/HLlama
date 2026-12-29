"""Security headers on every HTTP response of the API.

A header a route already set wins: the consent pages send their own, stricter
Content-Security-Policy for their HTML, and that one must reach the browser
unchanged. The JSON API gets a policy that loads nothing and cannot be framed.
"""

from starlette.types import ASGIApp, Message, Receive, Scope, Send

_BASELINE: tuple[tuple[bytes, bytes], ...] = (
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"strict-transport-security", b"max-age=31536000; includeSubDomains"),
    (b"cross-origin-opener-policy", b"same-origin"),
    (b"cross-origin-resource-policy", b"same-origin"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
)

# Only for responses that are not HTML: an HTML page without a policy of its
# own (the interactive docs, in development only) loads scripts and styles
# this policy would block.
_NON_HTML_CSP = (
    b"content-security-policy",
    b"default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
)


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                message = {**message, "headers": with_security_headers(message.get("headers", []))}
            await send(message)

        await self.app(scope, receive, send_with_headers)


def with_security_headers(
    headers: list[tuple[bytes, bytes]],
) -> list[tuple[bytes, bytes]]:
    present = {name.lower() for name, _ in headers}
    added = [(name, value) for name, value in _BASELINE if name not in present]
    content_type = next(
        (value.lower() for name, value in headers if name.lower() == b"content-type"),
        b"",
    )
    if _NON_HTML_CSP[0] not in present and not content_type.startswith(b"text/html"):
        added.append(_NON_HTML_CSP)
    return [
        (name, value) for name, value in headers if name.lower() != b"server"
    ] + added
