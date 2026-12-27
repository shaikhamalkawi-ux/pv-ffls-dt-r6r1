from pathlib import Path
import json,sys
P=Path(__file__).resolve().parent
base_path=Path(sys.argv[1]) if len(sys.argv)>1 else P.parent.parent/'R12/public/r12.html'
base=base_path.read_text()
base=base.replace('root.ERIRWorked={evaluate,q};','root.ERIRWorked={evaluate,q,relativeBox};')
base=base.replace('</header>','</header>\n'+(P/'workbench.html').read_text(),1)
parts=['<script>\nconst REUNION_29='+json.dumps((P.parent/'examples/reunion_daily_29.csv').read_text())+';\n</script>']
for f in ['engineer.js','xlsx_io.js','workbench_ui.js']:parts.append('<script>\n'+(P/f).read_text()+'\n</script>')
base=base.replace('</body>','\n'.join(parts)+'\n</body>',1).replace('two real worked examples (R12)','two real worked examples and engineer workbench (R13)',1)
out=Path(sys.argv[2]) if len(sys.argv)>2 else P.parent/'public/r13.html'
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(base)
# Extract unchanged original exact solver to standalone Node-compatible source.
start=base.index('<script>/* ERIR exact decimal rational reference')
end=base.index('</script>',start)
(P/'erir_web.js').write_text(base[start+len('<script>'):end])
