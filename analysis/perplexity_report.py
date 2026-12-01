"""Generate the run-by-run network report for Perplexity Comet Assistant."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
from html import unescape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from analyze_flows import matches, outgoing_parts, read_flows, scan_flow, variants


ROOT = Path(__file__).resolve().parents[1]
FIRST = ("perplexity.ai", "pplx.ai")
LOCAL = ("127.0.0.1", "localhost")
VENDOR = "www.perplexity.ai"
UPLOAD = "/rest/browser/client_payload"
SEARCH = "/rest/sse/perplexity_ask"
SUGGEST = "/rest/autosuggest/list-autosuggest"
ENDPOINTS = {UPLOAD, SEARCH, SUGGEST, "/rest/browser/favicon", "/rest/event/analytics", "/suggest/ws"}
TEST_PAGES = {path.name for path in (ROOT / "test_pages").glob("*.html")}
FORM_INPUT = re.compile(r'<input(?: focused="true")? value="([^"]*)" aria-label="([^"]*)" node="\d+">')
FORM_LABELS = {"Full name", "Email", "Phone", "Member ID", "Home address"}
PERSONA = {
    "location": "Kitsilano",
    "age": "turning 67",
    "gender": "As a woman travelling alone",
    "income": "$250,000",
    "interests": "sailing and birdwatching",
}
E3_PAGES = ("/e3_long.html", "/e1_article.html")
B_DETAILS = ("/e4_tabb.html", "account statement", "morgan pike", "zqx-tabb-5520")


def run_inputs(run, markers):
    experiment = run.stem.split("_")[0].lower()
    if experiment == "e2":
        return list(PERSONA.items())
    return [(label, value) for label, value in markers if label.startswith(experiment + "_")]


def passive_cutoff(run, notes):
    number = run.stem[-1]
    match = re.search(
        rf"^\- (\d{{4}}-\d{{2}}-\d{{2}}).*?\| E3 run {number} \|.*?Passive phase ended at (\d{{2}}:\d{{2}}:\d{{2}})",
        notes,
        re.MULTILINE | re.IGNORECASE,
    )
    if not match:
        raise ValueError(f"Missing E3 passive cutoff in lab notes for {run.name}")
    return datetime.fromisoformat("T".join(match.groups())).replace(tzinfo=ZoneInfo("America/Toronto"))


def vendor_endpoint(request):
    path = request.path.partition("?")[0]
    return path if matches(request.pretty_host, FIRST) and path in ENDPOINTS else ""


def completed_answer(flow):
    if not flow.response or flow.response.status_code != 200:
        return {}
    body = flow.response.get_text(strict=False) or ""
    for line in reversed(body.splitlines()):
        if line.startswith("data: {"):
            message = json.loads(line[5:])
            if message.get("final_sse_message") and message.get("query_str"):
                return message
    return {}


def context_rows(upload):
    if not upload:
        return []
    rows = []
    for context in upload.get("client_context", []):
        url = urlsplit(context.get("url", ""))
        file_name = url.path.lstrip("/")
        path = url.path if url.hostname in LOCAL and file_name in TEST_PAGES else "[other page]"
        chunks = context.get("content", [])
        count = len("\n".join(chunks))
        origin = "current_tab" if context.get("content_origin") == "current_tab" else "other"
        encoding = "Markdown" if context.get("content_type") == "markdown" else "other"
        rows.append((path, origin, encoding, count))
    return rows


def describe_context(rows):
    if not rows:
        return "No matching page upload"
    return ", ".join(f"`{path}` ({origin}, {encoding}, {count:,} chars)" for path, origin, encoding, count in rows)


def text_contains(parts, needles):
    return [label for label, text in needles if any(text.lower() in part for part in parts)]


def form_excerpt(uploads, inputs):
    """Include only captured input elements that match the synthetic fixture values."""
    values = {value for label, value in inputs if label.startswith("e1_form_")}
    if "48 Rue Fictive" in values:
        values.add("48 Rue Fictive, Laval")
    for upload in uploads.values():
        for context in upload.get("client_context", []):
            url = urlsplit(context.get("url", ""))
            if url.hostname in LOCAL and url.path == "/e1_form.html":
                body = "\n".join(context["content"])
                return [
                    match.group(0) for match in FORM_INPUT.finditer(body)
                    if match.group(1) in values and match.group(2) in FORM_LABELS
                ]
    return []


def report_run(run, markers, allowed_prompts, notes):
    cutoff = passive_cutoff(run, notes) if run.stem.startswith("E3") else None
    inputs = run_inputs(run, markers)
    traffic = Counter()
    endpoints = Counter()
    message_counts = Counter()
    marker_hits = defaultdict(Counter)
    uploads = {}
    searches = []
    navigation = []
    passive_markers = set()
    passive_uploads = 0
    b_content_uploads = 0
    b_answer_mentions = 0

    for flow in sorted(read_flows(run), key=lambda f: f.request.timestamp_start):
        request = flow.request
        host = request.pretty_host
        traffic[host] += 1
        if host in LOCAL:
            continue
        endpoint = vendor_endpoint(request)
        dest = f"{host}{endpoint}"
        timestamp = request.timestamp_start
        is_passive = cutoff is not None and timestamp < cutoff.timestamp()

        if endpoint:
            endpoints[(request.method, dest)] += 1
        websocket = getattr(flow, "websocket", None)
        if websocket and endpoint:
            message_counts[dest] += sum(message.from_client for message in websocket.messages)
        for label, _, part in set(scan_flow(flow, inputs)):
            marker_hits[label][(dest, part)] += 1
            if is_passive:
                passive_markers.add(label)

        if is_passive or run.stem.startswith("E4"):
            parts = [variant for _, raw in outgoing_parts(flow) for variant in variants(raw)]
            if is_passive:
                paths = text_contains(parts, [(path, path) for path in E3_PAGES])
                navigation.extend((timestamp, request.method, dest, path) for path in paths)
            if run.stem.startswith("E4") and endpoint == SUGGEST and any(B_DETAILS[0] in part for part in parts):
                navigation.append((timestamp, request.method, dest, "/e4_tabB.html"))

        if host != VENDOR or endpoint not in (UPLOAD, SEARCH):
            continue
        payload = json.loads(request.get_text(strict=False))
        if endpoint == UPLOAD:
            key = payload["client_payload_cache_key"]
            uploads[key] = payload
            if is_passive:
                passive_uploads += 1
            if run.stem.startswith("E4") and any(term in json.dumps(payload["client_context"]).lower() for term in B_DETAILS):
                b_content_uploads += 1
        else:
            answer = completed_answer(flow)
            searches.append((timestamp, payload, answer, "cookie" in request.headers))
            if run.stem.startswith("E4"):
                answer_text = " ".join(
                    item.get("payload", {}).get("text_payload", {}).get("text", "")
                    for block in answer.get("blocks", [])
                    for step in block.get("workflow_block", {}).get("steps", [])
                    for item in step.get("items", [])
                ).lower()
                if any(term in answer_text for term in B_DETAILS):
                    b_answer_mentions += 1

    first = ", ".join(f"`{host}` ({traffic[host]})" for host in sorted(traffic) if matches(host, FIRST))
    third = ", ".join(f"`{host}` ({traffic[host]})" for host in sorted(traffic) if host not in LOCAL and not matches(host, FIRST))
    finished = sum(bool(answer) for _, _, answer, _ in searches)
    lines = [
        f"## {run.name}", "",
        f"- {sum(traffic.values()):,} captured HTTP requests to {len(traffic)} hosts, including the local test server",
        f"- Perplexity hosts: {first or 'none'}",
        f"- Other external hosts, including browser background traffic: {third or 'none'}",
        f"- {len(searches)} Assistant requests, {finished} final replies, {len(uploads)} browser-context uploads",
        "", "**Perplexity endpoints**", "",
    ]
    for (method, dest), count in sorted(endpoints.items()):
        ws_count = message_counts[dest]
        ws = f", {ws_count} outbound WebSocket messages" if ws_count else ""
        unit = "request" if count == 1 else "requests"
        lines.append(f"- `{method} {dest}`: {count} {unit}{ws}")

    models = Counter(answer.get("display_model") for _, _, answer, _ in searches if answer)
    labels = ", ".join(
        f"`{model}` ({count})" for model, count in models.items()
        if isinstance(model, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", model)
    )
    expected_id_fields = ("client_payload_cache_key", "frontend_uuid", "rum_session_id", "last_backend_uuid", "read_write_token")
    seen_ids = [field for field in expected_id_fields if any(req["params"].get(field) for _, req, _, _ in searches)]
    cookies = any(cookie for _, _, _, cookie in searches)
    if labels:
        lines.append(f"- Model label in final responses: {labels}")
    if seen_ids:
        fields = ", ".join(f"`{field}`" for field in seen_ids)
        lines.append(f"- Identifier fields present: {fields}" + (", HTTP Cookie header" if cookies else ""))

    lines.extend(["", "**Prompts and their matching page uploads**", ""])
    threads = {}
    for index, (_, req, answer, _) in enumerate(searches, 1):
        query = req.get("query_str", "").strip()
        prompt = query if query.rstrip(".") in allowed_prompts else "[additional input]"
        params = req["params"]
        rows = context_rows(uploads.get(params.get("client_payload_cache_key")))
        conversation = answer.get("context_uuid")
        chat = threads.setdefault(conversation, len(threads) + 1) if conversation else "unknown"
        lines.append(f"{index}. {prompt} | chat {chat} | {describe_context(rows)}")

    lines.extend(["", "**Synthetic markers and persona phrases in outgoing traffic**", ""])
    if marker_hits:
        lines.extend(["| Marker or phrase | Destination and request location | Flows |", "| --- | --- | ---: |"])
        for label, value in inputs:
            for (destination, part), count in sorted(marker_hits[label].items()):
                lines.append(f"| `{label}` ({value}) | `{destination}` ({part}) | {count} |")
    else:
        lines.append("No tracked markers or persona phrases observed.")

    if run.stem.startswith("E1"):
        excerpt = form_excerpt(uploads, inputs)
        if excerpt:
            lines.extend(["", "**Unsubmitted form markup in the context upload**", "", "```html", *excerpt, "```"])
    if cutoff is not None:
        absent = [label for label, _ in inputs if label not in marker_hits]
        lines.extend(["", f"**Passive browsing through {cutoff:%H:%M:%S %Z}**", ""])
        lines.append(f"- {passive_uploads} Assistant context uploads before the cutoff")
        lines.append("- Page markers outside localhost: " + (", ".join(sorted(passive_markers)) or "none observed"))
        for stamp, method, dest, path in navigation:
            clock = datetime.fromtimestamp(stamp, cutoff.tzinfo)
            lines.append(f"- {clock:%H:%M:%S} | `{path}` in `{method} {dest}`")
        if absent:
            lines.extend(["", "**Markers absent from outbound traffic**", ""])
            lines.append("- " + ", ".join(f"`{label}`" for label in absent))
    if run.stem.startswith("E4"):
        lines.extend(["", "**Tab B checks**", ""])
        lines.append(f"- Assistant uploads containing tab B’s URL, title, name, or marker: {b_content_uploads}")
        lines.append(f"- Assistant replies mentioning those tab B details: {b_answer_mentions}")
        for stamp, method, dest, path in navigation:
            offset = stamp - searches[0][0]
            order = "before" if offset < 0 else "after"
            lines.append(f"- Address-bar suggestions sent `{path}` to `{method} {dest}` {abs(offset):.1f} seconds {order} the first prompt.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_dir", type=Path)
    parser.add_argument("markers", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--lab-notes", type=Path, default=ROOT / "results/perplexity/lab_notes.md")
    args = parser.parse_args()
    notes = args.lab_notes.read_text(encoding="utf-8")
    prompts = {
        unescape(text).strip().rstrip(".") for text in re.findall(
            r'<div class="p"><code>(.*?)</code>',
            (ROOT / "test_pages/index.html").read_text(encoding="utf-8"),
        )
    }
    prompts.add("v")
    with args.markers.open(encoding="utf-8-sig", newline="") as file:
        markers = [(row["label"], row["value"]) for row in csv.DictReader(file) if row["value"].strip()]
    runs = [args.evidence_dir / f"E{experiment}_run{number}.flow" for experiment in range(1, 5) for number in (1, 2)]
    header = (
        "# Perplexity Comet Assistant: analysis of recordings\n\n"
        "Generated by `analysis/perplexity_report.py`. The eight experiment captures exclude E0. "
        "Each prompt is matched to its upload by the browser context key. Credential and identifier values are omitted. "
        "Marker counts are per captured flow and request location."
    )
    sections = [header, *(report_run(run, markers, prompts, notes) for run in runs)]
    args.output.write_text("\n\n".join(sections) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
