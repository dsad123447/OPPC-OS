"""Manual, signed OPPC releases from GitHub. No user identity or LAN pairing."""
import hashlib
import io
import json
import re
import shutil
import subprocess as sp
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import lan
from oppc_i18n import t

REPO = "dsad123447/OPPC-OS"
API = f"https://api.github.com/repos/{REPO}/releases?per_page=30"
PUBLIC_KEY = Path(__file__).with_name("github-release.pem")
TAG = r"v\d{1,4}\.\d{1,4}\.\d{1,4}(?:-[a-zA-Z0-9.-]{1,36})?"
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com", "github-releases.githubusercontent.com"}


def validate_url(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in HOSTS:
        raise ValueError("Invalid envelope")


class GitHubRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def transfer(url, sink, limit, expected=None, progress=None):
    validate_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": "OPPC-Updater",
        "Accept": "application/vnd.github+json" if url == API else "application/octet-stream"})
    h = hashlib.sha256()
    n = 0
    until = time.monotonic() + 180
    try:
        with urllib.request.build_opener(GitHubRedirect()).open(req, timeout=18) as response:
            if response.status != 200:
                raise ValueError("Invalid envelope")
            length = response.headers.get("Content-Length")
            if length is not None and not 0 < int(length) <= limit:
                raise ValueError("Incomplete download")
            while chunk := response.read(min(65536, limit + 1 - n)):
                n += len(chunk)
                if n > limit or time.monotonic() > until:
                    raise ValueError("Incomplete download")
                h.update(chunk)
                sink.write(chunk)
                if progress:
                    progress(n, limit)
            if n == 0 or (length is not None and int(length) != n) or (expected and n != limit):
                raise ValueError("Incomplete download")
    except urllib.error.HTTPError as e:
        if e.code in (403,429):
            raise ValueError(t("GitHub ограничил запросы. Попробуйте позже.",
                "GitHub rate limit. Try later.", "GitHub 请求受限，请稍后重试。")) from None
        raise ValueError(f"Invalid response (HTTP {e.code})") from None
    if expected and h.hexdigest() != expected:
        raise ValueError("OPPC SHA-256 mismatch")


def fetch(url, limit):
    data = io.BytesIO()
    transfer(url, data, limit)
    return data.getvalue()


def architecture():
    arch=sp.check_output(["dpkg","--print-architecture"],text=True,timeout=5).strip()
    if arch not in ("armhf","amd64"):raise ValueError("Unsupported architecture")
    return arch

def verify(raw):
    arch=architecture()
    m = lan.signed_payload(raw, PUBLIC_KEY)
    if (not isinstance(m,dict) or m.get("format") != 2 or m.get("repo") != REPO
            or m.get("architecture") != arch or m.get("package") != "lad-desktop"
            or type(m.get("prerelease")) is not bool
            or type(m.get("size")) is not int or not 0 < m["size"] <= lan.MAX
            or not isinstance(m.get("notes"), str) or len(m["notes"]) > 480
            or not all(isinstance(m.get(k),str) and re.fullmatch(pattern,m[k]) for k,pattern in (
                ("version",r"[0-9][0-9a-zA-Z.+~:-]{1,63}"), ("tag",TAG),
                ("file",r"OPPC-[A-Za-z0-9.+~-]{1,100}-"+arch+r"\.deb"), ("sha256",r"[0-9a-f]{64}")))):
        raise ValueError("Unsupported release")
    return m


def asset(release, name, limit):
    matches = [x for x in release["assets"] if x["name"] == name and x["state"] == "uploaded"]
    if len(matches) != 1 or not 0 < matches[0]["size"] <= limit:
        raise ValueError("Unsupported release")
    return f'https://github.com/{REPO}/releases/download/{release["tag_name"]}/{name}'


def latest(releases, previews):
    manifest="OPPC-"+architecture()+".json"
    candidates = [r for r in releases if r.get("draft") is False and r.get("published_at")
                  and (r.get("prerelease") is False or previews and r.get("prerelease") is True)
                  and re.fullmatch(TAG,r.get("tag_name",""))
                  and any(x.get("name") == manifest for x in r["assets"])]
    return max(candidates, key=lambda r:r["published_at"], default=None)


def check(current, previews):
    release = latest(json.loads(fetch(API, 2**21)), previews)
    if not release:
        raise ValueError(t("В выбранном канале пока нет подписанных выпусков OPPC для этой архитектуры.",
                           "No signed releases in this channel yet.", "此频道尚无已签名的版本。"))
    raw = fetch(asset(release,"OPPC-"+architecture()+".json",8192),8192)
    m = verify(raw)
    if m["tag"] != release["tag_name"] or m["prerelease"] != release["prerelease"]:
        raise ValueError("Version mismatch")
    url = asset(release,m["file"],m["size"])
    entry = next(x for x in release["assets"] if x["name"] == m["file"])
    if entry["size"] != m["size"] or entry.get("digest") not in (None,"sha256:"+m["sha256"]):
        raise ValueError("OPPC SHA-256 mismatch")
    rc = sp.run(["dpkg","--compare-versions",m["version"],"gt",current],timeout=10).returncode
    if rc not in (0,1):
        raise ValueError("Invalid version")
    return url, m if rc == 0 else None, raw


def download(url, raw, path, progress=None):
    m = verify(raw)
    if url != f'https://github.com/{REPO}/releases/download/{m["tag"]}/{m["file"]}':
        raise ValueError("Invalid envelope")
    if shutil.disk_usage(path.parent).free < m["size"] + 2**20:
        raise ValueError(t("Недостаточно места.", "Not enough free space.", "可用空间不足。"))
    f = path.open("xb")
    try:
        with f:
            transfer(url, f, m["size"], m["sha256"], progress)
    except Exception:
        path.unlink(missing_ok=True)
        raise
