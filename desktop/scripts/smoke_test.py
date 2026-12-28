"""End-to-end smoke test of a running SCRIPTORIUM Desktop runtime.

Registers the first account, installs the TraPrInq model from Zenodo, uploads a page, runs real Kraken
segmentation and recognition, and exports the result as schema-validated TEI and PAGE.

    python smoke_test.py --api http://127.0.0.1:8765 [--sample page.jpg|page.pdf]

Without --sample, a page of handwriting-like text is rendered with Pillow. Recognition of that page is
still real Kraken inference; only the input image is synthetic. Exit code 0 means every step passed.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
import time
import urllib.error
import urllib.request
import uuid

TRAPRINQ = "10.5281/zenodo.14543904"


class Api:
    def __init__(self, base: str):
        self.base, self.token = base.rstrip("/") + "/api/v1", None

    def call(self, method: str, path: str, body=None, raw: bytes | None = None, ctype: str | None = None,
             expect=(200, 201, 202)):
        data, headers = None, {}
        if body is not None:
            data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
        if raw is not None:
            data, headers["Content-Type"] = raw, ctype
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:  # nosec B310 — loopback test URL
                payload, status, ct = r.read(), r.status, r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            payload, status, ct = e.read(), e.code, e.headers.get("Content-Type", "")
        if status not in expect:
            raise AssertionError(f"{method} {path} → {status}: {payload[:500]!r}")
        return json.loads(payload) if "json" in ct else payload


def multipart(field: str, filename: str, content: bytes, ctype: str, extra: dict[str, str]) -> tuple[bytes, str]:
    b = uuid.uuid4().hex
    out = io.BytesIO()
    for k, v in extra.items():
        out.write(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    out.write(f'--{b}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
              f"Content-Type: {ctype}\r\n\r\n".encode())
    out.write(content + f"\r\n--{b}--\r\n".encode())
    return out.getvalue(), f"multipart/form-data; boundary={b}"


def synthetic_page() -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    lines = ["Em nome de Deos amen saibam quantos este", "publico instromento virem que no anno do",
             "nascimento de nosso senhor Jesu Christo de", "mil e quinhentos e noventa e dous annos aos",
             "dezasete dias do mes de outubro na cidade", "de Lisboa nos estaos e casa do despacho"]
    im = Image.new("RGB", (1600, 900), (236, 224, 196))
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("DejaVuSerif-Italic.ttf", 44)
    except OSError:
        font = ImageFont.load_default(size=44)
    for i, t in enumerate(lines):
        d.text((110, 110 + i * 115), t, font=font, fill=(52, 38, 24))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def wait(fn, what: str, timeout: float, every: float = 3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        v = fn()
        if v:
            return v
        time.sleep(every)
    raise AssertionError(f"timed out waiting for {what}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", required=True)
    ap.add_argument("--sample")
    ap.add_argument("--email", default="smoke@example.org")
    a = ap.parse_args()
    api = Api(a.api)
    step = lambda m: print(f"• {m}", flush=True)  # noqa: E731

    pw = "Smoke-Test-Passphrase-2026"
    step("register the first account (platform administrator)")
    me = api.call("POST", "/auth/register", {"email": a.email, "full_name": "Smoke Test", "password": pw},
                  expect=(201, 409))
    api.token = api.call("POST", "/auth/login", {"email": a.email, "password": pw})["access_token"]
    assert api.call("GET", "/me")["is_platform_admin"], "first account is not administrator"

    step(f"install TraPrInq from Zenodo ({TRAPRINQ})")
    models = api.call("GET", "/models")
    mv = next((m for m in models if "TraPrInq" in (m.get("model_name") or "") and m.get("status") == "validated"),
              None)
    if mv is None:
        v = api.call("POST", "/admin/model-registry/install", {"identifier": TRAPRINQ, "accept_license": True})
        vid = v["id"]

        def validated():
            d = api.call("GET", f"/admin/model-versions/{vid}")
            if d["status"] in ("failed", "incompatible"):
                raise AssertionError(f"model installation {d['status']}: {d.get('install_log', [])[-3:]}")
            return d if d["status"] == "validated" else None

        mv = wait(validated, "model validation", 1200, 5)
    print(f"  model version {mv['id']} validated")

    step("create a project and a collection")
    p = api.call("POST", "/projects", {"title": "Desktop smoke test", "languages": ["por"]})
    c = api.call("POST", f"/projects/{p['id']}/collections", {"title": "Samples"})

    step("upload a page")
    if a.sample:
        content = open(a.sample, "rb").read()
        name = a.sample.replace("\\", "/").rsplit("/", 1)[-1]
        ctype = "application/pdf" if name.lower().endswith(".pdf") else "image/jpeg" if name.lower().endswith(
            (".jpg", ".jpeg")) else "image/png"
    else:
        content, name, ctype = synthetic_page(), "synthetic-page.png", "image/png"
    raw, mp = multipart("files", name, content, ctype, {"metadata": json.dumps({"languages": ["por"]})})
    doc = api.call("POST", f"/projects/{p['id']}/collections/{c['id']}/documents", raw=raw, ctype=mp)[0]
    doc = wait(lambda: (lambda d: d if d["ingest_status"] == "ready" else None)(
        api.call("GET", f"/documents/{doc['id']}")), "page extraction", 300)
    page = doc["pages"][0]["id"]

    step("run Kraken segmentation and recognition")
    t0 = time.monotonic()
    jobs = api.call("POST", f"/projects/{p['id']}/recognition-jobs",
                    {"page_ids": [page], "recognition_model_version_id": mv["id"]})
    jid = jobs["jobs"][0]["id"]

    def finished():
        j = api.call("GET", f"/recognition-jobs/{jid}")
        if j["status"] in ("failed", "cancelled"):
            raise AssertionError(f"job {j['status']}: {j.get('error')}")
        return j if j["status"] == "completed" else None

    job = wait(finished, "recognition", 900)
    rec = api.call("GET", f"/recognitions/{job['output_recognition_id']}")
    lines = rec.get("lines") or []
    print(f"  completed in {time.monotonic() - t0:.0f} s, {len(lines)} lines")
    for ln in lines[:3]:
        print(f"    {ln.get('text')!r}")
    assert lines, "no line was recognised"

    step("create a transcription and export TEI and PAGE (schema-validated)")
    tx = api.call("POST", f"/pages/{page}/transcriptions", {"recognition_id": rec["id"]})
    tei = api.call("GET", f"/transcriptions/{tx['id']}/export?format=tei")
    pagexml = api.call("GET", f"/transcriptions/{tx['id']}/export?format=page")
    assert b"<TEI" in tei and b"PcGts" in pagexml
    print(f"  TEI {len(tei)} bytes, PAGE {len(pagexml)} bytes")
    print("SMOKE TEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
