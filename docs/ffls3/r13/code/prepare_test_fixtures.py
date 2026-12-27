"""Test-only independently generated XLSX fixtures (pip install openpyxl)."""
import csv
from pathlib import Path
import openpyxl
P=Path(__file__).resolve().parent.parent
p=P/'report';p.mkdir(exist_ok=True)
w=openpyxl.Workbook();s=w.active;s.title='Inputs'
for r in csv.reader(open(P/'examples/reunion_daily_29.csv')):s.append(r)
w.save(p/'test_independent.xlsx');s['C2']='=1000';w.save(p/'test_formula.xlsx')
w=openpyxl.Workbook();s=w.active;s.title='Inputs'
for r in [['id','split','base_lower','base_upper','measurement_lower','measurement_upper'],['C','cal',0,2,1,1],['A','test',5,6,5,6],['B','test',0,1,0,1],['T','test',2,4,2,4]]:s.append(r)
w.save(p/'test_numeric.xlsx')
