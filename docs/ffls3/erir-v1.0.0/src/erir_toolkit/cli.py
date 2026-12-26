"""CLI: no third-party dependencies or network access."""
import argparse,json,sys,csv
from pathlib import Path
from .audit import audit,read_csv
def main(argv=None):
    p=argparse.ArgumentParser(description="Exact robust interval repair; fit only on calibration and audit holdout.")
    p.add_argument("--calibration",required=True,type=Path)
    p.add_argument("--holdout",required=True,type=Path)
    p.add_argument("--budget",default=0,type=int)
    p.add_argument("--mode",default="guaranteed",choices=("guaranteed","possible"))
    p.add_argument("--json-output",type=Path,help="Optional exact audit JSON; otherwise stdout")
    p.add_argument("--csv-output",type=Path,help="Optional per-row repaired interval/status CSV")
    a=p.parse_args(argv)
    try:
        z=audit(read_csv(a.calibration),read_csv(a.holdout),a.budget,a.mode)
        txt=json.dumps(z,indent=2)+"\n"
        if a.json_output:a.json_output.write_text(txt,encoding="utf-8")
        else:sys.stdout.write(txt)
        if a.csv_output:
            with a.csv_output.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=z["rows"][0].keys());w.writeheader();w.writerows(z["rows"])
    except (ValueError,OSError) as e:p.exit(2,f"ERIR: {e}\n")
    return 0
if __name__=="__main__":raise SystemExit(main())
