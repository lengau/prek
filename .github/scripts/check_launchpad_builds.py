#!/usr/bin/env python3
"""Check that all target architectures are built on Launchpad and in latest/candidate."""

import json
import os
import sys
import urllib.request


def fetch_json(url: str, extra_headers: dict[str, str] | None = None) -> dict:
    """Fetch and decode a JSON response from the given URL."""
    headers = {"Accept": "application/json", "User-Agent": "prek-snap-ci"}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def set_ready(value: bool) -> None:
    """Write the ready output for GitHub Actions."""
    output_path = os.environ.get("GITHUB_OUTPUT")
    val = "true" if value else "false"
    if output_path:
        with open(output_path, "a", encoding="utf-8") as f:
            f.write(f"ready={val}\n")
    else:
        print(f"ready={val}")


def check_launchpad_builds(snap_url: str, required_archs: set[str]) -> bool:
    """Return True if no builds are pending and the latest batch is built and uploaded."""
    snap = fetch_json(snap_url)

    pending = fetch_json(snap["pending_builds_collection_link"]).get("entries", [])
    if pending:
        for b in pending:
            print(f"Pending build: {b.get('arch_tag')} ({b.get('buildstate')})")
        return False

    completed_url = snap["completed_builds_collection_link"]
    target_rev = None
    target_req = None
    uploaded_archs: set[str] = set()

    while completed_url:
        page = fetch_json(completed_url)
        entries = page.get("entries", [])
        if not entries:
            break

        if target_rev is None and target_req is None:
            target_rev = entries[0].get("revision_id")
            target_req = entries[0].get("build_request_link")

        in_batch = False
        for b in entries:
            same_batch = (
                (target_rev is not None and b.get("revision_id") == target_rev)
                or (
                    target_rev is None
                    and target_req is not None
                    and b.get("build_request_link") == target_req
                )
            )
            if not same_batch:
                continue
            in_batch = True
            arch = b.get("arch_tag")
            state = b.get("buildstate")
            upload = b.get("store_upload_status")
            print(f"Completed build {arch}: buildstate={state}, store_upload_status={upload}")
            if arch in required_archs and state == "Successfully built" and upload == "Uploaded":
                uploaded_archs.add(arch)

        if required_archs.issubset(uploaded_archs) or not in_batch:
            break
        completed_url = page.get("next_collection_link")

    missing = sorted(required_archs - uploaded_archs)
    if missing:
        print(f"Missing built & uploaded architectures for latest batch: {missing}")
        return False

    print(f"All required architectures ({sorted(required_archs)}) are built and uploaded.")
    return True


def check_snap_store(snap_name: str, required_archs: set[str]) -> bool:
    """Return True if all archs are in latest/candidate and differ from latest/stable."""
    store_data = fetch_json(
        f"https://api.snapcraft.io/v2/snaps/info/{snap_name}?fields=channel-map",
        extra_headers={"Snap-Device-Series": "16"},
    )

    candidate_revs: dict[str, int] = {}
    stable_revs: dict[str, int] = {}
    for entry in store_data.get("channel-map", []):
        ch = entry.get("channel", {})
        track = ch.get("track")
        risk = ch.get("risk")
        arch = ch.get("architecture")
        if track != "latest" or arch not in required_archs:
            continue
        if risk == "candidate":
            candidate_revs[arch] = entry.get("revision")
        elif risk == "stable":
            stable_revs[arch] = entry.get("revision")

    print(f"Store latest/candidate revisions: {candidate_revs}")
    print(f"Store latest/stable revisions: {stable_revs}")

    if not required_archs.issubset(candidate_revs.keys()):
        missing_store = sorted(required_archs - candidate_revs.keys())
        print(f"Missing latest/candidate revisions in Snap Store: {missing_store}")
        return False

    if all(candidate_revs[a] == stable_revs.get(a) for a in required_archs):
        print("All latest/candidate revisions are already in latest/stable; skipping call for testing.")
        return False

    return True


def main() -> int:
    snap_url = os.environ["SNAP_URL"]
    snap_name = os.environ["SNAP_NAME"]
    required_archs = set(os.environ["ARCHITECTURES"].split())

    ready = check_launchpad_builds(snap_url, required_archs) and check_snap_store(
        snap_name, required_archs
    )
    set_ready(ready)
    return 0


if __name__ == "__main__":
    sys.exit(main())
