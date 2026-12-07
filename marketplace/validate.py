#!/usr/bin/env python3
"""Validate this local marketplace's paths and host identity, without installing it.

This is a package consistency check, not a replacement for host schema validation
or behavioral skill tests. Uses Python 3.11+ standard library only.
"""

import argparse
import json
from pathlib import Path
import tomllib


def validate(root: Path) -> list[str]:
    root = root.resolve()
    errors = []

    def read_json(path):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(value, dict):
                raise ValueError("expected an object")
            return value
        except (OSError, ValueError) as exc:
            errors.append(f"JSON {path}: {exc}")
            return {}

    def local_path(base, relative):
        if not isinstance(relative, str) or not relative.startswith("./"):
            errors.append(f"local path must start with './': {relative!r}")
            return None
        candidate = Path(relative)
        resolved = (base / candidate).resolve()
        if candidate.is_absolute() or ".." in candidate.parts or not resolved.is_relative_to(base):
            errors.append(f"local path leaves or traverses package root: {relative!r}")
            return None
        return resolved

    codex = read_json(root / ".agents/plugins/marketplace.json")
    claude = read_json(root / ".claude-plugin/marketplace.json")
    if not codex.get("name") or codex.get("name") != claude.get("name"):
        errors.append("catalog names must match")
    if not isinstance(claude.get("owner"), dict) or not claude["owner"].get("name"):
        errors.append("Claude catalog needs owner.name")

    def entries(catalog):
        values = catalog.get("plugins")
        if not isinstance(values, list) or not values:
            errors.append("catalog needs a nonempty plugins array")
            return {}
        result = {}
        for entry in values:
            if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
                errors.append("catalog entry needs a name")
                continue
            if entry["name"] in result:
                errors.append(f"duplicate catalog name: {entry['name']}")
            result[entry["name"]] = entry
        return result

    codex_entries, claude_entries = entries(codex), entries(claude)
    if codex_entries.keys() != claude_entries.keys():
        errors.append("catalog plugin names differ")

    for name, entry in codex_entries.items():
        source = entry.get("source", {})
        if not isinstance(source, dict) or source.get("source") != "local":
            errors.append(f"{name}: expected a local Codex source")
            continue
        relative = source.get("path")
        if relative != claude_entries.get(name, {}).get("source"):
            errors.append(f"{name}: catalog source paths differ")
        policy = entry.get("policy", {})
        if not isinstance(policy, dict) or not all(policy.get(k) for k in ("installation", "authentication")):
            errors.append(f"{name}: missing installation/authentication policy")
        if not entry.get("category"):
            errors.append(f"{name}: missing category")
        plugin = local_path(root, relative)
        if plugin is None:
            continue
        portable = read_json(plugin / "plugin.json")
        compatible = read_json(plugin / ".claude-plugin/plugin.json")
        if portable.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
            errors.append(f"{name}: missing portable schema")
        for key in ("name", "version", "description"):
            if not portable.get(key) or portable.get(key) != compatible.get(key):
                errors.append(f"{name}: identity mismatch for {key}")
        if portable.get("name") != name:
            errors.append(f"{name}: identity differs from catalog")
        skills = list((plugin / "skills").glob("*/SKILL.md"))
        if not skills:
            errors.append(f"{name}: no skills found")
        for relative_agent in compatible.get("agents", []):
            agent_path = local_path(plugin, relative_agent)
            if agent_path and not agent_path.is_file():
                errors.append(f"{name}: missing declared agent {relative_agent}")
        for path in (plugin / "agents/codex").glob("*.toml"):
            try:
                agent = tomllib.loads(path.read_text(encoding="utf-8"))
                for key in ("name", "description", "developer_instructions"):
                    if not isinstance(agent.get(key), str) or not agent[key].strip():
                        errors.append(f"{path}: missing {key}")
                if not (plugin / "agents" / f"{path.stem}.md").is_file():
                    errors.append(f"{path}: missing Claude counterpart")
            except (OSError, ValueError) as exc:
                errors.append(f"TOML {path}: {exc}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    errors = validate(args.root)
    for error in errors:
        print(error)
    if errors:
        return 1
    print("Marketplace paths, manifests and agent profiles are consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
