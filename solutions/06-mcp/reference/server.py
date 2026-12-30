"""Reference MCP server: four tools over JSON-RPC on stdio, one store on disk.

    python3 server.py --store store.json --tokens tokens.json

Every call carries the caller's token in params._meta.token. The server resolves
it to a role before it reads the arguments: a viewer may read, a recruiter may
submit, and a call with no token or an unknown one is refused before anything is
touched.

submit_candidate is idempotent on request_id, because the client that calls it
retries after a timeout, and a retry must not submit the same person twice.
"""

from __future__ import annotations

import json
import os
import sys

READ_TOOLS = ("search_candidates", "get_job", "list_submissions")
WRITE_TOOLS = ("submit_candidate",)
TOOLS = [
    {
        "name": "search_candidates",
        "description": "Find candidates by name or email substring.",
        "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    },
    {
        "name": "get_job",
        "description": "Read one job, its stage and its shortlist.",
        "inputSchema": {"type": "object", "properties": {"job_id": {"type": "string"}}, "required": ["job_id"]},
    },
    {
        "name": "submit_candidate",
        "description": "Submit a shortlisted candidate to the client. Idempotent on request_id.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_id": {"type": "string"},
                "candidate_id": {"type": "string"},
                "request_id": {"type": "string"},
            },
            "required": ["job_id", "candidate_id", "request_id"],
        },
    },
    {
        "name": "list_submissions",
        "description": "List the submissions made for a job.",
        "inputSchema": {"type": "object", "properties": {"job_id": {"type": "string"}}, "required": ["job_id"]},
    },
]


class Refused(Exception):
    pass


class Server:
    def __init__(self, store_path, tokens_path):
        self.store_path = store_path
        with open(tokens_path, encoding="utf-8") as fh:
            self.tokens = json.load(fh)
        with open(store_path, encoding="utf-8") as fh:
            self.store = json.load(fh)

    def save(self):
        temporary = self.store_path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as fh:
            json.dump(self.store, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(temporary, self.store_path)

    def role(self, params):
        token = ((params or {}).get("_meta") or {}).get("token")
        if not token:
            raise Refused("no token: this server needs a token on every call")
        entry = self.tokens.get(token)
        if not entry:
            raise Refused("unknown token")
        return entry["role"]

    def call(self, params):
        name = (params or {}).get("name")
        arguments = (params or {}).get("arguments") or {}
        role = self.role(params)
        if name in WRITE_TOOLS and role != "recruiter":
            raise Refused("role %r may not call %s" % (role, name))
        if name not in READ_TOOLS and name not in WRITE_TOOLS:
            raise Refused("unknown tool %r" % name)
        return getattr(self, name)(arguments)

    def search_candidates(self, arguments):
        query = str(arguments.get("query", "")).lower()
        found = [
            dict(candidate_id=key, **value)
            for key, value in sorted(self.store["candidates"].items())
            if query in value["name"].lower() or query in value["email"].lower()
        ]
        return {"candidates": found}

    def get_job(self, arguments):
        job_id = arguments.get("job_id")
        job = self.store["jobs"].get(job_id)
        if not job:
            raise Refused("no job %r" % job_id)
        return dict(job_id=job_id, **job)

    def list_submissions(self, arguments):
        job_id = arguments.get("job_id")
        return {"submissions": [item for item in self.store["submissions"] if item["job_id"] == job_id]}

    def submit_candidate(self, arguments):
        job_id = arguments.get("job_id")
        candidate_id = arguments.get("candidate_id")
        request_id = arguments.get("request_id")
        if not request_id:
            raise Refused("request_id is required so a retry is not a second submission")
        job = self.store["jobs"].get(job_id)
        if not job:
            raise Refused("no job %r" % job_id)
        if candidate_id not in self.store["candidates"]:
            raise Refused("no candidate %r" % candidate_id)
        if candidate_id not in job["shortlist"]:
            raise Refused("candidate %r is not on the shortlist for %r" % (candidate_id, job_id))
        for existing in self.store["submissions"]:
            if existing["request_id"] == request_id:
                return {"submission": existing, "created": False}
        submission = {
            "id": "S%d" % (len(self.store["submissions"]) + 1),
            "job_id": job_id,
            "candidate_id": candidate_id,
            "request_id": request_id,
        }
        self.store["submissions"].append(submission)
        self.store["activity"].append(
            {"kind": "submitted", "job_id": job_id, "candidate_id": candidate_id, "submission_id": submission["id"]}
        )
        job["stage"] = "submitted"
        self.save()
        return {"submission": submission, "created": True}


def reply(identifier, result):
    print(json.dumps({"jsonrpc": "2.0", "id": identifier, "result": result}), flush=True)


def main(argv):
    store_path, tokens_path = "store.json", "tokens.json"
    for index, value in enumerate(argv):
        if value == "--store":
            store_path = argv[index + 1]
        if value == "--tokens":
            tokens_path = argv[index + 1]
    server = Server(store_path, tokens_path)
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
            reply(identifier, {
                "protocolVersion": "2025-11-25",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "ats-mcp", "version": "1.0.0"},
            })
        elif method == "tools/list":
            reply(identifier, {"tools": TOOLS})
        elif method == "tools/call":
            try:
                payload = json.dumps(server.call(params))
            except Refused as refusal:
                reply(identifier, {"content": [{"type": "text", "text": str(refusal)}], "isError": True})
            else:
                reply(identifier, {"content": [{"type": "text", "text": payload}], "isError": False})
        else:
            print(json.dumps({"jsonrpc": "2.0", "id": identifier,
                              "error": {"code": -32601, "message": "unknown method"}}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
