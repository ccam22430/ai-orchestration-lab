"""Synthetic test worker; no credentials printed, no external endpoints."""
import json
import os
import pathlib
import urllib.request
import urllib.error
import uuid

root = pathlib.Path(__file__).resolve().parent
agent = str(uuid.UUID(os.environ["PAPERCLIP_AGENT_ID"]))
run = str(uuid.UUID(os.environ["PAPERCLIP_RUN_ID"]))
company = str(uuid.UUID(json.loads((root / "company.json").read_text())["id"]))
headers = {"Authorization": "Bearer " + os.environ["PAPERCLIP_API_KEY"],
           "X-Paperclip-Run-Id": run, "Content-Type": "application/json"}

def request(path, method="GET", body=None):
    req = urllib.request.Request("http://127.0.0.1:3100" + path,
                                 headers=headers, method=method,
                                 data=None if body is None else json.dumps(body).encode())
    with urllib.request.urlopen(req, timeout=10) as response:
        return json.load(response)

def record(name, value):
    with (root / name).open("a") as out:
        out.write(value + "\n")

record("invocations", run)
issues = request("/api/companies/" + company + "/issues")
assert isinstance(issues, list)
owned = [i for i in issues if i.get("assigneeAgentId") == agent
         and i.get("status") == "in_progress"
         and i.get("checkoutRunId") == run and i.get("executionRunId") == run]
if not owned:
    record("skipped", run)
    raise SystemExit(0)
assert len(owned) == 1, "ambiguous owned task"
issue = str(uuid.UUID(owned[0]["id"]))
try:
    result = request("/api/issues/" + issue, "PATCH", {"status": "done"})
except urllib.error.HTTPError as error:
    record("patch_errors", str(error.code))
    raise SystemExit(1)
assert result["id"] == issue and result["status"] == "done"
record("witness", issue + " " + run)
