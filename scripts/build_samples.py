"""Package each folder in samples/src into an .xsn (CAB archive) in samples/forms.

An .xsn is just a cabinet file of the template's parts, so this produces files the analyzer reads exactly as it
would read a template downloaded from a SharePoint form library.
"""

from pathlib import Path

from cabarchive import CabArchive, CabFile

ROOT = Path(__file__).resolve().parents[1] / "samples"


def build(src: Path, dest: Path) -> None:
    arc = CabArchive()
    for f in sorted(src.iterdir()):
        if f.is_file():
            arc[f.name] = CabFile(f.read_bytes())
    dest.write_bytes(arc.save(compress=True))


if __name__ == "__main__":
    out = ROOT / "forms"
    out.mkdir(exist_ok=True)
    for folder in sorted((ROOT / "src").iterdir()):
        target = out / f"{folder.name}.xsn"
        build(folder, target)
        print(f"{target.relative_to(ROOT.parent)}  ({target.stat().st_size:,} bytes)")
