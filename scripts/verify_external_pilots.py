"""Run smoke cases with local upstream checkouts and binaries supplied by the operator."""
import json
import re
import shutil
from argparse import ArgumentParser
from pathlib import Path

from codontrace.claimgate.adapters.external import execute


def prepare_nk(script: str) -> str:
    """Ask the NK example to write actual update numbers in the copied config."""
    if re.search(r'(?im)^\s*fit_file\.ADD_COLUMN\(\s*"update"\s*,', script):
        return script
    declaration = r'(?m)^([ \t]*DataFile\s+fit_file\s*\{[^}]*\}\s*;)'
    result, count = re.subn(declaration, lambda m: m[1] + '\nfit_file.ADD_COLUMN( "Update", "GET_UPDATE()" );',
                            script)
    if count != 1:
        raise ValueError("expected one NK DataFile named fit_file")
    return result


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("avida", type=Path)
    parser.add_argument("avida_config_directory", type=Path)
    parser.add_argument("mabe", type=Path)
    parser.add_argument("nk_script", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = args.output.resolve()
    if root.is_relative_to(args.avida_config_directory.resolve()):
        parser.error("output must be outside the input tree")
    root.mkdir(parents=True, exist_ok=False)
    av = shutil.copytree(args.avida_config_directory, root / "av-config", symlinks=True)
    if any(p.is_symlink() for p in av.rglob("*")):
        raise ValueError("use an ordinary directory without symlinks")
    (av / "events.cfg").write_text(
        "u begin Inject default-heads.org\nu 0:10:end PrintAverageData\nu 100 Exit\n", encoding="utf-8")
    mb = root / "mb-config"
    mb.mkdir()
    (mb / "run.mabe").write_text(prepare_nk(args.nk_script.read_text(encoding="utf-8")), encoding="utf-8")
    for engine, executable, inputs in (("avida", args.avida, av), ("mabe2", args.mabe, mb)):
        result = execute(engine, executable, inputs, root / engine, seed=17)
        audit = json.loads((root / engine / "audit.json").read_text(encoding="utf-8"))
        if result.seeds != (17,) or audit["achieved_level"] > 1:
            raise RuntimeError("seed or evidence boundary violated")
        rows = result.extra["rows"] if result.extra is not None else None
        print(engine, rows, result.outcomes[0].to_dict(), audit["public_name"])


if __name__ == "__main__":
    main()
