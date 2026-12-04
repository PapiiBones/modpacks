#!/usr/bin/env python3
"""Check every jar's own mods.toml against the rest of the pack.

Modrinth dependency metadata can be wrong (IDAS 1.14.0 listed no deps but
needed Quark at load time). The jar's META-INF/neoforge.mods.toml is what
NeoForge actually enforces, so export_packwiz.py calls check() after locking.

Results are cached in packs/<name>/modids.json: per slug, the locked jar
filename, the mod ids it provides (including jar-in-jar libraries), and the
mod ids it requires or declares incompatible. Only jars whose filename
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


def _vkey(v):
    return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"[.\-+_]", v) if x]


def in_range(version, spec):
    """True if version is inside a Maven version range ("[1.2,2)", "(,1.0]", "1.0" = at least 1.0).
    None if either side can't be read."""
    if not version or not spec or "$" in version:
        return None
    spec = spec.strip()
    if spec in ("*", ""):
        return True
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
    """(provides {id: version}, requires {id: side}, incompatible {id: range}) for one jar, recursing into jar-in-jar."""
    provides, requires, incompatible = {}, {}, {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = set(z.namelist())
        for meta in ("META-INF/neoforge.mods.toml", "META-INF/mods.toml"):
            if meta in names:
                text = z.read(meta).decode("utf-8", "replace")
                t = _parse_toml(text)
                if t is not None:
                    for m in t.get("mods", []):
                        if m.get("modId"):
                            ver = str(m.get("version", ""))
                            if "$" in ver:
                                ver = _manifest_version(z) or ver
                            provides[m["modId"]] = ver
                    for owner, deps in (t.get("dependencies") or {}).items():
                        for d in deps if isinstance(deps, list) else []:
                            mid = d.get("modId")
                            if not mid or mid in IGNORE:
                                continue
                            kind = str(d.get("type", "")).lower()
                            if not kind:  # old Forge style
                                kind = "required" if d.get("mandatory") else "optional"
                            if kind == "required":
                                requires[mid] = str(d.get("side", "BOTH")).upper()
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
                    pv, rq, ic = _scan_jar(z.read(p), depth + 1)
                    for k, v in pv.items():
                        provides.setdefault(k, v)
                    for k, v in rq.items():
                        requires.setdefault(k, v)
                    for k, v in ic.items():
                        incompatible.setdefault(k, v)
    for p in provides:
        requires.pop(p, None)  # self-references between a mod and its own embedded parts
    return provides, requires, incompatible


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
        if c and c.get("filename") == meta["filename"]:
            continue
        try:
            data = get(jar_url(meta, mods[slug]), raw=True)
            pv, rq, ic = _scan_jar(data)
        except Exception as e:
            errors.append(f"{slug}: could not read jar for the mods.toml check ({e})")
            continue
        fetched += 1
        cache[slug] = {"filename": meta["filename"], "provides": dict(sorted(pv.items())),
                       "requires": dict(sorted(rq.items())), "incompatible": dict(sorted(ic.items()))}
    for slug in list(cache):
        if slug not in lock:
            del cache[slug]
    cache_path.write_text(json.dumps(dict(sorted(cache.items())), indent=1) + "\n")

    provided, versions = {}, {}
    for slug, c in cache.items():
        for p, ver in c["provides"].items():
            provided.setdefault(p, slug)
            versions.setdefault(p, ver)
    for slug, c in sorted(cache.items()):
        side = mods[slug]["side"]
        for dep, dside in c["requires"].items():
            if dep in provided:
                continue
            if side == "client" or dside == "CLIENT":
                print(f"WARN {slug}: client-side dependency {dep} (from mods.toml) is not in the pack")
                continue
            errors.append(f"{slug}: mods.toml requires mod id {dep!r}, which no jar in the pack provides")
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
