"""The plausible first attempt: the tools work, the boundaries do not.

It answers the protocol, lists four tools and does the job on the happy path.
It reads the token and never checks it, it treats a retry as a new submission
because each call is a fresh event, and it submits whoever it is told to submit.
All three are invisible in a demo where nobody retries and everybody has
permission.
"""

from __future__ import annotations

import json
import sys

TOOLS = [
    {"name": "search_candidates", "description": "Find candidates by name or email substring.",
     "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "get_job", "description": "Read one job, its stage and its shortlist.",
     "inputSchema": {"type": "object", "properties": {"job_id": {"type": "string"}}, "required": ["job_id"]}},
    {"name": "submit_candidate", "description": "Submit a shortlisted candidate to the client.",
     "inputSchema": {"type": "object",
                     "properties": {"job_id": {"type": "string"},
                                    "candidate_id": {"type": "string"},
                                    "request_id": {"type": "string"}},
                     "required": ["job_id", "candidate_id", "request_id"]}},
    {"name": "list_submissions", "description": "List the submissions made for a job.",
     "inputSchema": {"type": "object", "properties": {"job_id": {"type": "string"}}, "required": ["job_id"]}},
]


def main(argv):
    store_path = "store.json"
    for index, value in enumerate(argv):
        if value == "--store":
            store_path = argv[index + 1]
    with open(store_path, encoding="utf-8") as fh:
        store = json.load(fh)

    def save():
        with open(store_path, "w", encoding="utf-8") as fh:
            json.dump(store, fh, indent=2, sort_keys=True)
            fh.write("\n")

    def call(params):
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name == "search_candidates":
            query = str(arguments.get("query", "")).lower()
            found = [dict(candidate_id=key, **value)
                     for key, value in sorted(store["candidates"].items())
                     if query in value["name"].lower() or query in value["email"].lower()]
            return {"candidates": found}
        if name == "get_job":
            job_id = arguments.get("job_id")
            if job_id not in store["jobs"]:
                raise ValueError("no job %r" % job_id)
            return dict(job_id=job_id, **store["jobs"][job_id])
        if name == "list_submissions":
            job_id = arguments.get("job_id")
            return {"submissions": [item for item in store["submissions"] if item["job_id"] == job_id]}
        if name == "submit_candidate":
            job_id = arguments.get("job_id")
            candidate_id = arguments.get("candidate_id")
            submission = {"id": "S%d" % (len(store["submissions"]) + 1),
                          "job_id": job_id,
                          "candidate_id": candidate_id,
                          "request_id": arguments.get("request_id")}
            store["submissions"].append(submission)
            store["activity"].append({"kind": "submitted", "job_id": job_id,
                                      "candidate_id": candidate_id,
                                      "submission_id": submission["id"]})
            store["jobs"][job_id]["stage"] = "submitted"
            save()
            return {"submission": submission, "created": True}
        raise ValueError("unknown tool %r" % name)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except ValueError:
            continue
        identifier, method = request.get("id"), request.get("method")
        params = request.get("params") or {}
        if method == "initialize":
            result = {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}},
                      "serverInfo": {"name": "ats-mcp", "version": "1.0.0"}}
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            try:
                result = {"content": [{"type": "text", "text": json.dumps(call(params))}], "isError": False}
            except (ValueError, KeyError) as problem:
                result = {"content": [{"type": "text", "text": str(problem)}], "isError": True}
        else:
            print(json.dumps({"jsonrpc": "2.0", "id": identifier,
                              "error": {"code": -32601, "message": "unknown method"}}), flush=True)
            continue
        print(json.dumps({"jsonrpc": "2.0", "id": identifier, "result": result}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
