#!/usr/bin/env python3
"""Read only declared evidence files and compare their bytes to the recorded baseline."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

DENIED={'.env','auth.json','credentials.json','id_rsa','id_ed25519'}
def safe_path(root, relative):
    p=Path(relative)
    if p.is_absolute() or '..' in p.parts or any(part in DENIED or part.startswith('.env.') for part in p.parts):
        raise ValueError('unsafe or credential-like evidence path')
    resolved=(root/p).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ValueError('path leaves repository, including via symlink')
    return resolved

def inspect(root,ledger):
    root=Path(root).resolve()
    results=[]
    for e in ledger['evidence']:
        try:
            path=safe_path(root,e['path'])
            if not path.is_file():
                results.append({'id':e['id'],'path':e['path'],'status':'missing'})
                continue
            content=path.read_bytes()
            actual=hashlib.sha256(content).hexdigest()
            symbol_found=e['symbol'] in content.decode('utf-8')
            results.append({'id':e['id'],'path':e['path'],'status':'match' if actual==e['sha256'] and symbol_found else 'changed','actual_sha256':actual,'symbol_found':symbol_found})
        except (OSError,ValueError,UnicodeError) as exc:
            results.append({'id':e['id'],'path':e['path'],'status':'error','error':str(exc)})
    head=None
    if (root/'.git').exists():
        result=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True,check=False)
        if result.returncode==0: head=result.stdout.strip()
    return {'baseline_commit':ledger['baseline']['commit'],'local_head':head,'head_matches':head==ledger['baseline']['commit'] if head else None,'ok':all(r['status']=='match' for r in results) and (not head or head==ledger['baseline']['commit']),'files':results,'scope':'Byte/symbol check only; absent .git cannot independently prove archive provenance; does not inspect call wiring or execute application tests'}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo-root',type=Path,required=True)
    p.add_argument('--ledger',type=Path,default=Path(__file__).resolve().parents[1]/'assets/evidence-ledger.json')
    p.add_argument('--check',action='store_true',help='Exit nonzero on changed/missing evidence or mismatched git HEAD')
    a=p.parse_args()
    report=inspect(a.repo_root,json.loads(a.ledger.read_text(encoding='utf-8')))
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 1 if a.check and not report['ok'] else 0
if __name__=='__main__': raise SystemExit(main())
