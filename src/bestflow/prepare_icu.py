"""Install the bundled RKI snapshots locally, without overwriting user data."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile

from bestflow.artifacts import artifact_root

DATA = Path(__file__).resolve().parents[2] / "data"
ARCHIVE = DATA / "external/rki_icu/BestFlow-ICU.zip"
DIGEST = "b2863f89bd000787c02c59d4d5ac755e5a4ccc50c818443ec12ce6ee7470141a"
NATIONAL = "Intensivregister_Deutschland_Kapazitaeten.csv"


def prepare(archive, raw, models):
    raw = raw / "rki_icu"
    latest = raw / "2026-12-21"
    targets = {
        "RKI-2026-12-21/" + name: latest / name
        for name in (NATIONAL, "Intensivregister_Bundeslaender_Kapazitaeten.csv",
                     "LICENSE", "Readme.md", "citation.cff")
    }
    targets["GUIDE.txt"] = raw / "GUIDE.txt"
    targets["data/processed/rki_icu/" + NATIONAL] = raw / "2023-04-04" / NATIONAL
    targets["data/processed/rki_icu/trained_model.json"] = models / "rki_icu/trained_model.json"
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected ICU archive checksum")
    with ZipFile(archive) as source:
        pending = {}
        for member, destination in targets.items():
            content = source.read(member)
            if destination.exists():
                if destination.read_bytes() != content:
                    raise FileExistsError(f"Different file already exists: {destination}")
            else:
                pending[destination] = content
        for destination, content in pending.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write(content)
    return len(pending)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=DATA / "raw")
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    args = parser.parse_args()
    try:
        count = prepare(args.archive, args.raw, artifact_root())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"Verified RKI bundle. Installed {count} new files.")
