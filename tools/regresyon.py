#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rontgen -- regression set: the structure measurement against real repositories.

The self-tests feed each reader input written for it. That is how a reader
came to drop 443 of 738 imports on a real release while every self-test stayed
green: nobody had written a fixture in a form nobody knew about. This tool
measures real code and compares numbers that were checked by hand once.

    python tools/regresyon.py          # this repository only: no network, runs in CI
    python tools/regresyon.py --ag     # also the pinned public repositories (clones them; minutes)

Two kinds of entry in tools/regresyon.json:

  kendi   this repository. Its numbers move with every commit, so the checks
          are invariants: no unresolved Python import, no import-reading gap,
          no module cycle, at least so many resolved imports.
  ag      a public repository at a pinned commit, sparse. The numbers are
          exact: a change in any of them is either a reader bug or a
          deliberate change that must be re-checked and re-pinned by hand.

A cloned repository is data: it is read by the measurement (run with -I),
never built or executed, and deleted afterwards.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YAPI = os.path.join(ROOT, "skill", "rontgen", "scripts", "yapi.py")
OPS = {"==": lambda a, b: a == b, ">=": lambda a, b: a is not None and a >= b, "<=": lambda a, b: a is not None and a <= b}


def dig(data, path: str):
    for key in path.split("."):
        if isinstance(data, list):
            data = data[int(key)] if key.isdigit() and int(key) < len(data) else None
        else:
            data = data.get(key) if isinstance(data, dict) else None
        if data is None:
            return None
    return data


def measure(repo: str, config: dict, cones=()) -> dict:
    with tempfile.TemporaryDirectory() as out:
        cfg = os.path.join(out, "rontgen.config.json")
        with io.open(cfg, "w", encoding="utf-8") as f:
            json.dump(config or {}, f)
        cmd = [sys.executable, "-I", YAPI, "--repo", repo, "--out", out, "--config", cfg]
        for c in cones:
            cmd += ["--koni", c]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise RuntimeError((r.stdout + r.stderr)[-400:])
        with io.open(os.path.join(out, "yapi.json"), encoding="utf-8") as f:
            return json.load(f)


def check(name: str, result: dict, expect: list) -> int:
    bad = 0
    for path, op, want in expect:
        got = dig(result, path)
        good = OPS[op](got, want)
        bad += not good
        print(f"{'ok  ' if good else 'FAIL'} {name}: {path} {op} {json.dumps(want)}" + ("" if good else f"   (olculen: {json.dumps(got)})"))
    return bad


def clone(entry: dict, dst: str) -> None:
    def git(*args, cwd=None):
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise RuntimeError(f"git {args[0]}: {r.stderr.strip()[-300:]}")
    git("clone", "--quiet", "--filter=blob:none", "--no-checkout", entry["url"], dst)
    git("sparse-checkout", "set", "--no-cone", *entry["sparse"], cwd=dst)
    git("checkout", "--quiet", entry["commit"], cwd=dst)


def main() -> int:
    for st in (sys.stdout, sys.stderr):
        try:
            st.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    with io.open(os.path.join(ROOT, "tools", "regresyon.json"), encoding="utf-8") as f:
        spec = json.load(f)
    bad = check("kendi deposu", measure(ROOT, spec["kendi"].get("config")), spec["kendi"]["expect"])
    if "--ag" in sys.argv:
        for entry in spec["ag"]:
            with tempfile.TemporaryDirectory() as d:
                try:
                    clone(entry, os.path.join(d, "r"))
                    result = measure(os.path.join(d, "r", entry.get("dir", "")), entry.get("config"), entry.get("cones", ()))
                except RuntimeError as e:
                    print(f"olculmedi {entry['name']}: {e}"); bad += 1
                    continue
                bad += check(entry["name"], result, entry["expect"])
    else:
        print(f"atlandi: agdaki {len(spec['ag'])} depo (--ag ile calisir)")
    print("regresyon yesil" if not bad else f"regresyon KIRMIZI: {bad} beklenti tutmadi")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
