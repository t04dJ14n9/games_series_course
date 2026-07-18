"""Compare the imported GAMES103 Unity tree with all official packages."""

from __future__ import annotations

from pathlib import Path
import tarfile


ROOT = Path(__file__).resolve().parents[4]
PROJECT = Path(__file__).resolve().parents[1]
IMPORTED = PROJECT / "Assets" / "GAMES103"
OFFICIAL = ROOT / "raw" / "games-courses" / "assets" / "games103" / "repositories" / "GAMES103"
PACKAGES = {
    "HW1": OFFICIAL / "HW1" / "作业1：bunny.unitypackage",
    "HW2": OFFICIAL / "HW2" / "cloth.unitypackage",
    "HW3": OFFICIAL / "HW3" / "house.unitypackage",
    "HW4": OFFICIAL / "HW4" / "wave.unitypackage",
}


def _read(archive: tarfile.TarFile, member_name: str) -> bytes | None:
    try:
        member = archive.getmember(member_name)
    except KeyError:
        return None
    stream = archive.extractfile(member)
    return None if stream is None else stream.read()


def main() -> int:
    entries = 0
    exact_non_script_assets = 0
    modified_scripts = 0
    unmodified_scripts = 0
    exact_metas = 0
    failures: list[str] = []

    for homework, package in PACKAGES.items():
        with tarfile.open(package, "r:gz") as archive:
            pathnames = sorted(
                member.name
                for member in archive.getmembers()
                if member.isfile() and member.name.endswith("/pathname")
            )
            for pathname_member in pathnames:
                entries += 1
                prefix = pathname_member[: -len("pathname")]
                pathname_bytes = _read(archive, pathname_member)
                if pathname_bytes is None:
                    failures.append(f"{homework}: unreadable {pathname_member}")
                    continue
                pathname = pathname_bytes.decode("utf-8").strip()
                if not pathname.startswith("Assets/"):
                    failures.append(f"{homework}: unexpected pathname {pathname}")
                    continue
                relative = Path(pathname.removeprefix("Assets/"))
                target = IMPORTED / homework / relative
                target_meta = target.with_name(target.name + ".meta")
                official_meta = _read(archive, prefix + "asset.meta")
                if official_meta is None or not target_meta.is_file():
                    failures.append(f"{homework}: missing metadata for {relative}")
                elif target_meta.read_bytes() == official_meta:
                    exact_metas += 1
                else:
                    failures.append(f"{homework}: changed metadata for {relative}")

                official_asset = _read(archive, prefix + "asset")
                if official_asset is None:
                    if not target.is_dir():
                        failures.append(f"{homework}: missing directory {relative}")
                    continue
                if not target.is_file():
                    failures.append(f"{homework}: missing asset {relative}")
                    continue
                exact = target.read_bytes() == official_asset
                if target.suffix == ".cs":
                    if exact:
                        unmodified_scripts += 1
                    else:
                        modified_scripts += 1
                elif exact:
                    exact_non_script_assets += 1
                else:
                    failures.append(f"{homework}: changed non-script asset {relative}")

    print(
        f"entries={entries} "
        f"exact_non_script_assets={exact_non_script_assets} "
        f"modified_scripts={modified_scripts} "
        f"unmodified_scripts={unmodified_scripts} "
        f"exact_metas={exact_metas} failures={len(failures)}"
    )
    for failure in failures:
        print(f"FAIL: {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
