"""Apply fixed Stage 5 implementations over a curated extract, with private inputs only."""
import argparse,shutil,subprocess,sys,json,hashlib
from pathlib import Path
s=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('stage',type=Path);p.add_argument('--models',type=Path,required=True)
p.add_argument('--ground-result',type=Path,required=True);p.add_argument('--crate-assets',type=Path,required=True)
a=p.parse_args()
out=a.stage.resolve(); models=a.models.resolve()
subprocess.run([sys.executable,str(s/'camera/overlay.py'),str(out/'art')],check=True)
subprocess.run([sys.executable,str(s/'models/install-models.py'),str(models),str(out/'art')],check=True)
def cp(folder,names,dst):
    o=out/dst;o.mkdir(parents=True,exist_ok=True)
    for n in names.split(): shutil.copyfile(folder/n,o/n)
cp(s/'camera','browser-check.cjs','art')
cp(s/'ground5','index.html view.js README.md contact.py study.py test_contact.py','ground5')
shutil.copyfile(a.ground_result,out/'ground5/data.json')
cp(s/'crate-ui','index.html crate.mjs','crate-private')
for name,hash in {'display':'25a5adf23f447eee3cff118f29e0ada5ffb5ecb6187cb8b219cf6d497aecd9f0','light':'1cbf944a94870385ade881150c23ebce87532a5ff5dfe811ef2e411fad94d14f','exact':'3fff76bb701a6e5f1d06441049394a5769e1f5b5a64dbe29d232a3e52a76ce81'}.items():
    f=a.crate_assets/('ANT-crate-'+name+'.glb')
    if hashlib.sha256(f.read_bytes()).hexdigest()!=hash:raise SystemExit('crate provenance differs: '+name)
    shutil.copyfile(f,out/'crate-private'/f.name)
cp(s/'gpu','index.html bench.js lod-policy.js PHASE5-IJ.md','gpu')
o=out/'models5';o.mkdir(exist_ok=False)
for d in ('blend','glb','renders'):shutil.copytree(models/d,o/d)
cp(s/'models','catalog.json README.md generate.py verify_blender.py install-models.py','models5')
for name in ('verification.json','contact-sheet.png'):
    if (models/name).is_file():shutil.copyfile(models/name,o/name)
study=out/'study';study.mkdir(exist_ok=True)
for original,name in [(s/'intake/crate-research.md','crate-summary.md'),(s/'models/README.md','model-summary.md'),(s/'ground5/README.md','ground-summary.md'),(s/'gpu/PHASE5-IJ.md','gpu-summary.md'),(s/'WORKFLOW.md','report.md')]:
    shutil.copyfile(original,study/name)
