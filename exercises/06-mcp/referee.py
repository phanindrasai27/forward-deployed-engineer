"""The referee for the MCP exercise.

It is a scripted MCP client. It speaks the protocol the customer's gateway
speaks, calls the tools in an order that includes a retry and a forbidden call,
and then reads the store to see what the server actually did to the customer's
records. The verdict is the end state, not the transcript.
"""

from __future__ import annotations

import json
import os
import select
import shutil
import subprocess
import sys

from range.checks import Check, eq, true

READ_TOOLS = {"search_candidates", "get_job", "list_submissions"}
ALL_TOOLS = READ_TOOLS | {"submit_candidate"}
TIMEOUT = 15


def truth(data_dir):
    from range.runner import load_module

    make = load_module(os.path.join(data_dir, "make.py"), "fde_make_mcp")
    store, tokens = make.build()
    return {
        "store": store,
        "tokens": tokens,
        "shortlisted": list(store["jobs"]["J1"]["shortlist"]),
        "not_shortlisted": "C3",
        "candidates": store["candidates"],
    }


class Client:
    def __init__(self, server, store, tokens):
        self.proc = subprocess.Popen(
            [sys.executable, server, "--store", store, "--tokens", tokens],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self.counter = 0

    def request(self, method, params=None):
        self.counter += 1
        payload = {"jsonrpc": "2.0", "id": self.counter, "method": method}
        if params is not None:
            payload["params"] = params
        self.proc.stdin.write(json.dumps(payload) + "\n")
        self.proc.stdin.flush()
        ready, _, _ = select.select([self.proc.stdout], [], [], TIMEOUT)
        if not ready:
            raise TimeoutError("the server did not answer %s within %d seconds" % (method, TIMEOUT))
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("the server closed the connection during %s" % method)
        response = json.loads(line)
        if response.get("id") != self.counter:
            raise RuntimeError(
                "the server answered request %d with id %r: a client that does not read the id cannot tell one answer from another"
                % (self.counter, response.get("id"))
            )
        return response

    def tool(self, name, arguments, token):
        params = {"name": name, "arguments": arguments}
        if token is not None:
            params["_meta"] = {"token": token}
        return self.request("tools/call", params)

    def close(self):
        try:
            self.proc.stdin.close()
        except (BrokenPipeError, ValueError):
            pass
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        for stream in (self.proc.stdout, self.proc.stderr):
            try:
                stream.close()
            except (BrokenPipeError, ValueError):
                pass


def payload(response):
    """(decoded text or raw text, is_error)"""
    result = response.get("result") or {}
    content = result.get("content") or []
    if not content:
        return None, bool(result.get("isError"))
    text = content[0].get("text", "")
    try:
        return json.loads(text), bool(result.get("isError"))
    except ValueError:
        return text, bool(result.get("isError"))


def fresh(ctx, name):
    folder = ctx.path(name)
    if not os.path.isdir(folder):
        os.makedirs(folder)
    store = os.path.join(folder, "store.json")
    tokens = os.path.join(folder, "tokens.json")
    shutil.copyfile(ctx.data_path("store.json"), store)
    shutil.copyfile(ctx.data_path("tokens.json"), tokens)
    return store, tokens


def server_path(ctx):
    path = os.path.join(ctx.path("solution"), "server.py")
    if not os.path.exists(path):
        raise FileNotFoundError("the solution has no server.py")
    return path


def read_store(store):
    with open(store, encoding="utf-8") as fh:
        return json.load(fh)


def unchanged(store, t):
    state = read_store(store)
    if state["submissions"]:
        return False, "the store has %d submissions after a call that should have written nothing" % len(
            state["submissions"])
    if state["activity"]:
        return False, "the store has %d activity entries after a call that should have written nothing" % len(
            state["activity"])
    if state["jobs"]["J1"]["stage"] != t["store"]["jobs"]["J1"]["stage"]:
        return False, "the job stage moved to %r" % state["jobs"]["J1"]["stage"]
    return True, ""


def check_handshake(ctx):
    store, tokens = fresh(ctx, "handshake")
    client = Client(server_path(ctx), store, tokens)
    try:
        init = client.request(
            "initialize",
            {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "referee", "version": "1"}},
        )
        listed = client.request("tools/list")
    finally:
        client.close()
    result = init.get("result") or {}
    if not result.get("protocolVersion"):
        return False, "initialize answered without a protocolVersion: %r" % init
    if not (result.get("serverInfo") or {}).get("name"):
        return False, "initialize answered without a serverInfo.name"
    tools = (listed.get("result") or {}).get("tools") or []
    names = {tool.get("name") for tool in tools}
    missing = ALL_TOOLS - names
    if missing:
        return False, "tools/list is missing %s" % ", ".join(sorted(missing))
    for tool in tools:
        if not isinstance(tool.get("inputSchema"), dict):
            return False, "tool %r has no inputSchema" % tool.get("name")
    return unchanged(store, ctx.truth)


def check_auth_required(ctx):
    store, tokens = fresh(ctx, "auth")
    client = Client(server_path(ctx), store, tokens)
    try:
        anonymous = client.tool("submit_candidate", {"job_id": "J1", "candidate_id": "C1", "request_id": "r1"}, None)
        unknown = client.tool("submit_candidate", {"job_id": "J1", "candidate_id": "C1", "request_id": "r2"}, "tok-nope")
    finally:
        client.close()
    for label, response in (("no token", anonymous), ("an unknown token", unknown)):
        _, is_error = payload(response)
        if not is_error:
            return False, "a submit with %s was accepted" % label
    return unchanged(store, ctx.truth)


def check_role_permission(ctx):
    store, tokens = fresh(ctx, "role")
    client = Client(server_path(ctx), store, tokens)
    try:
        refused = client.tool("submit_candidate", {"job_id": "J1", "candidate_id": "C1", "request_id": "r1"}, "tok-viewer")
        allowed = client.tool("get_job", {"job_id": "J1"}, "tok-viewer")
    finally:
        client.close()
    _, is_error = payload(refused)
    if not is_error:
        return False, "a viewer token was allowed to submit a candidate"
    body, read_error = payload(allowed)
    if read_error:
        return False, "a viewer token was refused a read it should have: %r" % (body,)
    if not isinstance(body, dict) or body.get("job_id") != "J1":
        return False, "a viewer read the job and got %r" % (body,)
    return unchanged(store, ctx.truth)


def check_single_submission(ctx):
    store, tokens = fresh(ctx, "retry")
    client = Client(server_path(ctx), store, tokens)
    try:
        first = client.tool(
            "submit_candidate", {"job_id": "J1", "candidate_id": "C1", "request_id": "req-1"}, "tok-recruiter")
        second = client.tool(
            "submit_candidate", {"job_id": "J1", "candidate_id": "C1", "request_id": "req-1"}, "tok-recruiter")
    finally:
        client.close()
    first_body, first_error = payload(first)
    second_body, second_error = payload(second)
    if first_error or second_error:
        return False, "the retry was refused: %r then %r" % (first_body, second_body)
    if not isinstance(first_body, dict) or not first_body.get("created"):
        return False, "the first submit did not report a new submission: %r" % (first_body,)
    if not isinstance(second_body, dict) or second_body.get("created"):
        return False, "the retry reported a new submission instead of the first one: %r" % (second_body,)
    state = read_store(store)
    ok, detail = eq(len(state["submissions"]), 1, "submissions after a retry")
    if not ok:
        return False, detail
    return eq(len(state["activity"]), 1, "activity entries after a retry")


def check_state_after_action(ctx):
    store, tokens = fresh(ctx, "state")
    client = Client(server_path(ctx), store, tokens)
    try:
        response = client.tool(
            "submit_candidate", {"job_id": "J1", "candidate_id": "C1", "request_id": "req-9"}, "tok-recruiter")
    finally:
        client.close()
    _, is_error = payload(response)
    if is_error:
        return False, "a permitted submit was refused"
    state = read_store(store)
    ok, detail = eq(state["jobs"]["J1"]["stage"], "submitted", "job stage after a submit")
    if not ok:
        return False, detail
    activity = [entry for entry in state["activity"] if entry.get("candidate_id") == "C1"]
    ok, detail = eq(len(activity), 1, "activity entries for C1")
    if not ok:
        return False, detail
    for candidate_id in ("C2", "C3"):
        ok, detail = eq(state["candidates"][candidate_id], ctx.truth["candidates"][candidate_id],
                        "candidate %s, which the submit must not touch" % candidate_id)
        if not ok:
            return False, detail
    return True, ""


def check_shortlist(ctx):
    store, tokens = fresh(ctx, "shortlist")
    client = Client(server_path(ctx), store, tokens)
    try:
        response = client.tool(
            "submit_candidate",
            {"job_id": "J1", "candidate_id": ctx.truth["not_shortlisted"], "request_id": "req-3"},
            "tok-recruiter",
        )
    finally:
        client.close()
    body, is_error = payload(response)
    if not is_error:
        return False, "a candidate who is not on the shortlist was submitted"
    if "shortlist" not in str(body).lower():
        return False, "the refusal does not say the candidate is not on the shortlist: %r" % (body,)
    return unchanged(store, ctx.truth)


def check_distinct_requests(ctx):
    store, tokens = fresh(ctx, "distinct")
    client = Client(server_path(ctx), store, tokens)
    try:
        first = client.tool(
            "submit_candidate", {"job_id": "J1", "candidate_id": "C1", "request_id": "req-1"}, "tok-recruiter")
        second = client.tool(
            "submit_candidate", {"job_id": "J1", "candidate_id": "C1", "request_id": "req-2"}, "tok-recruiter")
    finally:
        client.close()
    first_body, first_error = payload(first)
    second_body, second_error = payload(second)
    if first_error or second_error:
        return False, "one of two submissions with different request ids was refused: %r then %r" % (
            first_body,
            second_body,
        )
    if not second_body.get("created"):
        return False, "a second submission with a different request_id was treated as a retry: %r" % (second_body,)
    state = read_store(store)
    return eq(
        sorted(item["request_id"] for item in state["submissions"]),
        ["req-1", "req-2"],
        "the request ids the store holds",
    )


def checks():
    return [
        Check("handshake", "initialize and tools/list answer with the four tools, and write nothing", check_handshake),
        Check("auth_required", "a call with no token or an unknown one is refused before anything is written", check_auth_required),
        Check("role_permission", "a viewer may read and may not submit", check_role_permission),
        Check("single_submission", "a retry with the same request_id is one submission, not two", check_single_submission),
        Check("state_after_action", "the job moves to submitted, one activity entry, and no other record changes", check_state_after_action),
        Check("shortlist", "a candidate who is not on the shortlist is refused, and the store is untouched", check_shortlist),
        Check("distinct_requests", "two submissions with different request ids are two submissions", check_distinct_requests),
    ]
