from __future__ import annotations

import re
import socket
import time
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

app = FastAPI(title="SIPScope", version="0.1.0", description="SIP infrastructure diagnostics")
app.mount("/static", StaticFiles(directory="sipscope/static"), name="static")


class CheckRequest(BaseModel):
    host: str = Field(min_length=1, max_length=253)
    port: int = Field(default=5060, ge=1, le=65535)
    timeout: float = Field(default=3.0, ge=0.5, le=10.0)

    @field_validator("host")
    @classmethod
    def validate_host(cls, value: str) -> str:
        value = value.strip()
        if not value or any(ch.isspace() for ch in value) or any(ch in value for ch in "/\\@;"):
            raise ValueError("Enter only a hostname or IP address")
        return value


def sip_options_probe(host: str, port: int, timeout: float) -> dict:
    started = time.perf_counter()
    branch = "z9hG4bK-" + uuid.uuid4().hex[:16]
    call_id = uuid.uuid4().hex + "@sipscope"
    tag = uuid.uuid4().hex[:10]
    request = (
        f"OPTIONS sip:{host} SIP/2.0\r\n"
        f"Via: SIP/2.0/UDP sipscope.invalid;branch={branch};rport\r\n"
        "Max-Forwards: 70\r\n"
        f"From: <sip:sipscope@sipscope.invalid>;tag={tag}\r\n"
        f"To: <sip:{host}>\r\n"
        f"Call-ID: {call_id}\r\n"
        "CSeq: 1 OPTIONS\r\n"
        "Contact: <sip:sipscope@sipscope.invalid>\r\n"
        "Accept: application/sdp\r\n"
        "Content-Length: 0\r\n\r\n"
    ).encode("ascii")
    base = {"host": host, "port": port, "transport": "UDP",
            "checked_at": datetime.now(timezone.utc).isoformat()}
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_DGRAM)
        family, socktype, proto, _, address = infos[0]
        with socket.socket(family, socktype, proto) as sock:
            sock.settimeout(timeout)
            sock.sendto(request, address)
            payload, peer = sock.recvfrom(65535)
        elapsed = round((time.perf_counter() - started) * 1000, 1)
        first_line = payload.decode("utf-8", errors="replace").splitlines()[0]
        match = re.match(r"SIP/2\.0\s+(\d{3})\s*(.*)", first_line)
        if not match:
            return {**base, "status": "invalid_response", "reachable": True,
                    "latency_ms": elapsed, "response": first_line[:200],
                    "message": "Received data, but not a recognizable SIP response."}
        return {**base, "status": "responded", "reachable": True,
                "latency_ms": elapsed, "response_code": int(match.group(1)),
                "response_reason": match.group(2), "peer": f"{peer[0]}:{peer[1]}",
                "message": "SIP endpoint responded to OPTIONS."}
    except socket.timeout:
        return {**base, "status": "timeout", "reachable": False,
                "latency_ms": None, "message": f"No UDP response within {timeout:g} seconds."}
    except socket.gaierror as exc:
        return {**base, "status": "dns_error", "reachable": False,
                "latency_ms": None, "message": f"Name resolution failed: {exc}"}
    except OSError as exc:
        return {**base, "status": "network_error", "reachable": False,
                "latency_ms": None, "message": str(exc)}


@app.get("/", response_class=HTMLResponse)
def dashboard():
    with open("sipscope/static/index.html", encoding="utf-8") as page:
        return page.read()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "SIPScope", "version": app.version}


@app.post("/api/check")
def check(request: CheckRequest):
    return sip_options_probe(request.host, request.port, request.timeout)
