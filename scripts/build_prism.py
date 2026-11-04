#!/usr/bin/env python3
"""Build a Prism Launcher instance zip that auto-updates from the packwiz pack.

Usage: python3 scripts/build_prism.py [pack-name] [pack.toml URL]

Writes packs/<name>/prism/<Name>.zip. Import it in Prism (Add Instance >
Import > the zip). Before every launch Prism runs packwiz-installer, which
downloads whatever changed in pack.toml, so merged pack updates show up on
the next launch with no manual steps.

The default URL is the raw pack.toml on main. packwiz-installer cannot send
GitHub credentials, so that URL only works while the repo is public (or point
it at any public mirror of packs/<name>/packwiz/).
"""
import io, json, pathlib, sys, urllib.request, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOTSTRAP = "https://github.com/packwiz/packwiz-installer-bootstrap/releases/latest/download/packwiz-installer-bootstrap.jar"


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "bones-ascension"
    url = sys.argv[2] if len(sys.argv) > 2 else (
        f"https://raw.githubusercontent.com/PapiiBones/modpacks/main/packs/{name}/packwiz/pack.toml")
    pack = json.loads((ROOT / "packs" / name / "pack.json").read_text())
    ram_mb = pack.get("recommended_ram_gb", 8) * 1024

    instance_cfg = "\n".join([
        "[General]",
        "ConfigVersion=1.2",
        "InstanceType=OneSix",
        f"name={pack['name']}",
        "iconKey=default",
        "OverrideMemory=true",
        "MinMemAlloc=2048",
        f"MaxMemAlloc={ram_mb}",
        "OverrideCommands=true",
        # Runs in the instance's .minecraft folder before every launch.
        f'PreLaunchCommand="$INST_JAVA" -jar packwiz-installer-bootstrap.jar {url}',
        "",
    ])
    mmc_pack = {"formatVersion": 1, "components": [
        {"uid": "net.minecraft", "version": pack["minecraft"], "important": True},
        {"uid": "net.neoforged", "version": pack["loader_version"]},
    ]}
    req = urllib.request.Request(BOOTSTRAP, headers={"User-Agent": "PapiiBones/modpacks build_prism"})
    with urllib.request.urlopen(req, timeout=60) as r:
        bootstrap = r.read()

    out = ROOT / "packs" / name / "prism"
    out.mkdir(parents=True, exist_ok=True)
    zpath = out / f"{pack['name'].replace(' ', '-')}.zip"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for fname, data in [("instance.cfg", instance_cfg),
                            ("mmc-pack.json", json.dumps(mmc_pack, indent=2) + "\n"),
                            (".minecraft/packwiz-installer-bootstrap.jar", bootstrap)]:
            info = zipfile.ZipInfo(fname, date_time=(2026, 1, 1, 0, 0, 0))  # fixed time: stable zip bytes
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    zpath.write_bytes(buf.getvalue())
    print(f"wrote {zpath.relative_to(ROOT)} (minecraft {pack['minecraft']}, neoforge {pack['loader_version']})")
    print(f"pack URL: {url}")


if __name__ == "__main__":
    main()
