"""TUM extension for processed RGB sequences. No upstream TUM batch driver."""

from glob import glob
from pathlib import Path
from variants import Variant

v = Variant("TUM")
for seq in v.scenes(
    sorted(
        glob("data/TUM_RGBD/processed/freiburg*")
        or [str(Path(x).parent) for x in glob("data/TUM/*/colors")]
    )
):
    out = Path(v.out) / Path(seq).name
    out.mkdir(parents=True, exist_ok=True)
    if not (out / "traj_full.txt").exists():
        v.run(
            f"python demo.py --imagedir {seq}/colors --calib {seq}/calib.txt --config config/tum_config.yaml --output {out} > {out}/log.txt"
        )
    v.run(
        f"evo_ape tum {seq}/traj_tum.txt {out}/traj_full.txt -vas --no_warnings > {out}/ape.txt"
    )
    print(seq, [l for l in (out / "ape.txt").read_text().splitlines() if "rmse" in l])
