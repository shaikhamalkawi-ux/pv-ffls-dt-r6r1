"""Domain-independent fixed-envelope audit, with disjoint calibration/test IDs."""
import csv,re
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from .core import Q,solve,signed_residuals,classify
_FIELDS=("id","base_lower","base_upper","measurement_lower","measurement_upper")
_DECIMAL=re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
def decimal(v):
    if isinstance(v,Fraction): return v
    s=str(v).strip()
    if not _DECIMAL.fullmatch(s) or len(s)>160:
        raise ValueError("expected a finite decimal (at most 160 characters)")
    mantissa,*exponent=s.lower().split("e")
    f=len(mantissa.partition(".")[2])
    if abs(f-(int(exponent[0]) if exponent else 0))>100:
        raise ValueError("decimal exponent too large")
    return Q(s)
@dataclass(frozen=True)
class Observation:
    id:str
    base_lower:Fraction
    base_upper:Fraction
    measurement_lower:Fraction
    measurement_upper:Fraction
    def __post_init__(self):
        if not isinstance(self.id,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}",self.id.strip()):raise ValueError("ID must be 1–80 safe identifier characters, beginning with a letter or number")
        object.__setattr__(self,"id",self.id.strip())
        for k in _FIELDS[1:]:object.__setattr__(self,k,decimal(getattr(self,k)))
        signed_residuals(self.base_lower,self.base_upper,self.measurement_lower,self.measurement_upper)
    def residual(self):return signed_residuals(self.base_lower,self.base_upper,self.measurement_lower,self.measurement_upper)
def read_csv(path):
    with Path(path).open("r",encoding="utf-8-sig",newline="") as fh:
        rdr=csv.DictReader(fh)
        if rdr.fieldnames!=list(_FIELDS):raise ValueError("CSV requires header: "+",".join(_FIELDS))
        rows=[]
        for line,r in enumerate(rdr,start=2):
            if None in r or any(r[k] is None for k in _FIELDS):raise ValueError(f"malformed CSV at line {line}")
            try:rows.append(Observation(**r))
            except ValueError as e:raise ValueError(f"line {line}: {e}") from e
        if not rows:raise ValueError("CSV has no rows")
        return rows
def audit(calibration,holdout,r=0,mode="guaranteed"):
    """Fit a *single* shift/dilation using calibration only; audit disjoint rows.
    Return exact fractions as strings. Unit consistency is the caller's responsibility.
    Observation IDs must be unique, with no overlap; this is not proof against
    related-sample, chronological or other leakage in the caller's split.
    """
    cal=list(calibration); test=list(holdout)
    if not cal or not test:raise ValueError("both splits must be nonempty")
    if mode not in ("possible","guaranteed"):raise ValueError("invalid mode")
    if isinstance(r,bool) or not isinstance(r,int) or not 0<=r<len(cal):raise ValueError("require integer 0 <= r < calibration size")
    ids=[o.id for o in cal+test]
    if len(set(ids))!=len(ids):raise ValueError("duplicate or overlapping IDs")
    m=0 if mode=="possible" else 1
    s,w,kept=solve([o.residual()[m] for o in cal],r)
    rows=[]
    for split,observations in (("calibration",cal),("holdout",test)):
        for o in observations:
            z=classify(*o.residual(),s,w)
            rows.append(dict(id=o.id,split=split,repaired_lower=str(o.base_lower+s-w),repaired_upper=str(o.base_upper+s+w),status=z))
    totals={}
    for split in ("calibration","holdout"):
        totals[split]={k:sum(x["split"]==split and x["status"]==k for x in rows) for k in ("guaranteed","ambiguous","impossible")}
    assert kept==totals["calibration"]["guaranteed"]+(totals["calibration"]["ambiguous"] if m==0 else 0)
    return dict(mode=mode,budget=r,calibration_n=len(cal),holdout_n=len(test),shift=str(s),dilation=str(w),retained=kept,counts=totals,rows=rows)
