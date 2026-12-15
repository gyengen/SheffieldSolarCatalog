"""Preview the HMI workflow. Only --run authorises downloads or analysis."""

import argparse

import ssc

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--run", action="store_true")
parser.add_argument("--local", action="store_true")
parser.add_argument("--data-dir", default="hmi")
parser.add_argument("--out-dir", default="july")
args = parser.parse_args()
request = ssc.plan(
    "2023-07-01 11:59:23",
    data_dir=args.data_dir,
    out_dir=args.out_dir,
    local=args.local,
    formats=("sqlite", "csv", "fits", "png"),
)
preview = request.summary()
print(preview)
if args.run:
    if preview["blockers"]:
        raise SystemExit("Resolve the reported blockers first")
    ssc.enable_logging()
    result = request.run()
    print(result.summary())
    print(result.failure_table())
    print(result.verify())
