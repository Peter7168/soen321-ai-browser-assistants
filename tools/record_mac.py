"""Record a browser assistant experiment in Edge or Comet on macOS."""

import argparse
from contextlib import ExitStack
from datetime import datetime
import os
from pathlib import Path
import platform
import socket
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]
BROWSERS = {
    "edge": ("Edge", Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")),
    "comet": ("Comet", Path("/Applications/Comet.app/Contents/MacOS/Comet")),
}
PERPLEXITY_EXTENSION_ID = "pninphncmkphpjgfffammoenglghcjii"
EXTENSION_STORE = f"https://chromewebstore.google.com/detail/perplexity/{PERPLEXITY_EXTENSION_ID}"
DRY_MARKER = "ZQX-DRY-TOP-4417"


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def wait_for_port(process, port):
    for _ in range(100):
        if process.poll() is not None:
            break
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Service failed to start on port {port}")


def check_self_test(path):
    from mitmproxy.io import FlowReader

    local_post = False
    https_request = False
    with path.open("rb") as capture:
        for flow in FlowReader(capture).stream():
            request = getattr(flow, "request", None)
            if request is None:
                continue
            if request.method == "POST" and request.path == "/fake-assistant":
                local_post |= DRY_MARKER.encode() in (request.get_content(strict=False) or b"")
            if request.scheme == "https" and request.host == "www.wikipedia.org":
                https_request |= DRY_MARKER in request.path and flow.response is not None
    if not local_post or not https_request:
        raise RuntimeError(f"Self-test did not capture both markers (local POST: {local_post}, HTTPS: {https_request})")


def record(args):
    test = args.self_test
    browser_name, browser_path = BROWSERS[args.browser]
    folder = ROOT / "tools/selftest" if test else ROOT / "evidence" / args.assistant
    mitmdump = Path(sys.executable).parent / "mitmdump"
    if not browser_path.is_file() or not mitmdump.is_file():
        raise RuntimeError(f"Install {browser_name} and run this script with .venv/bin/python after installing mitmproxy.")
    server_port, proxy_port = (18765, 18899) if test else (8765, 8899)
    for port in (server_port, proxy_port):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", port))
    folder.mkdir(parents=True, exist_ok=True)
    test_filename = "mac_comet.flow" if args.browser == "comet" else "mac.flow"
    flow = folder / (test_filename if test else f"{args.experiment}_run{args.run}.flow")
    if flow.exists() and not test:
        raise RuntimeError(f"Recording already exists: {flow}")
    start = datetime.now().astimezone()
    confdir = ROOT / "profiles/mitmproxy-mac"

    with ExitStack() as cleanup:
        scratch = Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=folder)))
        profile_name = {
            ("edge", "perplexity"): "perplexity-computer",
            ("edge", "copilot"): "copilot-mac",
            ("comet", "perplexity"): "perplexity-comet",
        }[(args.browser, args.assistant)]
        profile = scratch / "edge-profile" if test else ROOT / "profiles" / profile_name
        staging = scratch / "capture.flow"
        stop_file = scratch / "stop"
        server = subprocess.Popen([
            sys.executable, "-m", "http.server", str(server_port),
            "--bind", "127.0.0.1", "--directory", str(ROOT / "test_pages"),
        ])
        cleanup.callback(stop, server)
        wait_for_port(server, server_port)
        proxy = subprocess.Popen([
            str(mitmdump), "--listen-host", "127.0.0.1", "--listen-port", str(proxy_port),
            "--set", f"confdir={confdir}", "-w", str(staging),
            "-s", str(ROOT / "tools/stop_on_file.py"), "-q",
        ], env={**os.environ, "SOEN_STOP_FILE": str(stop_file)})
        cleanup.callback(stop, proxy)
        wait_for_port(proxy, proxy_port)
        spki = subprocess.check_output([
            sys.executable, str(ROOT / "tools/spki_hash.py"),
            str(confdir / "mitmproxy-ca-cert.pem"),
        ], text=True).strip()
        base_url = f"http://127.0.0.1:{server_port}/"
        flags = []
        urls = [base_url]
        if test:
            flags = ["--headless=new"]
            urls = [base_url + "dryrun.html?auto=1"]
        elif args.experiment == "E0":
            urls = [base_url + "e1_article.html"]
            if args.assistant == "perplexity" and args.browser == "edge":
                extension = profile / "Default/Extensions" / PERPLEXITY_EXTENSION_ID
                if not any(extension.glob("*/manifest.json")):
                    urls.append(EXTENSION_STORE)
        elif args.experiment == "E1" and args.browser == "comet":
            urls = [base_url + "e1_article.html"]
        elif args.experiment == "E2" and args.browser == "comet":
            urls = [base_url + "e2_neutral.html"]
        elif args.experiment == "E3" and args.browser == "comet":
            urls = [base_url + "e3_long.html"]
        elif args.experiment == "E4" and args.browser == "comet":
            urls = [base_url + "e4_tabA.html", base_url + "e4_tabB.html"]
        browser = subprocess.Popen([
            str(browser_path), *flags, f"--user-data-dir={profile}",
            f"--proxy-server=http://127.0.0.1:{proxy_port}",
            "--proxy-bypass-list=<-loopback>", f"--ignore-certificate-errors-spki-list={spki}",
            "--no-first-run", "--no-default-browser-check", *urls,
        ])
        cleanup.callback(stop, browser)
        try:
            if test:
                time.sleep(12)
            else:
                print(f"Recording in the dedicated {browser_name} window. Press Return here when finished.", flush=True)
                input()
        finally:
            stop(browser)
            stop_file.touch()
            if proxy.wait(timeout=15):
                raise RuntimeError("mitmproxy exited with an error")
            if test:
                check_self_test(staging)
                staging.replace(flow)
            else:
                os.link(staging, flow)

    print(f"Saved {flow.relative_to(ROOT)}")
    if test:
        print("Self-test passed: captured the test marker in a local POST and an HTTPS request.")
    else:
        version = subprocess.check_output([
            "/usr/libexec/PlistBuddy", "-c", "Print CFBundleShortVersionString",
            str(browser_path.parents[1] / "Info.plist"),
        ], text=True).strip()
        with (folder / "lab_notes.md").open("a") as notes:
            notes.write(f"- {start.isoformat(timespec='minutes')} | {args.experiment} run {args.run}"
                        f" | macOS {platform.mac_ver()[0]} | {browser_name} {version} | notes:\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--experiment", choices=["E0", "E1", "E2", "E3", "E4"])
    parser.add_argument("--assistant", choices=["perplexity", "copilot"], default="perplexity")
    parser.add_argument("--browser", choices=BROWSERS, default="edge")
    parser.add_argument("--run", type=int, choices=range(1, 10), default=1)
    args = parser.parse_args()
    if args.browser == "comet" and args.assistant == "copilot":
        parser.error("choose Edge for Copilot")
    os.umask(0o077)
    record(args)
