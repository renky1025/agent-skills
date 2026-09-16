#!/usr/bin/env python3
"""chrome-bridge: expose the user's logged-in Chrome profile to CDP.

Copies a minimal subset of the real Chrome profile (cookies + local state) into a
scratch directory, launches a SECOND, disposable Chrome instance against that copy
with --remote-debugging-port, and tears it down afterwards.

The copy never touches the user's live profile, and the scratch profile is deleted
on `down` because it holds live session cookies.

Usage:
  bridge.py up    [--port 9222] [--proxy URL|none] [--window-size WxH]
  bridge.py status
  bridge.py down  [--all]

Env:
  BRIDGE_DIR   scratch dir (default: ~/.workbuddy/tmp/chrome-bridge)
  BRIDGE_PROXY default proxy for `up` (default: none)
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request

HOME = os.path.expanduser("~")
BRIDGE_DIR = os.environ.get("BRIDGE_DIR") or os.path.join(
    HOME, ".workbuddy", "tmp", "chrome-bridge"
)
STATE = os.path.join(BRIDGE_DIR, "state.json")

CHROME_CANDIDATES = {
    "darwin": [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary",
    ],
    "linux": [
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ],
    "win32": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ],
}

PROFILE_CANDIDATES = {
    "darwin": [
        os.path.join(HOME, "Library/Application Support/Google/Chrome"),
        os.path.join(HOME, "Library/Application Support/Chromium"),
    ],
    "linux": [
        os.path.join(HOME, ".config/google-chrome"),
        os.path.join(HOME, ".config/chromium"),
    ],
    "win32": [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\User Data"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Chromium\User Data"),
    ],
}


def first_existing(paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


# Files/folders that carry login state. Deliberately minimal: a full profile copy
# is hundreds of MB and often locked while Chrome is running.
MINIMAL_ITEMS = [
    ("Local State", "Local State"),                       # os_crypt key blob
    ("Default/Cookies", "Default/Cookies"),               # encrypted cookies
    ("Default/Cookies-journal", "Default/Cookies-journal"),
    ("Default/Preferences", "Default/Preferences"),
    ("Default/Secure Preferences", "Default/Secure Preferences"),
    ("Default/Local Storage", "Default/Local Storage"),   # some SPAs keep tokens here
    ("Default/Session Storage", "Default/Session Storage"),
]


def copy_profile(src_root, dst_root):
    if os.path.exists(dst_root):
        shutil.rmtree(dst_root)
    os.makedirs(os.path.join(dst_root, "Default"), exist_ok=True)
    copied, missing = [], []
    for rel_src, rel_dst in MINIMAL_ITEMS:
        s = os.path.join(src_root, rel_src)
        d = os.path.join(dst_root, rel_dst)
        if not os.path.exists(s):
            missing.append(rel_src)
            continue
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if os.path.isdir(s):
            shutil.copytree(s, d)
        else:
            shutil.copy2(s, d)
        copied.append(rel_src)
    return copied, missing


def cdp_ready(port, timeout=0.6):
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/json/version", timeout=timeout
        ) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def clean_env():
    """Chrome honours http_proxy/https_proxy. A sandbox-injected proxy makes every
    request fail with ERR_TUNNEL_CONNECTION_FAILED, so strip them."""
    drop = {"http_proxy", "https_proxy", "all_proxy", "no_proxy"}
    return {k: v for k, v in os.environ.items() if k.lower() not in drop}


def cmd_up(args):
    chrome = first_existing(CHROME_CANDIDATES.get(sys.platform, []))
    if not chrome:
        sys.exit("ERROR: no Chrome/Chromium binary found; edit CHROME_CANDIDATES")
    profile_root = first_existing(PROFILE_CANDIDATES.get(sys.platform, []))
    if not profile_root:
        sys.exit("ERROR: no Chrome user-data dir found; edit PROFILE_CANDIDATES")

    scratch_profile = os.path.join(BRIDGE_DIR, "profile")
    os.makedirs(BRIDGE_DIR, exist_ok=True)
    copied, missing = copy_profile(profile_root, scratch_profile)

    if cdp_ready(args.port):
        # Already up against this port: report instead of starting a second instance.
        print(json.dumps({"status": "already-up", "port": args.port}, ensure_ascii=False))
        return

    argv = [
        chrome,
        f"--user-data-dir={scratch_profile}",
        f"--remote-debugging-port={args.port}",
        "--remote-allow-origins=*",
        # Without --no-sandbox Chrome's own sandbox fails to initialise here
        # ("sandbox initialization failed: Operation not permitted") and the
        # network service crash-loops, which shows up as random nav timeouts.
        "--no-sandbox",
        "--disable-gpu",
        "--disable-software-rasterizer",
        "--no-first-run",
        "--no-default-browser-check",
        "--no-service-autorun",
        "--disable-sync",
        "--disable-background-networking",
        f"--window-size={args.window_size}",
        "about:blank",
    ]
    if args.proxy and args.proxy.lower() != "none":
        argv.insert(4, f"--proxy-server={args.proxy}")

    log_path = os.path.join(BRIDGE_DIR, "chrome.log")
    log = open(log_path, "wb")
    # start_new_session: detach from the caller's process group, otherwise the
    # whole instance is taken down when the tool call is terminated (exit 137).
    proc = subprocess.Popen(
        argv, stdout=log, stderr=log, stdin=subprocess.DEVNULL,
        env=clean_env(), start_new_session=True,
    )

    version = None
    for _ in range(40):
        time.sleep(0.5)
        if proc.poll() is not None:
            break
        version = cdp_ready(args.port)
        if version:
            break

    state = {
        "pid": proc.pid,
        "port": args.port,
        "profile": scratch_profile,
        "source_profile": profile_root,
        "chrome": chrome,
        "proxy": args.proxy,
        "log": log_path,
        "copied": copied,
        "missing": missing,
    }
    with open(STATE, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)

    if not version:
        tail = b""
        try:
            tail = open(log_path, "rb").read()[-1200:]
        except Exception:
            pass
        print(json.dumps({
            "status": "failed",
            "detail": tail.decode("utf-8", "replace"),
        }, ensure_ascii=False))
        sys.exit(1)

    print(json.dumps({
        "status": "up",
        "port": args.port,
        "pid": proc.pid,
        "browser": version.get("Browser"),
        "profile": scratch_profile,
        "missing_items": missing,
        "log": log_path,
    }, ensure_ascii=False))


def load_state():
    if not os.path.exists(STATE):
        return None
    try:
        with open(STATE) as f:
            return json.load(f)
    except Exception:
        return None


def cmd_status(args):
    state = load_state()
    if not state:
        print(json.dumps({"status": "down"}, ensure_ascii=False))
        return
    alive = cdp_ready(state["port"]) is not None
    print(json.dumps({
        "status": "up" if alive else "stale",
        "port": state["port"],
        "pid": state["pid"],
        "profile": state["profile"],
        "profile_exists": os.path.exists(state["profile"]),
    }, ensure_ascii=False))


def cmd_down(args):
    state = load_state()
    if state:
        profile = state["profile"]
        pattern = f"user-data-dir={profile}"
        subprocess.run(["pkill", "-f", pattern], capture_output=True)
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/PID", str(state["pid"])], capture_output=True)
        time.sleep(1.5)
        if os.path.exists(profile):
            shutil.rmtree(profile, ignore_errors=True)
        for extra in ("chrome.log", "state.json"):
            p = os.path.join(BRIDGE_DIR, extra)
            if os.path.exists(p):
                os.remove(p)
        print(json.dumps({
            "status": "down",
            "removed_profile": not os.path.exists(profile),
        }, ensure_ascii=False))
        return

    if args.all:
        subprocess.run(["pkill", "-f", "chrome-bridge"], capture_output=True)
    if os.path.exists(BRIDGE_DIR):
        shutil.rmtree(BRIDGE_DIR, ignore_errors=True)
    print(json.dumps({"status": "down", "note": "no state file; removed scratch dir"},
                     ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description="CDP bridge over a copied Chrome profile")
    sub = ap.add_subparsers(dest="cmd", required=True)

    up = sub.add_parser("up")
    up.add_argument("--port", type=int, default=9222)
    up.add_argument("--proxy", default=os.environ.get("BRIDGE_PROXY", "none"))
    up.add_argument("--window-size", default="1300,1500")
    up.set_defaults(func=cmd_up)

    st = sub.add_parser("status")
    st.set_defaults(func=cmd_status)

    dn = sub.add_parser("down")
    dn.add_argument("--all", action="store_true")
    dn.set_defaults(func=cmd_down)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
