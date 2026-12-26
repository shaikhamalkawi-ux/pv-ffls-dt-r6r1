"""ERIR toolkit, release 1.0.0; original R11 exact solver is unchanged."""
from .core import solve, signed_residuals, joint_box, classify, relative_box
from .audit import Observation, audit, read_csv
__version__="1.0.0"
__all__=["solve","signed_residuals","joint_box","classify","relative_box","Observation","audit","read_csv"]
