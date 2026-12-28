#!/usr/bin/env python3
"""Check every jar's own mods.toml against the rest of the pack.

Modrinth dependency metadata can be wrong (IDAS 1.14.0 listed no deps but
needed Quark at load time). The jar's META-INF/neoforge.mods.toml is what
NeoForge actually enforces, so export_packwiz.py calls check() after locking.

Results are cached in packs/<name>/modids.json: per slug, the locked jar
filename, its size in bytes (validate.py's size cap reads it), the mod ids it
provides (including jar-in-jar libraries), and the mod ids it requires or declares incompatible,
plus the NeoForge ranges it needs. Only jars whose filename
changed since the cache was written are downloaded, so a normal run fetches
just the new and bumped mods. Commit modids.json with the packwiz output.
"""
import io, json, re, tomllib, zipfile

IGNORE = {"minecraft", "neoforge", "forge", "java", "fml", "javafml", "lowcodefml"}


def _parse_toml(text):
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        # some mods ship slightly invalid TOML (duplicate keys etc.); fall back to a regex scan
        return None


_QUALIFIER = re.compile(r"(alpha|beta|milestone|rc|cr|pre|snapshot)[.]?(\d*)(?:[.+].*)?$")
_QUALIFIER_RANK = {"alpha": 0, "beta": 1, "milestone": 2, "rc": 3, "cr": 3, "pre": 3, "snapshot": 4}
_RELEASE = {"final", "ga", "release"}


def _vkey(v):
    # Maven compares each hyphen-separated part on its own: "1.21.1-3.9.6" >= "1.21-3.2.3" because
    # 1.21.1 > 1.21, whatever follows. Flattening both into one list compared 1 with 3 (2026-12-16).
    # A part that starts with a pre-release qualifier ("beta", "rc1", "beta.3+mc1.21.1") sorts below the end of
    # the version, so 1.0-beta < 1.0; "final", "ga" and "release" equal it; any other part ("1", "b45", a build
    # tag) sorts above it, so 1.0-1 > 1.0. The (0,) end marker does that (2026-12-18). Single letters (a, b, m)
    # are not qualifiers here: in mod versions "b45" is a build number.
    key = []
    for part in v.split("-"):
        low = part.lower()
        if not part or low in _RELEASE:
            continue
        if q := _QUALIFIER.match(low):
            key.append((-1, _QUALIFIER_RANK[q[1]], int(q[2] or 0)))
        else:
            key.append((1, [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"[.+_]", part) if x]))
    return key + [(0,)]


def in_range(version, spec):
    """True if version is inside a Maven version range ("[1.2,2)", "(,1.0]", "1.0" = at least 1.0).
    None if either side can't be read."""
    if not version or not spec or "$" in version:
        return None
    spec = spec.strip()
    if spec in ("*", "", "[*,)"):  # "[*,)": Distant Horizons on NeoForge
        return True
    if spec[0] not in "[(" and not spec[0].isdigit():
        return None  # not a Maven range (">=6.0.4 <7"); NeoForge's own parse is unknown here
    if spec[0] not in "[(":
        return _vkey(version) >= _vkey(spec)
    v = _vkey(version)
    for lo_b, lo, hi, hi_b in re.findall(r"([\[(])\s*([^,\])]*?)\s*(?:,\s*([^\])]*?)\s*)?([\])])", spec):
        if hi == "" and "," not in spec[spec.find(lo_b):]:
            hi = lo  # exact version "[1.0]"
        ok = True
        if lo:
            ok &= v >= _vkey(lo) if lo_b == "[" else v > _vkey(lo)
        if hi:
            ok &= v <= _vkey(hi) if hi_b == "]" else v < _vkey(hi)
        if ok:
            return True
    return False


def _manifest_version(z):
    try:
        m = re.search(r"^Implementation-Version:\s*(\S+)", z.read("META-INF/MANIFEST.MF").decode("utf-8", "replace"), re.M)
        return m[1] if m else None
    except KeyError:
        return None


def _scan_jar(data, depth=0):
    """(provides {id: version}, requires {id: side}, incompatible {id: range}, ranges {id: range},
    platform {id: range}) for one jar, recursing into jar-in-jar. ranges holds the versionRange of each
    required dependency; platform those on NeoForge, per mod id, since every embedded jar has its own. (Minecraft
    ranges are not kept: 17 mods that load fine on 1.21.1 declare "[1.21,1.21.1)".)"""
    provides, requires, incompatible, ranges, platform = {}, {}, {}, {}, {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = set(z.namelist())
        for meta in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
            if meta in names:
                text = z.read(meta).decode("utf-8", "replace")
                t = _parse_toml(text)
                if t is not None:
                    if not depth and not t.get("modLoader"):
                        # NeoForge: "is not a valid mod file ... Missing ModLoader" (2026-12-28: Structory Towers 1.0.17)
                        raise ValueError(f"{meta} has no modLoader line, so NeoForge refuses to start; pin an older build")
                    for m in t.get("mods", []):
                        if m.get("modId"):
                            ver = str(m.get("version", ""))
                            if "$" in ver:
                                ver = _manifest_version(z) or ver
                            provides[m["modId"]] = ver
                    for owner, deps in (t.get("dependencies") or {}).items():
                        for d in deps if isinstance(deps, list) else []:
                            mid = d.get("modId")
                            kind = str(d.get("type", "")).lower()
                            if not kind:  # old Forge style
                                kind = "required" if d.get("mandatory") else "optional"
                            if mid == "neoforge" and kind == "required" and d.get("versionRange"):
                                platform[owner] = str(d["versionRange"])
                            if not mid or mid in IGNORE:
                                continue
                            if kind == "required":
                                requires[mid] = str(d.get("side", "BOTH")).upper()
                                if d.get("versionRange"):
                                    ranges[mid] = str(d["versionRange"])
                            elif kind == "incompatible":
                                incompatible[mid] = str(d.get("versionRange", "*"))
                else:
                    provides.update(dict.fromkeys(re.findall(r'^\s*modId\s*=\s*"([^"]+)"', text, re.M), ""))
                break
        if "META-INF/jarjar/metadata.json" in names and depth < 3:
            try:
                jj = json.loads(z.read("META-INF/jarjar/metadata.json"))
            except ValueError:
                jj = {}
            for j in jj.get("jars", []):
                p = j.get("path")
                if p in names:
                    pv, rq, ic, rg, pf = _scan_jar(z.read(p), depth + 1)
                    for k, v in pv.items():
                        provides.setdefault(k, v)
                    for k, v in rq.items():
                        requires.setdefault(k, v)
                    for k, v in ic.items():
                        incompatible.setdefault(k, v)
                    for k, v in rg.items():
                        ranges.setdefault(k, v)
                    for k, v in pf.items():
                        platform.setdefault(k, v)
    for p in provides:
        requires.pop(p, None)  # self-references between a mod and its own embedded parts
        ranges.pop(p, None)
    return provides, requires, incompatible, ranges, platform


def jar_url(meta, mod):
    if meta.get("url"):
        return meta["url"]
    fid = int(re.search(r"file-id = (\d+)", meta["update"])[1])
    import urllib.parse
    return f"https://edge.forgecdn.net/files/{fid // 1000}/{fid % 1000}/{urllib.parse.quote(meta['filename'])}"


def check(pack_dir, pack, lock, get):
    """Update modids.json for changed jars; return a list of error strings."""
    cache_path = pack_dir / "modids.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    mods = {m["slug"]: m for m in pack["mods"]}
    errors, fetched = [], 0
    for slug, meta in lock.items():
        c = cache.get(slug)
        if c and c.get("filename") == meta["filename"] and isinstance(c.get("platform"), dict) and "size" in c:
            continue
        try:
            local = [f for f in pack_dir.parent.parent.glob(f"build/*/mods/{meta['filename']}")]
            data = local[0].read_bytes() if local else get(jar_url(meta, mods[slug]), raw=True)
            pv, rq, ic, rg, pf = _scan_jar(data)
        except Exception as e:
            errors.append(f"{slug}: could not read jar for the mods.toml check ({e})")
            continue
        fetched += 1
        cache[slug] = {"filename": meta["filename"], "provides": dict(sorted(pv.items())),
                       "requires": dict(sorted(rq.items())), "incompatible": dict(sorted(ic.items())),
                       "ranges": dict(sorted(rg.items())),
                       "platform": dict(sorted(pf.items())), "size": len(data)}
    for slug in list(cache):
        if slug not in lock:
            del cache[slug]
    cache_path.write_text(json.dumps(dict(sorted(cache.items())), indent=1) + "\n")

    provided, versions = {}, {}
    for slug, c in sorted(cache.items()):
        for p, ver in c["provides"].items():
            # several jars can bundle one library; NeoForge loads the highest version
            if p not in versions or (ver and "$" not in ver and _vkey(ver) > _vkey(versions[p] or "0")):
                provided[p], versions[p] = slug, ver
    for slug, c in sorted(cache.items()):
        side = mods[slug]["side"]
        for dep, dside in c["requires"].items():
            if dep in provided:
                continue
            if side == "client" or dside == "CLIENT":
                print(f"WARN {slug}: client-side dependency {dep} (from mods.toml) is not in the pack")
                continue
            errors.append(f"{slug}: mods.toml requires mod id {dep!r}, which no jar in the pack provides")
        # NeoForge itself too old or too new (2026-12-25: Create Deco 2.2.0 needs 21.1.268, the pack pins 21.1.265)
        for owner, rng in c.get("platform", {}).items():
            if owner in versions and c["provides"].get(owner) != versions[owner]:
                continue  # an embedded library that another jar brings in a newer version; this copy never loads
            if in_range(pack.get("loader_version"), rng) is False:
                errors.append(f"{slug}: mods.toml requires NeoForge {rng}, but the pack pins {pack['loader_version']}; "
                              "pin an older build or bump loader_version")
        # a required dependency that is present but outside the declared range (2026-12-10: Sodium Extra
        # 0.9.6 needs Sodium 0.8.14+, the pack pinned 0.8.13, and the client refused to load)
        for dep, rng in c.get("ranges", {}).items():
            if dep not in provided or provided[dep] == slug or dep in IGNORE:
                continue
            hit = in_range(versions[dep], rng)
            bounds = re.findall(r"[\d][\w.+-]*", rng)
            if hit is False and any(x.startswith(versions[dep] + ".") for x in bounds):
                hit = None  # the jar reports a shorter version than the bound ("10.7.19" vs "10.7.19.85")
            if hit is False:
                errors.append(f"{slug}: mods.toml requires {dep!r} {rng}, but the pack has {provided[dep]} {versions[dep]}")
            elif hit is None:
                print(f"WARN {slug}: requires {dep!r} {rng}; could not read {provided[dep]}'s version {versions[dep]!r}")
        for bad, rng in c["incompatible"].items():
            if bad not in provided or provided[bad] == slug:
                continue
            hit = in_range(versions[bad], rng)
            if hit:
                errors.append(f"{slug}: mods.toml declares {bad!r} {rng} ({provided[bad]} {versions[bad]}) incompatible")
            elif hit is None:
                print(f"WARN {slug}: declares {bad!r} {rng} incompatible; could not read {provided[bad]}'s version {versions[bad]!r}")
    print(f"mods.toml check: {fetched} jar(s) read, {len(cache)} cached")
    return errors
