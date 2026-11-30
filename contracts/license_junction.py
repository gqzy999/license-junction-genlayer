# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
import json

REGISTRY = "https://spdx.org/licenses/licenses.json"


def require(ok, error):
    if not ok:
        raise gl.vm.UserError(error)


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def identifier(value):
    return isinstance(value, str) and 0 < len(value) <= 64 and all(
        ch in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_"
        for ch in value
    )


def registry_facts(payload, requested):
    known = {row["licenseId"]: row for row in payload["licenses"]}
    facts = {}
    for name in sorted(requested):
        row = known.get(name)
        facts[name] = ("UNKNOWN" if row is None else
                       "DEPRECATED" if row["isDeprecatedLicenseId"] else "CURRENT")
    return facts


def decide(manifest, allowed, facts):
    chosen, blocked = {}, {}
    for component, alternatives in sorted(manifest.items()):
        passing = [name for name in alternatives
                   if facts[name] == "CURRENT" and name in allowed]
        if passing:
            chosen[component] = passing[0]
        else:
            blocked[component] = {
                name: "POLICY_DENIED" if facts[name] == "CURRENT" else facts[name]
                for name in alternatives
            }
    return {"state": "BLOCKED" if blocked else "CLEARED",
            "selected": chosen, "blockers": blocked, "facts": facts}


class LicenseJunction(gl.Contract):
    owner: Address
    policy: str
    releases: TreeMap[str, str]

    def __init__(self, allowed_json: str):
        allowed = json.loads(allowed_json)
        require(isinstance(allowed, list) and 1 <= len(allowed) <= 24
                and all(identifier(name) for name in allowed), "INVALID_POLICY")
        self.owner = gl.message.sender_address
        self.policy = packed(sorted(set(allowed)))
        self.releases = TreeMap[str, str]()

    @gl.public.write
    def open_release(self, key: str, manifest_json: str) -> None:
        require(gl.message.sender_address == self.owner, "OWNER_REQUIRED")
        require(identifier(key) and key not in self.releases, "INVALID_OR_DUPLICATE_RELEASE")
        require(len(manifest_json) <= 4096, "MANIFEST_TOO_LARGE")
        manifest = json.loads(manifest_json)
        require(isinstance(manifest, dict) and 1 <= len(manifest) <= 12, "INVALID_MANIFEST")
        for component, options in manifest.items():
            require(identifier(component) and isinstance(options, list) and 1 <= len(options) <= 4
                    and all(identifier(name) for name in options)
                    and len(set(options)) == len(options), "INVALID_COMPONENT")
        self.releases[key] = packed({"state": "OPEN", "manifest": manifest})

    @gl.public.write
    def assess(self, key: str) -> None:
        require(gl.message.sender_address == self.owner, "OWNER_REQUIRED")
        release = json.loads(self.releases.get(key, "{}"))
        require(release.get("state") == "OPEN", "RELEASE_NOT_OPEN")
        manifest = release["manifest"]
        requested = {name for options in manifest.values() for name in options}

        def observe():
            response = gl.nondet.web.get(REGISTRY)
            require(response.status == 200, "REGISTRY_UNAVAILABLE")
            return packed(registry_facts(json.loads(response.body), requested))

        def validate(leader):
            try:
                return isinstance(leader, gl.vm.Return) and leader.calldata == observe()
            except Exception:
                return False

        facts = json.loads(gl.vm.run_nondet_unsafe(observe, validate))
        release.update(decide(manifest, json.loads(self.policy), facts))
        self.releases[key] = packed(release)

    @gl.public.view
    def get_release(self, key: str) -> str:
        return self.releases.get(key, "")
