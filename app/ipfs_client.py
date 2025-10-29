import os
import json
import base64
from typing import Iterator, Dict, Any, Optional

import requests


def _encode_topic(topic: str) -> str:
    """Return multibase base64url-encoded topic (prefix 'u')."""
    b64 = base64.urlsafe_b64encode(topic.encode("utf-8")).decode("ascii").rstrip("=")
    return f"u{b64}"


def normalize_api_url(url: str) -> str:
    """
    Normalize an IPFS API endpoint string.
    Accepts multiaddr like "/ip4/127.0.0.1/tcp/5001" or "/dns/ipfs-node/tcp/5001"
    and returns an HTTP base URL like "http://127.0.0.1:5001" or "http://ipfs-node:5001".
    Leaves valid http(s) URLs unchanged.
    """
    if not url:
        return "http://127.0.0.1:5001"

    url = url.strip()
    if url.startswith("http://") or url.startswith("https://"):
        return url.rstrip("/")

    # Very small multiaddr parser for the common forms used here
    # Examples: /ip4/127.0.0.1/tcp/5001 or /dns/ipfs-node/tcp/5001
    parts = [p for p in url.split("/") if p]
    host: Optional[str] = None
    port: Optional[str] = None
    i = 0
    while i < len(parts):
        proto = parts[i]
        if proto in {"ip4", "ip6", "dns", "dns4", "dns6"} and (i + 1) < len(parts):
            host = parts[i + 1]
            i += 2
            continue
        if proto == "tcp" and (i + 1) < len(parts):
            port = parts[i + 1]
            i += 2
            continue
        i += 1

    if host and port:
        return f"http://{host}:{port}"
    # Fallback: return as-is (likely to fail fast at call site)
    return url


class IPFSClient:
    """
    Minimal HTTP-based IPFS client using the Kubo HTTP RPC API.

    Only implements operations needed by this project: add, cat, and pubsub subscribe.
    """

    def __init__(self, api_url: str | None = None, timeout: int = 60):
        base = api_url or os.getenv("IPFS_API_URL", "http://127.0.0.1:5001")
        self.base_url = normalize_api_url(base)
        self.timeout = timeout
        self.session = requests.Session()

    def check_connection(self) -> bool:
        try:
            r = self.session.post(f"{self.base_url}/api/v0/version", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def cat(self, cid: str) -> bytes:
        """Return the raw bytes for a given CID via /api/v0/cat"""
        r = self.session.post(
            f"{self.base_url}/api/v0/cat",
            params={"arg": cid},
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.content

    def add(self, file_path: str) -> Dict[str, Any]:
        """
        Add a file to IPFS via /api/v0/add; returns a dict with at least 'Hash'.
        The HTTP API may return NDJSON with multiple lines; we use the last JSON object.
        """
        with open(file_path, "rb") as f:
            files = {"file": (os.path.basename(file_path), f)}
            r = self.session.post(
                f"{self.base_url}/api/v0/add",
                params={"pin": "true"},
                files=files,
                timeout=self.timeout,
            )
        r.raise_for_status()

        # Some versions stream NDJSON; split by lines and parse last JSON object
        text = r.text.strip()
        last_obj: Dict[str, Any] | None = None
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                last_obj = obj
            except json.JSONDecodeError:
                # Unexpected line format; ignore
                continue
        if not last_obj:
            # Try to parse whole body as JSON
            try:
                last_obj = r.json()
            except Exception as e:
                raise RuntimeError(f"Unexpected /add response: {text[:200]}...") from e
        if "Hash" not in last_obj:
            raise RuntimeError(f"/add response missing Hash: {last_obj}")
        return last_obj

    def pubsub_subscribe(self, topic: str) -> Iterator[Dict[str, Any]]:
        """
        Subscribe to a PubSub topic. Yields dicts where 'data' is raw message bytes
        (decoded from base64), approximating ipfshttpclient's interface.
        Tries multibase(base64url)-encoded topic first; if the daemon returns an error,
        falls back to plain topic argument for broader compatibility.
        """
        def _stream(arg: str) -> Iterator[Dict[str, Any]]:
            with self.session.post(
                f"{self.base_url}/api/v0/pubsub/sub",
                params=[("arg", arg)],
                stream=True,
            ) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    if not line:
                        continue
                    try:
                        obj = json.loads(line.decode("utf-8"))
                        if "data" in obj:
                            try:
                                data_bytes = base64.b64decode(obj["data"])  # base64-std
                            except Exception:
                                data_bytes = obj["data"]
                            yield {"data": data_bytes, **{k: v for k, v in obj.items() if k != "data"}}
                    except json.JSONDecodeError:
                        continue

        # Prefer encoded topic (Kubo 0.24+ HTTP API)
        encoded_topic = _encode_topic(topic)
        try:
            yield from _stream(encoded_topic)
            return
        except requests.HTTPError:
            # Fallback to raw topic for other versions
            yield from _stream(topic)
