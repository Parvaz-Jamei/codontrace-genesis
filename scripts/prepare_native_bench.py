"""Reconstruct the native input trees from upstream source archives."""

import argparse
import shutil
from pathlib import Path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("avida", type=Path)
    p.add_argument("mabe2", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    nk = (a.mabe2 / "settings/NK.mabe").read_text(encoding="utf-8")
    mark = 'DataFile fit_file { filename="fitness.csv"; };'
    if nk.count(mark) != 1 or 'fit_file.ADD_COLUMN( "Update"' in nk:
        p.error("unexpected NK input")
    src = a.avida / "avida-core/support/config"
    if not (src / "avida.cfg").is_file():
        p.error("missing Avida config")
    a.output.mkdir()
    target = a.output / "avida"
    shutil.copytree(src, target)
    (target / "events.cfg").write_text(
        "u begin Inject default-heads.org\nu 0:10:end PrintAverageData\nu 100 Exit\n", encoding="utf-8"
    )
    (a.output / "mabe").mkdir()
    (a.output / "mabe/run.mabe").write_text(
        nk.replace(mark, mark + '\nfit_file.ADD_COLUMN( "Update", "GET_UPDATE()" );'), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
