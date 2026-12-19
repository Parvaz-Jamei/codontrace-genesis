"""Run smoke cases with local upstream checkouts and binaries supplied by the operator."""
import json
import shutil
from argparse import ArgumentParser
from pathlib import Path

from codontrace.claimgate.adapters.external import execute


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
    shutil.copyfile(args.nk_script, mb / "run.mabe")
    for engine, executable, inputs in (("avida", args.avida, av), ("mabe2", args.mabe, mb)):
        result = execute(engine, executable, inputs, root / engine, seed=17)
        audit = json.loads((root / engine / "audit.json").read_text(encoding="utf-8"))
        if result.seeds != (17,) or audit["achieved_level"] > 1:
            raise RuntimeError("seed or evidence boundary violated")
        rows = result.extra["rows"] if result.extra is not None else None
        print(engine, rows, result.outcomes[0].to_dict(), audit["public_name"])


if __name__ == "__main__":
    main()
