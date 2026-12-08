"""In-app approval tests for com.vantiq.accel.notify.Hub 0.3.0 (NOTES.md, "Tests to add").

Usage:
    python -I tests/app_approval_tests.py --namespace AssetReusability_Test [options]

Options:
    --package PKG     Run against a copy of the hub in another package (default com.vantiq.accel.notify).
    --replies         Test 10b: an email reply naming an app approval's code (needs the EmailChannel
                      source and the EmailReply rule; with the real hub only).
    --itsm            Test 13: governed ITSM ticket actions verify an app approval (real hub only).
    --generator       Test 15: read the installed hub's EmailChannel overlay (needs imapHost set).
    --user-token      Test 16: calls with the User-profile token read from
                      %USERPROFILE%\\.vantiq\\user-profile.<namespace>.token.json. The token is never
                      printed, logged or copied.

Nothing is sent: app approvals send nothing, and the one email approval is asked while the email channel
is inactive or in testMode. Every approval the suite creates carries context.suite, and the suite deletes
its approvals, decisions, waiters and probe resources at the end. Names and addresses are never printed.
"""
import argparse
import json
import os
import pathlib
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid

WS = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WS / "tools"))
from sync_project import Mcp, load_endpoint  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--namespace", required=True)
ap.add_argument("--package", default="com.vantiq.accel.notify")
for flag in ("--replies", "--itsm", "--generator", "--user-token"):
    ap.add_argument(flag, action="store_true")
args = ap.parse_args()

NS = args.namespace
PKG = args.package
HUB = PKG + ".Hub"
APPROVAL = PKG + ".Approval"
DECISION = PKG + ".AppDecision"
WAITER = PKG + ".ApprovalWaiter"
PROBE = "com.vantiq.probe.hubtests"
SUITE = "app-approval-tests-" + uuid.uuid4().hex[:8]
OTHER = "00000000-0000-4000-8000-0000000000aa"  # an approver id nobody has
REAL = PKG == "com.vantiq.accel.notify"

url, auth = load_endpoint()
m = Mcp(url, auth)
results = []


def ex(proc, **params):
    return m.call("execute", {"resourceId": f"{HUB}.{proc}", "namespace": NS, "parameters": params})


def ex_err(proc, **params):
    try:
        ex(proc, **params)
        return None
    except RuntimeError as e:
        return str(e)


def sel(resource, qual, props=None, **opts):
    a = {"resource": resource, "namespace": NS, "qual": qual}
    if props:
        a["props"] = props
    if opts:
        a["options"] = opts
    return m.call("select", a)["results"]


def check(case, name, ok, detail=""):
    results.append((case, name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {case} {name}" + (f": {detail}" if detail and not ok else ""))


def ask(approver, question="Approve test change?", **extra):
    params = {"channel": "app", "approver": approver, "question": question, "context": {"suite": SUITE}}
    params.update(extra)
    return ex("requestApproval", **params)


def wait_row(decision_id, seconds=15, forged_at=None):
    """The decision row once the hub has processed it. forged_at is a processedAt the caller wrote into
    the row itself: the hub hasn't processed the row until that value is gone."""
    end = time.time() + seconds
    while time.time() < end:
        rows = sel(DECISION, {"decisionId": decision_id}, ["decisionId", "outcome", "processedAt", "ars_createdBy"])
        if rows and rows[0].get("processedAt") and rows[0]["processedAt"] != forged_at:
            return rows[0]
        time.sleep(0.5)
    rows = sel(DECISION, {"decisionId": decision_id}, ["decisionId", "outcome", "processedAt", "ars_createdBy"])
    return rows[0] if rows else None


def decided_events(approval_id):
    return sel(PROBE + ".DecidedSeen", {"approvalId": approval_id}, ["approvalId", "status", "decidedBy", "channel"])


def setup_probe():
    m.call("upsert", {"resource": "system.types", "namespace": NS, "instance": {
        "name": PROBE + ".DecidedSeen", "role": "standard", "expiresAfter": "1 day",
        "properties": {"approvalId": {"type": "String"}, "status": {"type": "String"}, "decidedBy": {"type": "String"}, "channel": {"type": "String"}}}})
    rule = (f"package {PROBE}\n\nRULE DecidedListen\nWHEN EVENT OCCURS ON \"/services/{HUB}/ApprovalDecided\" AS decided\n\n"
            f"var s = decided.value\nINSERT {PROBE}.DecidedSeen(approvalId: s.approvalId, status: s.status, decidedBy: s.decidedBy, channel: s.channel)\n")
    m.call("upsert", {"resource": "system.rules", "namespace": NS, "instance": {"name": PROBE + ".DecidedListen", "ruleText": rule}})


def teardown():
    mine = sel(APPROVAL, {"context.suite": SUITE}, ["approvalId"])
    ids = [r["approvalId"] for r in mine]
    if ids:
        keys = ["decision:" + r["decisionId"] for r in sel(DECISION, {"approvalId": {"$in": ids}}, ["decisionId"], limit=5000)]
        m.call("delete", {"resource": WAITER, "namespace": NS, "qual": {"approvalId": {"$in": ids + keys}}})
        m.call("delete", {"resource": DECISION, "namespace": NS, "qual": {"approvalId": {"$in": ids}}})
        m.call("delete", {"resource": APPROVAL, "namespace": NS, "qual": {"approvalId": {"$in": ids}}})
        # requestApproval schedules each approval's timeout event; drop the suite's own. Filtered here
        # rather than in the query, so the cleanup doesn't depend on nested-field queries.
        wanted = set(ids)
        timers = [t for t in sel("system.scheduledevents", {"topic": f"/{HUB}/approvalTimeout"}, ["name", "message"], limit=5000)
                  if (t.get("message") or {}).get("approvalId") in wanted]
        for timer in timers:
            m.call("delete", {"resource": "system.scheduledevents", "namespace": NS, "resourceId": timer["name"]})
    for res, rid in (("system.rules", PROBE + ".DecidedListen"), ("system.types", PROBE + ".DecidedSeen")):
        try:
            m.call("delete", {"resource": res, "namespace": NS, "resourceId": rid})
        except RuntimeError:
            pass
    left = len(sel(APPROVAL, {"context.suite": SUITE}, ["approvalId"]))
    print(f"cleanup: {len(ids)} approvals, their decisions, waiters and timeout events deleted; {left} left")


me = m.call("whoami", {})["username"]
print(f"namespace {NS}, package {PKG}, suite marker {SUITE}")
setup_probe()
try:
    # 1. An app request sends nothing.
    a1 = ask(me, target="ignored-for-app")
    check(1, "pending, no delivery", a1["status"] == "pending" and a1.get("deliveryStatus") is None and a1.get("deliveryId") is None)
    check(1, "6-character code", isinstance(a1.get("code"), str) and len(a1["code"]) == 6)
    check(1, "target ignored", a1.get("target") is None)
    check(1, "no delivery log row", not sel(PKG + ".DeliveryLog", {"data.approvalId": a1["approvalId"]}, ["deliveryId"]))

    # 3. Approvers that aren't usernames are refused.
    for bad in ("Jane Doe", "<jane>", "jane@example.com >", "publicExecutor"):
        err = ex_err("requestApproval", channel="app", approver=bad, question="q", context={"suite": SUITE})
        check(3, f"refused approver #{['Jane Doe', '<jane>', 'jane@example.com >', 'publicExecutor'].index(bad) + 1}", err is not None and "invalidRequest" in err)

    # 4. The approver decides.
    d4 = ex("decideApproval", approvalId=a1["approvalId"], decision="approve", comment="looks fine")
    g4 = ex("getApproval", approvalId=a1["approvalId"])
    check(4, "outcome recorded", d4["outcome"] == "recorded", d4["outcome"])
    check(4, "approved by the caller's id", g4["status"] == "approved" and g4["decidedBy"] == me and g4["decision"] == "approve")
    check(4, "sign-in name kept as label", g4.get("decidedByName") is not None)
    check(4, "comment kept", g4.get("comment") == "looks fine")
    last = g4["history"][-1]
    check(4, "history entry", last.get("channel") == "app" and last.get("from") == me and last.get("outcome") == "recorded")
    row4 = wait_row(d4["decisionId"])
    check(4, "decision row", row4 is not None and row4["outcome"] == "recorded" and row4["ars_createdBy"] == me)
    time.sleep(2)
    ev4 = decided_events(a1["approvalId"])
    check(4, "one ApprovalDecided", len(ev4) == 1 and ev4[0]["status"] == "approved" and ev4[0]["channel"] == "app" and ev4[0]["decidedBy"] == me, str(len(ev4)))

    # 5. Someone who isn't the approver.
    a5 = ask(OTHER)
    d5 = ex("decideApproval", approvalId=a5["approvalId"], decision="approve")
    g5 = ex("getApproval", approvalId=a5["approvalId"])
    check(5, "notApprover", d5["outcome"] == "notApprover", d5["outcome"])
    check(5, "still pending", g5["status"] == "pending" and g5.get("decidedBy") is None)
    check(5, "history names the caller", g5["history"][-1].get("from") == me and g5["history"][-1].get("outcome") == "notApprover")

    # 6. A direct insert can't choose its author or its outcome. (A field such as decidedBy isn't even
    # accepted: the type refuses properties it doesn't define.)
    forged_id = "forged-" + uuid.uuid4().hex
    err6 = None
    try:
        m.call("insert", {"resource": DECISION, "namespace": NS, "instance": {
            "decisionId": "x-" + uuid.uuid4().hex, "approvalId": a5["approvalId"], "decision": "approve", "decidedBy": OTHER}})
    except RuntimeError as e:
        err6 = str(e)
    check(6, "unknown identity field refused", err6 is not None and "not.found" in err6)
    m.call("insert", {"resource": DECISION, "namespace": NS, "instance": {
        "decisionId": forged_id, "approvalId": a5["approvalId"], "decision": "approve",
        "ars_createdBy": OTHER, "outcome": "recorded", "processedAt": "2020-01-01T00:00:00.000Z"}})
    row6 = wait_row(forged_id, forged_at="2020-01-01T00:00:00.000Z")
    g6 = ex("getApproval", approvalId=a5["approvalId"])
    check(6, "author is the real inserter", row6 is not None and row6["ars_createdBy"] == me)
    check(6, "forged outcome overwritten", row6 is not None and row6["outcome"] == "notApprover", row6 and row6.get("outcome"))
    check(6, "approval untouched", g6["status"] == "pending")

    # 7. A second decision, and two at once.
    d7 = ex("decideApproval", approvalId=a1["approvalId"], decision="reject")
    check(7, "second decision is duplicate", d7["outcome"] == "duplicate", d7["outcome"])
    a7 = ask(me)
    outcomes = []
    threads = [threading.Thread(target=lambda: outcomes.append(Mcp(url, auth).call("execute", {
        "resourceId": f"{HUB}.decideApproval", "namespace": NS, "parameters": {"approvalId": a7["approvalId"], "decision": "approve"}})["outcome"])) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    time.sleep(2)
    check(7, "concurrent: one recorded, one duplicate", sorted(outcomes) == ["duplicate", "recorded"], str(outcomes))
    check(7, "concurrent: one ApprovalDecided", len(decided_events(a7["approvalId"])) == 1)

    # 8. Late decisions: after a cancel, and past expiresAt with the timeout event lost.
    a8 = ask(me)
    ex("cancelApproval", approvalId=a8["approvalId"], reason="test")
    d8 = ex("decideApproval", approvalId=a8["approvalId"], decision="approve")
    check(8, "after cancel: late", d8["outcome"] == "late", d8["outcome"])
    a8b = ask(me, timeoutSeconds=600)
    past = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - 120))
    m.call("update", {"resource": APPROVAL, "namespace": NS, "qual": {"approvalId": a8b["approvalId"]}, "updates": {"expiresAt": past}})
    d8b = ex("decideApproval", approvalId=a8b["approvalId"], decision="approve")
    g8b = ex("getApproval", approvalId=a8b["approvalId"])
    check(8, "past expiresAt: late", d8b["outcome"] == "late", d8b["outcome"])
    check(8, "past expiresAt: expired now", g8b["status"] == "expired", g8b["status"])

    # 9. Options.
    a9 = ask(me)
    d9 = ex("decideApproval", approvalId=a9["approvalId"], decision="maybe")
    check(9, "not an option: invalidOption", d9["outcome"] == "invalidOption" and ex("getApproval", approvalId=a9["approvalId"])["status"] == "pending", d9["outcome"])
    err9 = ex_err("decideApproval", approvalId=a9["approvalId"], decision="approve now!")
    check(9, "not a word: invalidRequest", err9 is not None and "invalidRequest" in err9)
    a9b = ask(me, options=["go", "stop"])
    d9b = ex("decideApproval", approvalId=a9b["approvalId"], decision="go")
    g9b = ex("getApproval", approvalId=a9b["approvalId"])
    check(9, "custom option: decided", d9b["outcome"] == "recorded" and g9b["status"] == "decided" and g9b["decision"] == "go")
    err9c = ex_err("decideApproval", approvalId="NO-SUCH-APPROVAL", decision="approve")
    check(9, "unknown approval: approvalNotFound", err9c is not None and "approvalNotFound" in err9c)

    # 10. Channels don't mix.
    a10 = ex("requestApproval", channel="email", approver="approver@example.invalid", question="Email test?", context={"suite": SUITE})
    d10 = ex("decideApproval", approvalId=a10["approvalId"], decision="approve")
    check(10, "decideApproval on email approval: wrongChannel", d10["outcome"] == "wrongChannel", d10["outcome"])
    if args.replies:
        a10b = ask(me)
        msg = {"messageId": f"<{uuid.uuid4()}@mail.invalid>", "from": ["approver@example.invalid"], "to": ["hub@test.invalid"],
               "subject": f"Re: Approval needed [APR-{a10b['code']}]", "text": "approve"}
        m.call("execute", {"resourceId": "Test.sendMockSourceEvent", "namespace": NS, "parameters": {"sourceName": PKG + ".EmailChannel", "message": msg}})
        time.sleep(5)
        g10b = ex("getApproval", approvalId=a10b["approvalId"])
        check(10, "email reply naming an app code: wrongChannel", g10b["status"] == "pending" and g10b["history"][-1].get("outcome") == "wrongChannel")

    # 11. The inbox.
    inbox = ex("listMyApprovals")
    ids = {r["approvalId"] for r in inbox}
    check(11, "only the caller's app approvals", all(r["approver"] == me and r["channel"] == "app" for r in inbox))
    check(11, "pending ones listed, others not", a9["approvalId"] in ids and a5["approvalId"] not in ids and a1["approvalId"] not in ids)
    every = {r["approvalId"] for r in ex("listMyApprovals", status="all", limit=200)}
    check(11, "status all includes decided", a1["approvalId"] in every)

    # 12. History is capped at 50.
    a12 = ask(OTHER)
    for _ in range(60):
        ex("decideApproval", approvalId=a12["approvalId"], decision="approve")
    g12 = ex("getApproval", approvalId=a12["approvalId"])
    check(12, "history capped at 50", len(g12["history"]) == 50 and g12["history"][0].get("event") == "requested", str(len(g12["history"])))
    check(12, "dropped entries counted", g12.get("historyDropped") == 11, str(g12.get("historyDropped")))

    # 14. healthCheck.
    hc = ex("healthCheck")
    check(14, "app listed first", hc["approvalChannels"][:1] == ["app"])
    check(14, "app ready, rule active", hc["app"]["ready"] is True and hc["app"]["ruleActive"] is True and hc["app"]["unappliedDecisions"] == 0)
    check(14, "hubVersion 0.3.0", hc["hubVersion"] == "0.3.0")
    # The rule check itself isn't exercised: saving AppDecisionIn with active false leaves it active, and
    # deleting it breaks the whole service's compile, so healthCheck can't run either way (NOTES 0.3.0).

    # 13. The ITSM asset verifies an app approval exactly as it does any other.
    if args.itsm:
        key = "RT-HUB030-" + uuid.uuid4().hex[:8].upper()
        a13 = ask(me, context={"suite": SUITE, "ticketKey": key})
        ex("decideApproval", approvalId=a13["approvalId"], decision="approve")
        request = {"key": key, "title": "Hub 0.3.0 app approval test", "source": "hub-tests"}
        first = m.call("execute", {"resourceId": "com.vantiq.accel.itsm.Tickets.tryRaise", "namespace": NS, "parameters": {"request": request, "approvalId": a13["approvalId"]}})
        check(13, "ticket created", first.get("ok") is True and first["ticket"].get("created") is True, json.dumps(first.get("error")))
        other_key = "RT-HUB030-" + uuid.uuid4().hex[:8].upper()
        reuse = m.call("execute", {"resourceId": "com.vantiq.accel.itsm.Tickets.tryRaise", "namespace": NS, "parameters": {"request": dict(request, key=other_key), "approvalId": a13["approvalId"]}})
        check(13, "approval refused for another key", reuse.get("ok") is False and reuse["error"].get("name") == "approvalInvalid")
        for res in ("com.vantiq.accel.itsm.Ticket", "com.vantiq.accel.itsm.ApprovalUse", "com.vantiq.accel.itsm.MockTicket"):
            m.call("delete", {"resource": res, "namespace": NS, "qual": {"key": {"$in": [key, other_key]}}})

    # 15. The generator writes IMAP port 993 with TLS.
    if args.generator:
        overlays = sel("system.resourceconfigs", {"name": "com.vantiq.accel.notify.Hub"})
        imap = None
        for o in overlays:
            for ref, cfg in (o.get("resourceConfigurations") or {}).items():
                if ref.endswith("EmailChannel"):
                    imap = (cfg.get("config") or {}).get("imap")
        if imap is None:
            print("[SKIP] 15 imapHost isn't set in this install, so there is no imap block to check")
        else:
            check(15, "imap port 993 with TLS", imap.get("port") == 993 and imap.get("ssl") is True)

    # 16. The User-profile token: the operator's path, and what it may not do.
    if args.user_token:
        token_file = pathlib.Path(os.environ["USERPROFILE"]) / ".vantiq" / f"user-profile.{NS}.token.json"
        if not token_file.exists():
            print(f"[SKIP] 16 no token file for {NS} in %USERPROFILE%\\.vantiq")
        else:
            token = json.loads(token_file.read_text(encoding="utf-8"))["token"]
            base = url.split("/mcp/")[0] + "/api/v1/resources"

            def rest(method, path, body=None):
                req = urllib.request.Request(base + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                             headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
                try:
                    with urllib.request.urlopen(req, timeout=60) as r:
                        raw = r.read()
                        return r.status, (json.loads(raw) if raw else None)
                except urllib.error.HTTPError as e:
                    return e.code, None

            st, who = rest("POST", f"/procedures/{HUB}.whoAmI", {})
            check(16, "whoAmI works", st == 200 and who and who.get("username") == me, str(st))
            a16 = ask(me)
            st, d16 = rest("POST", f"/procedures/{HUB}.decideApproval", {"approvalId": a16["approvalId"], "decision": "approve"})
            check(16, "decideApproval works (P2, P3)", st == 200 and d16 and d16["outcome"] in ("recorded", "submitted"), str(st))
            if st == 200 and d16:
                print(f"[INFO] 16 P6, io.vantiq.Callback for a User-profile caller: {'yes' if d16['outcome'] == 'recorded' else 'no (returned submitted)'}")
                time.sleep(3)
                check(16, "decision recorded", ex("getApproval", approvalId=a16["approvalId"])["status"] == "approved")
            st, inbox16 = rest("POST", f"/procedures/{HUB}.listMyApprovals", {})
            check(16, "listMyApprovals works", st == 200, str(st))
            a16b = ask(OTHER)
            st, ins = rest("POST", f"/custom/{DECISION}", {"decisionId": "u-" + uuid.uuid4().hex, "approvalId": a16b["approvalId"], "decision": "approve"})
            check(16, "direct insert allowed", st == 200, str(st))
            row = sel(DECISION, {"approvalId": a16b["approvalId"]}, ["_id", "decisionId"])
            if row:
                st_u, _ = rest("PUT", f"/custom/{DECISION}/{row[0]['_id']}", {"outcome": "recorded"})
                st_d, _ = rest("DELETE", f"/custom/{DECISION}/{row[0]['_id']}")
                check(16, "decision update refused", st_u >= 400, str(st_u))
                check(16, "decision delete refused", st_d >= 400, str(st_d))
            appr = sel(APPROVAL, {"approvalId": a16b["approvalId"]}, ["_id"])
            st_a, _ = rest("PUT", f"/custom/{APPROVAL}/{appr[0]['_id']}", {"status": "approved"})
            check(16, "approval update refused", st_a >= 400, str(st_a))
            st_r, _ = rest("POST", f"/procedures/{HUB}.requestApproval", {"channel": "app", "approver": OTHER, "question": "User-profile request", "context": {"suite": SUITE}})
            print(f"[INFO] 16 requestApproval as a User-profile caller: HTTP {st_r}")
            # Finding 11: askApprover creates the approval in the hub's rule, not as the caller.
            box = {}

            def ask_as_user():
                box["status"], box["body"] = rest("POST", f"/procedures/{HUB}.askApprover", {"channel": "app", "approver": OTHER, "question": "Finding 11 probe", "context": {"suite": SUITE}, "timeoutSeconds": 60})
            t = threading.Thread(target=ask_as_user)
            t.start()
            time.sleep(5)
            made = sel(APPROVAL, {"context.suite": SUITE, "question": "Finding 11 probe"}, ["approvalId"])
            for r in made:
                ex("cancelApproval", approvalId=r["approvalId"], reason="test")
            t.join(timeout=90)
            print(f"[INFO] 16 finding 11, askApprover as a User-profile caller: HTTP {box.get('status')}, approval created: {'yes' if made else 'no'}")
finally:
    teardown()

passed = sum(1 for r in results if r[2])
print(f"{passed}/{len(results)} checks passed")
sys.exit(0 if passed == len(results) else 1)
