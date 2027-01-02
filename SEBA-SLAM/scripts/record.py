"""Serial Seed 43 monitoring. Run with psutil while PATH points to the SLAM environment."""

import os
import sys
import subprocess as sp
import time
import datetime
import json
import shutil
import fcntl
import hashlib
import csv
import psutil
import statistics
from pathlib import Path as P
from variants import Variant

datasets = {"replica": "Replica", "tum": "TUM", "scannet": "ScanNet"}
if len(sys.argv) < 2 or sys.argv[1] not in datasets:
    raise SystemExit(
        "Usage: record.py {replica,tum,scannet} --scene NAME --seed 43 [switches]"
    )
key = sys.argv.pop(1)
dataset = datasets[key]
v = Variant(dataset)
if not __debug__ or os.environ.get("PYTHONOPTIMIZE"):
    raise SystemExit("Validation requires Python assertions")
if v.args.seed != 43 or len(v.args.scene or []) != 1 or v.args.prepare:
    raise SystemExit(
        "Specify one scene and --seed 43. Missing caches are prepared automatically."
    )
scene = v.args.scene[0]
if not scene or not all(c.isalnum() or c in "_-" for c in scene):
    raise SystemExit("Invalid scene")
root = P("run_records/ck3_final").resolve()
out = P(v.out) / scene
if os.path.lexists(out):
    raise SystemExit(f"Refusing to reuse existing output: {out}")
base = (
    P(
        {
            "replica": "prepared/data/Replica",
            "scannet": "prepared/data/ScanNet",
            "tum": "data/TUM_RGBD/processed",
        }[key]
    )
    / scene
)
rgb = base / ("color" if key == "scannet" else "colors")
if not rgb.is_dir():
    raise SystemExit(str(rgb))
P("run_records").mkdir(exist_ok=True)
lock = open("run_records/gpu.lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


def now():
    return datetime.datetime.now().astimezone().isoformat()


def save(path, d):
    path.write_text(json.dumps(d, ensure_ascii=False, indent=2))


def query(fields, kind="gpu"):
    return sp.check_output(
        [
            "nvidia-smi",
            "--query-" + kind + "=" + fields,
            "--format=csv,noheader,nounits",
        ],
        text=True,
    ).strip()


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cpu():
    return dict(
        (a, int(b))
        for a, b in (
            x.split() for x in P("/sys/fs/cgroup/cpu.stat").read_text().splitlines()
        )
    )


def space():
    if shutil.disk_usage(".").free < 9 * 2**30:
        raise RuntimeError("Disk reserve reached")


def idle():
    for i in range(60):
        if not query("pid", "compute-apps") and int(query("memory.used")) < 500:
            return
        time.sleep(2)
    raise RuntimeError("GPU not idle")


def run(mode, flags, prep=False):
    space()
    idle()
    rec = root / dataset / "seed_43" / mode / scene
    rec = rec / ("attempt_%02d" % (1 + len(list(rec.glob("attempt_*")))))
    rec.mkdir(parents=True)
    cmd = (
        ["python", f"scripts/run_{key}.py", "--scene", scene]
        + (["--prepare"] if prep else ["--seed", "43"])
        + flags
    )
    print(now(), mode, scene, rec.name, flush=True)
    meta = dict(
        command=cmd,
        start=now(),
        seed=None if prep else 43,
        mode=mode,
        scene=scene,
        inputs=source,
        gpu=query("name,uuid,driver_version,power.limit,memory.used"),
        cpu=cpu(),
        free=shutil.disk_usage(".").free,
        threads=os.environ.get("OMP_NUM_THREADS"),
    )
    save(rec / "manifest.json", meta)
    (rec / "stage").write_text(mode)
    t = time.monotonic()
    samples = []
    gpu = []
    foreign = set()
    with (
        (rec / "console.log").open("w") as log,
        (rec / "resources.csv").open("w", buffering=1) as f,
    ):
        w = csv.writer(f)
        w.writerow(
            "time stage pids card_MiB task_MiB gpu_pct W temp_C cpu_pct rss_MiB host_used_MiB".split()
        )
        p = psutil.Popen(
            cmd,
            stdout=log,
            stderr=sp.STDOUT,
            env=dict(os.environ, SEBA_RECORD=str(rec)),
            start_new_session=True,
        )
        while p.poll() is None:
            tic = time.monotonic()
            try:
                procs = [p] + p.children(recursive=True)
                pids = {a.pid for a in procs}
                rss = sum(x.memory_info().rss for x in procs if x.is_running())
                mem, util, powr, temp = query(
                    "memory.used,utilization.gpu,power.draw,temperature.gpu"
                ).split(", ")
                app = [
                    x.split(", ")
                    for x in query("pid,used_gpu_memory", "compute-apps").splitlines()
                ]
                task = sum(int(m) for pid, m in app if int(pid) in pids and m.isdigit())
                foreign.update(int(pid) for pid, m in app if int(pid) not in pids)
                samples.append(int(mem))
                gpu.append(task)
                w.writerow(
                    [
                        now(),
                        (rec / "stage").read_text(),
                        " ".join(map(str, pids)),
                        mem,
                        task,
                        util,
                        powr,
                        temp,
                        psutil.cpu_percent(),
                        rss // 2**20,
                        psutil.virtual_memory().used // 2**20,
                    ]
                )
            except psutil.Error:
                pass
            except Exception as e:
                print("monitor", e, flush=True)
            try:
                p.wait(timeout=max(0.01, 1 - (time.monotonic() - tic)))
            except psutil.TimeoutExpired:
                pass
        rc = p.wait()
    dt = time.monotonic() - t
    d = dict(
        mode=mode,
        scene=scene,
        end=now(),
        seconds=dt,
        rc=rc,
        samples=len(samples),
        peak_card=max(samples, default=None),
        mean_card=statistics.mean(samples) if samples else None,
        peak_task=max(gpu, default=None),
        foreign=list(foreign),
        cpu_delta={k: v - meta["cpu"][k] for k, v in cpu().items()},
    )
    d["seed"] = meta["seed"]
    d["dataset"] = dataset
    d["performance_valid"] = bool(
        samples and gpu and max(gpu) > 0 and not foreign and not rc
    )
    meta.update(end=d["end"], rc=rc)
    save(rec / "manifest.json", meta)
    save(rec / "performance.json", d)
    events = (
        [json.loads(x) for x in (rec / "events.jsonl").read_text().splitlines()]
        if (rec / "events.jsonl").exists()
        else []
    )
    (rec / "commands.txt").write_text(
        "\n".join([" ".join(cmd)] + [e["cmd"] for e in events if "cmd" in e])
    )
    with (rec / "stages.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(["stage", "start_s", "duration_s"])
        for a, b in zip(events, events[1:] + [{"t": t + dt}]):
            w.writerow([a["stage"], a["t"] - t, b["t"] - a["t"]])
    if rc:
        raise RuntimeError(str(rec) + " failed " + str(rc))
    if not prep:
        sp.run(["python", "scripts/collect_result.py", str(rec)], check=True)
    print(now(), "DONE", scene, mode, round(dt), flush=True)


if os.path.lexists(out):
    raise SystemExit(str(out))
source = dict(rgb=str(rgb.resolve()), cfg=sha(P(f"config/{key}_config.yaml")))
if key == "scannet":
    from prepare_scan import counts

    if scene not in ["scene" + n + "_00" for n in counts]:
        raise SystemExit(scene)
    hashes = json.loads((base / "hashes.json").read_text())
    for f in ("frames.csv", "traj.txt", "calib.txt"):
        if sha(base / f) != hashes[f]:
            raise ValueError(f)
    if sorted(os.listdir(rgb)) != [
        f"{i:06d}.jpg" for i in range(counts[scene[5:9]][0])
    ]:
        raise ValueError("ScanNet input order")
    source.update(hashes)
else:
    source.update(
        gt=sha(base / "traj_tum.txt"),
        calib=sha(P("calib/replica.txt") if key == "replica" else base / "calib.txt"),
    )
source["models"] = {}
source["code"] = {
    str(p): sha(p)
    for p in [
        P("demo.py"),
        P("seba_audit.py"),
        *P("scripts").glob("*.py"),
        *P("hislam2").rglob("*.py"),
    ]
}
for name in (v.edge, "SGCR" if v.args.sgcr else None):
    if not name:
        continue
    module = P("..") / name
    source["code"].update({str(p): sha(p) for p in module.glob("*.py")})
    source["models"].update(
        {str(p): sha(p) for p in (module / "models").rglob("*") if p.is_file()}
    )
    cache = module / "cache" / scene / "0"
    if not cache.exists():
        run("prepare_" + name, ["--" + name.lower().replace("_", "-")], True)
if v.edge or v.args.sgcr:
    sp.run(
        ["python", f"scripts/run_{key}.py", "--scene", scene, "--prepare"]
        + v.flags.split(),
        check=True,
    )
run(v.mode, [f for f in v.flags.split() if f.startswith("--") and f != "--seed"])
