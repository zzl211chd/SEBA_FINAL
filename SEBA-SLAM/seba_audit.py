import os,time,json
from pathlib import Path
def event(stage,**fields):
    if 'SEBA_RECORD' not in os.environ:return
    root=Path(os.environ['SEBA_RECORD'])
    with (root/'events.jsonl').open('a') as f:
        print(json.dumps(dict(stage=stage,t=time.monotonic(),**fields),default=str),file=f)
    (root/'stage').write_text(stage)
