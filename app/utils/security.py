import time
from collections import defaultdict, deque

from flask import jsonify, request


def init_app(app):
    hits = defaultdict(deque)

    @app.before_request
    def guard():
        if request.method == "GET":
            return
        origin = request.headers.get("Origin")
        if origin and origin != request.host_url.rstrip("/"):
            return jsonify(error="Cross-site request refused."), 403
        simulate = request.path == "/api/simulate"
        q = hits[(request.remote_addr, simulate)]
        now = time.time()
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= (600 if simulate else 60):
            return jsonify(error="Too many requests. Wait a minute."), 429
        q.append(now)

    @app.after_request
    def headers(r):
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["X-Frame-Options"] = "DENY"
        r.headers["Referrer-Policy"] = "same-origin"
        r.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        return r
