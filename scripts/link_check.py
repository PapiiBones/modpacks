#!/usr/bin/env python3
"""Find add-ons that call methods or fields their parent mod no longer has.

Usage: python3 scripts/link_check.py [MODS_DIR]     (default: build/bones-ascension-server/mods)

Java only looks a method up when the code runs, so a pack with such a jar boots fine and crashes later: Mekanism
10.7.20 changed one method, and placing a Radiation Irradiator took the whole server down (found 2026-12-27, four
days after the update). This reads the class files of every jar and checks each reference into the packages in
PARENTS against what the parent's classes declare or inherit. boot_test.py runs it before the boot.

A class that is missing altogether is not reported: add-ons guard optional compat with "is this mod loaded".
A class whose ancestors leave the mods (Minecraft, NeoForge, Java) can inherit anything, so a miss there isn't either.
"""
import collections, io, pathlib, struct, sys, zipfile

PARENTS = ("mekanism/", "com/simibubi/create/", "appeng/")
Klass = collections.namedtuple("Klass", "name parents members refs")
OBJECT = {"getClass", "hashCode", "equals", "toString", "notify", "notifyAll", "wait", "clone"}


def parse_class(b):
    """The name, supertypes, declared members and outgoing member references of one .class file."""
    count, p, cp, i = struct.unpack(">H", b[8:10])[0], 10, {}, 1
    while i < count:
        tag = b[p]
        if tag == 1:  # Utf8
            n = struct.unpack(">H", b[p + 1:p + 3])[0]
            cp[i] = b[p + 3:p + 3 + n].decode("utf-8", "replace")
            p += 3 + n
        elif tag in (5, 6):  # long and double take two slots
            p, i = p + 9, i + 1
        elif tag in (7, 8, 16, 19, 20):
            cp[i] = (tag, struct.unpack(">H", b[p + 1:p + 3])[0])
            p += 3
        elif tag == 15:
            p += 4
        else:
            if tag not in (3, 4):
                cp[i] = (tag, *struct.unpack(">HH", b[p + 1:p + 5]))
            p += 5
        i += 1

    def cls(k):
        return cp[cp[k][1]] if k else None

    _, this, sup, n = struct.unpack(">HHHH", b[p:p + 8])
    p += 8
    parents = [cls(sup)] + [cls(k) for k in struct.unpack(f">{n}H", b[p:p + 2 * n])]
    p += 2 * n
    members = set()
    for _ in range(2):  # fields, then methods
        n = struct.unpack(">H", b[p:p + 2])[0]
        p += 2
        for _ in range(n):
            _, name, desc, attrs = struct.unpack(">HHHH", b[p:p + 8])
            p += 8
            members.add((cp[name], cp[desc]))
            for _ in range(attrs):
                p += 6 + struct.unpack(">I", b[p + 2:p + 6])[0]
    refs = {(cls(e[1]), cp[cp[e[2]][1]], cp[cp[e[2]][2]])
            for e in cp.values() if isinstance(e, tuple) and e[0] in (9, 10, 11)}
    return Klass(cls(this), [x for x in parents if x and x != "java/lang/Object"], members, refs)


def read_jar(data, out):
    """Append every class in a jar (bytes or path), jar-in-jar included, to out."""
    with zipfile.ZipFile(data) as z:
        for n in z.namelist():
            if n.endswith(".jar"):
                try:
                    read_jar(io.BytesIO(z.read(n)), out)
                except zipfile.BadZipFile:
                    pass
            elif n.endswith(".class") and not n.startswith("META-INF/") and not n.endswith("module-info.class"):
                try:
                    out.append(parse_class(z.read(n)))
                except (struct.error, KeyError, IndexError, TypeError):
                    pass  # obfuscators write odd class files
    return out


def has_member(classes, name, member):
    """True if class name declares or inherits member, False if not, None if an ancestor is outside the mods."""
    k = classes.get(name)
    if k is None:
        return None
    if member in k.members:
        return True
    found = False
    for parent in k.parents:
        h = has_member(classes, parent, member)
        if h:
            return True
        if h is None:
            found = None
    return found


def broken_links(jars, parents=PARENTS):
    """Sorted "jar: owner.member descriptor (used by class)" lines for {jar name: [Klass]}."""
    classes = {}
    for ks in jars.values():
        for k in ks:
            classes.setdefault(k.name, k)
    bad = {}
    for jar, ks in jars.items():
        own = {k.name for k in ks}
        for k in ks:
            for owner, name, desc in k.refs:
                if (owner and owner.startswith(parents) and owner not in own and name not in OBJECT
                        and has_member(classes, owner, (name, desc)) is False):
                    bad.setdefault((jar, owner, name, desc), k.name)
    return sorted(f"{j}: {o}.{n} {d} (used by {u})" for (j, o, n, d), u in bad.items())


def check_dir(mods):
    return broken_links({j.name: read_jar(j, []) for j in sorted(pathlib.Path(mods).glob("*.jar"))})


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parent.parent
    bad = check_dir(sys.argv[1] if len(sys.argv) > 1 else root / "build" / "bones-ascension-server" / "mods")
    print("\n".join(bad) or "ok: every call into " + ", ".join(PARENTS) + " resolves")
    sys.exit(bool(bad))
