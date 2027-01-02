"""CPU-only check against an installed official HI-SLAM2 checkout."""

from pathlib import Path
import argparse, ast, difflib, sys, tempfile, os
from unittest.mock import patch
from variants import Variant


def normalized(src):
    src = src.replace("variant.run(", "os.system(").replace("variant.scenes(", "(")
    tree = ast.parse(src)
    # Dataset selection, command strings, evaluation and aggregation must match.
    tree.body = [
        node
        for node in tree.body
        if not (
            isinstance(node, (ast.Import, ast.ImportFrom))
            or isinstance(node, ast.Assign)
            and getattr(node.targets[0], "id", None) in ("out", "variant")
            or isinstance(node, ast.Expr)
            and ast.unparse(node).startswith("os.makedirs(")
        )
    ]
    return ast.dump(tree)


def check():
    p = argparse.ArgumentParser()
    p.add_argument("original", type=Path, nargs="?", default=Path("../HI-SLAM2"))
    orig = p.parse_args().original.resolve()
    root = Path(__file__).resolve().parents[1]
    for file in (
        "config/replica_config.yaml",
        "config/scannet_config.yaml",
        "calib/replica.txt",
        "scripts/eval_recon.py",
        "tsdf_integrate.py",
        "hislam2/gaussian/utils/eval_utils.py",
        "scripts/preprocess_replica.py",
        "scripts/preprocess_scannet.py",
        "pretrained_models/droid.pth",
    ):
        if (root / file).read_bytes() != (orig / file).read_bytes():
            raise ValueError(file)
    for dataset in ("Replica", "ScanNet"):
        file = f"scripts/run_{dataset.lower()}.py"
        if normalized((root / file).read_text()) != normalized(
            (orig / file).read_text()
        ):
            raise ValueError(file)
    for ds in ("Replica", "ScanNet", "TUM"):
        for mode, flags in [
            ("baseline", []),
            ("SGER_CK3", ["--sger-ck3"]),
            ("SEBA_SGER_CK3", ["--sger-ck3", "--sgcr"]),
            ("SCER", ["--scer"]),
            ("SEBA_SCER", ["--scer", "--sgcr"]),
            ("SGER", ["--sger"]),
            ("SGCR", ["--sgcr"]),
            ("SEBA_SGER", ["--sger", "--sgcr"]),
        ]:
            for seed, option in [("seed", []), ("seed_43", ["--seed", "43"])]:
                with (
                    patch.object(sys, "argv", ["check", *flags, *option]),
                    patch("variants.subprocess.run") as mocked,
                ):
                    v = Variant(ds)
                    assert v.out == f"outputs/{ds}/{seed}/{mode}"
                    v.run("python demo.py --imagedir foo")
                    assert mocked.call_args.args[0].split() == [
                        "python",
                        "demo.py",
                        *flags,
                        *option,
                        "--imagedir",
                        "foo",
                    ]
    import contextlib, io

    from itertools import combinations

    for pair in combinations(["--scer", "--sger", "--sger-ck3"], 2):
        with (
            patch.object(sys, "argv", ["check", *pair]),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            try:
                Variant("Replica")
            except SystemExit as exc:
                assert exc.code == 2
            else:
                raise AssertionError(pair)
    print(
        "PASS: native dataset commands, evaluation, weights, 48 output routes and trajectory exclusion"
    )


if __name__ == "__main__":
    check()
