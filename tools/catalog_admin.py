"""Day-to-day administration of the accelerator catalog, for its owner.

Usage:
    python -I tools/catalog_admin.py [--target dev] entries
    python -I tools/catalog_admin.py [--target dev] members
    python -I tools/catalog_admin.py [--target dev] permissions [--apply]
    python -I tools/catalog_admin.py [--target dev] join-token <label>
    python -I tools/catalog_admin.py [--target dev] tokens
    python -I tools/catalog_admin.py [--target dev] revoke <token name>

entries      what is published, with each entry's catalog version.
members      the namespaces connected to the catalog, and any permissions set for one of them.
permissions  shows the catalog's permissions next to the ones this program wants: members may install and
             subscribe, and only the author namespace may publish or remove. --apply sets them.
join-token   creates a token a new member uses once, in Broker.connect, and prints it with the command to
             run. Run this yourself, in a terminal: it refuses to print a token anywhere else. Send the token
             privately and revoke it as soon as the member has connected.
tokens       the join tokens that still exist, by name, without their values.
revoke       deletes a join token. Members that have already connected keep working.

The connection's own token is read from the MCP configuration and is never printed.
"""
import argparse
import datetime
import json
import pathlib
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from sync_project import Mcp, load_endpoint, target  # noqa: E402

PREFIX = "join-"
MEMBER_DEFAULTS = {
    "service": {"publish": False, "subscribe": True, "createEntry": False, "removeEntry": False},
    "event": {"publish": False, "subscribe": True, "createEntry": False, "removeEntry": False},
    "assembly": {"publish": False, "install": True, "createEntry": False, "removeEntry": False},
    "semanticindex": {"publish": False, "subscribe": True, "createEntry": False, "removeEntry": False},
}
AUTHOR_RIGHTS = {"assembly": {"publish": True, "install": True, "createEntry": True, "removeEntry": True}}


def select(mcp, ns, resource, qual=None, props=None):
    args = {"resource": resource, "namespace": ns}
    if qual:
        args["qual"] = qual
    if props:
        args["props"] = props
    return mcp.call("select", args)["results"]


def entries(mcp, tgt, _args):
    rows = select(mcp, tgt["catalog"], "ArsCatalogEntry", {"type": "assembly"}, ["name", "version", "description"])
    for r in sorted(rows, key=lambda r: r["name"]):
        r = r.get("content", r)
        print(f"{r['name']:45} catalog version {r.get('version')}  {(r.get('description') or '')[:70]}")
    print(f"{len(rows)} assemblies in {tgt['catalog']} on {tgt['server']}")


def members(mcp, tgt, _args):
    rows = select(mcp, tgt["catalog"], "system.catalogmembers")
    for r in sorted(rows, key=lambda r: r["name"]):
        role = "host" if r["name"] == tgt["catalog"] else ("author" if r["name"] == tgt["author"] else "member")
        print(f"{r['name']:40} {role:7} permissions: {json.dumps(r.get('catalogPermissions')) if r.get('catalogPermissions') else 'catalog defaults'}")
    print(f"{len(rows)} namespaces, the host included")


def permissions(mcp, tgt, args):
    host = select(mcp, tgt["catalog"], "system.catalogs", {"name": tgt["catalog"]})[0]
    author = select(mcp, tgt["catalog"], "system.catalogmembers", {"name": tgt["author"]})
    print("catalog defaults now:   ", json.dumps(host.get("catalogPermissions"), sort_keys=True))
    print("catalog defaults wanted:", json.dumps(MEMBER_DEFAULTS, sort_keys=True))
    print("author now:   ", json.dumps(author[0].get("catalogPermissions"), sort_keys=True) if author else "not a member")
    print("author wanted:", json.dumps(AUTHOR_RIGHTS, sort_keys=True))
    if not args.apply:
        return
    if not author:
        sys.exit(f"{tgt['author']} isn't connected to the catalog: connect it before restricting the defaults")
    # The author's own rights go in first, so it is never locked out between the two writes.
    mcp.call("update", {"resource": "system.catalogmembers", "namespace": tgt["catalog"],
                        "resourceId": tgt["author"], "updates": {"catalogPermissions": AUTHOR_RIGHTS}})
    mcp.call("update", {"resource": "system.catalogs", "namespace": tgt["catalog"],
                        "resourceId": tgt["catalog"], "updates": {"catalogPermissions": MEMBER_DEFAULTS}})
    print("applied. Existing publishes and installs keep working; the change governs new ones.")


def join_tokens(mcp, tgt):
    return [t for t in select(mcp, tgt["catalog"], "system.tokens", None, ["_id", "name", "expiresAt", "ars_createdAt"])
            if (t.get("name") or "").startswith(PREFIX)]


def join_token(mcp, tgt, args):
    if not sys.stdout.isatty():
        sys.exit("join-token prints a secret, so it only runs in a terminal. Run it yourself.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{2,40}", args.label):
        sys.exit("the label is letters, digits, - and _ (for example the member's company name)")
    name = f"{PREFIX}{args.label}-{datetime.date.today().isoformat()}"
    host = tgt["catalog"]
    tok = mcp.call("insert", {"resource": "system.tokens", "namespace": host,
                              "instance": {"name": name, "groups": [f"{host}.user", f"{host}.brokerMember__system"]}})
    print(f"Token {name}, for one connection. Send these two lines privately:\n")
    print(f"  In your namespace on {tgt['server']}, run the procedure:")
    print(f"  Broker.connect(\"{tok['accessToken']}\", \"{tgt['server']}\", false)\n")
    print(f"The server keeps this token for about 30 days whatever expiry is asked for. Once they have connected, run:")
    print(f"  python -I tools/catalog_admin.py --target {tgt['name']} revoke {name}")


def tokens(mcp, tgt, _args):
    rows = join_tokens(mcp, tgt)
    for t in rows:
        expires = t.get("expiresAt")
        if isinstance(expires, (int, float)):
            expires = datetime.datetime.fromtimestamp(expires, datetime.timezone.utc).date().isoformat()
        print(f"{t['name']:50} created {str(t.get('ars_createdAt'))[:10]}  expires {expires}")
    print(f"{len(rows)} join tokens outstanding")


def revoke(mcp, tgt, args):
    rows = [t for t in join_tokens(mcp, tgt) if t["name"] == args.name]
    if not rows:
        sys.exit(f"no join token named {args.name}")
    for t in rows:
        mcp.call("delete", {"resource": "system.tokens", "namespace": tgt["catalog"], "qual": {"_id": t["_id"]}})
    print(f"revoked {args.name}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--target", default=None, help="a name from tools/targets.json")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("entries")
    sub.add_parser("members")
    p = sub.add_parser("permissions")
    p.add_argument("--apply", action="store_true")
    p = sub.add_parser("join-token")
    p.add_argument("label")
    sub.add_parser("tokens")
    p = sub.add_parser("revoke")
    p.add_argument("name")
    args = ap.parse_args()

    tgt = target(args.target)
    mcp = Mcp(*load_endpoint(args.target))
    {"entries": entries, "members": members, "permissions": permissions, "join-token": join_token,
     "tokens": tokens, "revoke": revoke}[args.command](mcp, tgt, args)


if __name__ == "__main__":
    main()
