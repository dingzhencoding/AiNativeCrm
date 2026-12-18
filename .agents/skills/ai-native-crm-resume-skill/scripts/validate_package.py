#!/usr/bin/env python3
"""Validate a portable CRM resume package. Standard library only; no network."""
from __future__ import annotations
import argparse
import datetime as dt
import json
from pathlib import Path
import re
import sys

class ValidationError(ValueError):
    pass

def need(value, message):
    if not value:
        raise ValidationError(message)

def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ValidationError(f'{path}: cannot read JSON: {exc}') from exc

def by_id(items, label):
    need(isinstance(items, list), f'{label}: expected list')
    result = {}
    for item in items:
        need(isinstance(item, dict) and isinstance(item.get('id'), str) and item['id'], f'{label}: missing id')
        need(item['id'] not in result, f'{label}: duplicate id {item["id"]}')
        result[item['id']] = item
    return result

def validate_data(bank, ledger):
    need(bank.get('schema_version') == ledger.get('schema_version') == 1, 'unsupported schema_version')
    baseline = ledger.get('baseline', {})
    commit = baseline.get('commit', '')
    need(re.fullmatch(r'[a-f0-9]{40}', commit), 'baseline: full commit required')
    evidence = by_id(ledger.get('evidence'), 'evidence')
    claims = by_id(ledger.get('technical_claims'), 'technical claims')
    ownership = by_id(ledger.get('ownership_claims'), 'ownership claims')
    metrics = by_id(ledger.get('quantitative_claims'), 'metrics')
    candidates = by_id(bank.get('candidates'), 'candidates')
    need(candidates, 'candidate bank must not be empty')
    groups=bank.get('primary_groups',{})
    need(set(groups) >= {'agent','backend'},'primary architecture groups must include agent and backend')
    for family in ('agent','backend'):
        need(groups[family] and set(groups[family]) <= candidates.keys(),f'{family}: invalid primary candidate group')
        for cid in groups[family]:
            need(candidates[cid].get('default_priority')=='architecture_primary' and candidates[cid].get('architecture_family')==family,f'{cid}: incorrect primary architecture family')
    for id, e in evidence.items():
        path = Path(e.get('path', ''))
        need(e.get('path') and not path.is_absolute() and '..' not in path.parts, f'{id}: unsafe evidence path')
        need(e.get('symbol') and e.get('observed_at') and e.get('scope'), f'{id}: incomplete anchor')
        need(re.fullmatch(r'[a-f0-9]{64}', e.get('sha256','')), f'{id}: SHA-256 required')
        need(e.get('commit') == commit, f'{id}: evidence commit differs from baseline')
        need(isinstance(e.get('line_start'),int) and isinstance(e.get('line_end'),int) and 0 < e['line_start'] <= e['line_end'], f'{id}: invalid lines')
        for span in e.get('claim_line_ranges', []):
            need(isinstance(span,list) and len(span)==2 and all(isinstance(x,int) for x in span) and e['line_start'] <= span[0] <= span[1] <= e['line_end'],f'{id}: invalid claim line range')
    for id,c in claims.items():
        need(c.get('kind')=='technical' and c.get('status')=='verified_code', f'{id}: unverified technical claim')
        need(c.get('statement') and c.get('limitations'), f'{id}: statement and limitations required')
        need(c.get('evidence_ids'), f'{id}: evidence is empty')
        for eid in c['evidence_ids']:
            need(eid in evidence, f'{id}: unknown evidence {eid}')
        need(any(evidence[eid]['kind']=='source' for eid in c['evidence_ids']),f'{id}: code source required; historical report alone is insufficient')
    for id,c in candidates.items():
        for key in ('title','business_constraint','decision','mechanism','engineering_result','project_level_bullet','limitations'):
            need(isinstance(c.get(key),str) and c[key].strip(), f'{id}: {key} required')
        need(c.get('roles') and set(c['roles']) <= {'fullstack','agent'}, f'{id}: invalid roles; only agent/fullstack are supported')
        need(c.get('evidence_ids'), f'{id}: evidence is empty')
        need('T-'+id in claims, f'{id}: missing technical claim T-{id}')
        need(set(c['evidence_ids']) <= evidence.keys(), f'{id}: unknown evidence')
        need(set(c.get('related_candidate_ids',[])) <= candidates.keys(), f'{id}: unknown related candidate')
        need(c.get('ownership_status') in {'unconfirmed','confirmed'}, f'{id}: invalid ownership state')
        need(c.get('default_priority') in {'architecture_primary','technical_deep_dive','supporting','lower_priority_unless_jd_specific'},f'{id}: invalid default priority')
        review=c.get('architecture_review',{})
        for key in ('decision_depth','tradeoff','invariant','failure_semantics','evidence_depth'):
            need(isinstance(review.get(key),str) and review[key].strip(),f'{id}: architecture review needs {key}')
    return candidates, claims, ownership, metrics

def check_ownership(ids, ownership, candidate_ids, context):
    need(ids, f'{context}: final requires user-confirmed ownership')
    covered = set()
    for id in ids:
        need(id in ownership, f'{context}: unknown ownership {id}')
        o=ownership[id]
        need(o.get('kind')=='ownership' and o.get('status')=='confirmed', f'{context}: ownership {id} not confirmed')
        for key in ('statement','user_verbatim','source','confirmed_at'):
            need(isinstance(o.get(key),str) and o[key].strip(),f'{context}: ownership {id} needs {key}')
        try:
            dt.datetime.fromisoformat(o['confirmed_at'].replace('Z','+00:00'))
        except ValueError as exc:
            raise ValidationError(f'{id}: invalid confirmed_at') from exc
        need(o.get('candidate_ids'),f'{id}: scope must identify candidates')
        covered.update(o['candidate_ids'])
    need(set(candidate_ids) <= covered, f'{context}: ownership does not cover selected candidate scope')

def check_metrics(ids, metrics, context):
    for id in ids:
        need(id in metrics,f'{context}: unknown metric {id}')
        m=metrics[id]
        for key in ('value','unit','method','environment','measured_at','baseline','raw_source','scope'):
            need(m.get(key) is not None and m.get(key) != '', f'{context}: metric {id} needs {key}')

def validate_selection(selection, candidates, claims, ownership, metrics, stage=None):
    stage=stage or selection.get('stage')
    need(stage in {'draft','final'}, 'selection: invalid stage')
    need(selection.get('role') in {'fullstack','agent'}, 'selection: invalid role; only agent/fullstack are supported')
    scope_kind=selection.get('scope_kind')
    need(scope_kind in {'whole_project','subsystem'}, 'selection: scope_kind required')
    need(isinstance(selection.get('declared_scope'),str) and selection['declared_scope'].strip(), 'selection: declared_scope required')
    need(selection.get('title'), 'selection: title required')
    need(selection.get('writing_contract') == 'star-v1', 'selection: STAR writing contract required')
    need(selection.get('selection_lens') and selection.get('selection_rationale'),'selection: architecture lens and rationale required')
    need(isinstance(selection.get('architecture_axes'),list) and selection['architecture_axes'],'selection: architecture axes required')
    bullets=selection.get('bullets')
    need(isinstance(bullets,list) and bullets, 'selection: at least one bullet required; no fixed count')
    selected=set()
    summaries=set()
    layers=set()
    for n,b in enumerate(bullets,1):
        context=f'bullet {n}'
        layer=b.get('agent_layer')
        need(layer in {'data','harness','evo','product','delivery'}, f'{context}: invalid agent_layer')
        need(selection['role']!='agent' or layer in {'data','harness','evo'}, f'{context}: pure Agent must not include product/delivery')
        layers.add(layer)
        need(b.get('text') and b.get('narrative_role'),f'{context}: text/narrative_role required')
        summary=b.get('summary_title')
        need(isinstance(summary,str) and summary.strip(),f'{context}: capability summary required')
        need(summary not in summaries,f'{context}: duplicate capability summary')
        summaries.add(summary)
        need(b['text'].startswith('**'+summary+'**：'),f'{context}: bold capability lead must match summary')
        need(b.get('dominant_signal') in {'artifact','architecture_decision','failure_handling','verification','workflow','measurable_result'},f'{context}: invalid dominant signal')
        star=b.get('star_semantics',{})
        for field in ('situation','task','action','result'):
            need(isinstance(star.get(field),str) and star[field].strip(),f'{context}: STAR {field} required')
        anchors=b.get('implementation_anchors')
        need(isinstance(anchors,list) and len(anchors)>=2 and all(isinstance(a,str) and a.strip() for a in anchors),f'{context}: at least two concrete implementation anchors required')
        cids=b.get('candidate_ids',[])
        tids=b.get('claim_ids',[])
        need(cids and tids,f'{context}: candidates and technical claims required')
        need(set(cids) <= candidates.keys(),f'{context}: unknown candidate')
        need(all(selection['role'] in candidates[cid]['roles'] for cid in cids),f'{context}: candidate not eligible for selected role')
        for cid in cids:
            explicit_layer=candidates[cid].get('agent_layer')
            need(not explicit_layer or explicit_layer==layer,f'{context}: layer conflicts with candidate {cid}')
            for name in candidates[cid].get('resume_named_integrations',[]):
                need(re.search(re.escape(name),b['text'],re.I),f'{context}: selected integration {name} must be named in resume')
        need(set(tids) <= claims.keys(),f'{context}: unknown technical claim')
        need({'T-'+id for id in cids} <= set(tids),f'{context}: selected candidate claim missing')
        selected.update(cids)
        for id in cids:
            need(candidates[id]['implementation']=='implemented_limited',f'{context}: implementation not eligible')
        mids=b.get('metric_ids',[])
        if re.search(r'\d+(?:\.\d+)?\s*[%％]',b['text']):
            need(mids, f'{context}: percentage requires measured metric')
        check_metrics(mids,metrics,context)
        if stage=='final':
            check_ownership(b.get('ownership_claim_ids',[]),ownership,cids,context)
    if scope_kind=='whole_project':
        need({'data','harness','evo'} <= layers,'selection: whole project requires data/harness/evo coverage')
        need(selection['role']!='fullstack' or 'delivery' in layers,'selection: whole AI fullstack requires delivery increment')
    intro=selection.get('introduction',{})
    need(intro.get('text') and intro.get('claim_ids'), 'introduction: text and scope claims required')
    need(set(intro['claim_ids']) <= claims.keys(),'introduction: unknown technical claim')
    if stage=='final':
        scope={id.removeprefix('T-') for id in intro['claim_ids']}
        check_ownership(intro.get('ownership_claim_ids',[]),ownership,scope,'introduction')
    else:
        need(selection.get('contribution_note'),'draft: contribution limitation required outside body')
    return {'stage':stage,'bullets':len(bullets),'candidates':len(selected)}

def validate_resume_text(text, selection):
    """Check the delivered artifact, not just its accompanying selection JSON."""
    lines=[line.strip() for line in text.splitlines() if line.strip()]
    need(lines, 'resume: empty document')
    need(re.sub(r'^#{1,6}\s*','',lines[0])==selection['title'],'resume: title differs from selection')
    need(not re.search(r'^\s*(?:\*\*)?技术栈(?:\*\*)?\s*[:：]',text,re.M),'resume: separate technology stack is not paste-ready')
    need(not re.search(r'^(?:S|T|A|R|Situation|Task|Action|Result)\s*[:：]',text,re.M),'resume: STAR labels must stay in review metadata')
    bullet_positions=[i for i,line in enumerate(lines) if line.startswith('- ')]
    need(bullet_positions, 'resume: bullets required')
    background='\n'.join(lines[1:bullet_positions[0]])
    need(background==selection['introduction']['text'],'resume: project background differs from selection or is missing')
    actual=[lines[i][2:] for i in bullet_positions]
    expected=[b['text'] for b in selection['bullets']]
    need(actual==expected,'resume: delivered bullets/order differ from selection')
    return {'background_matches':True,'bullet_order_matches':True,'bullets':len(actual)}

def check_links(root):
    # Inline links only. Inline-code paths are navigation hints, not Markdown links.
    for path in root.rglob('*.md'):
        text=path.read_text(encoding='utf-8')
        for target in re.findall(r'\[[^\n]+?\]\(([^\s)]+)\)',text):
            if re.match(r'^[a-zA-Z][a-zA-Z0-9+.-]*:',target) or target.startswith('#'):
                continue
            target=target.split('#',1)[0]
            resolved=(path.parent/target).resolve()
            need(resolved.is_relative_to(root.resolve()),f'{path.name}: link escapes package')
            need(resolved.exists(),f'{path.name}: missing linked resource {target}')

def validate_package(root, selection_path=None, stage=None, resume_path=None):
    root=Path(root)
    skill=(root/'SKILL.md').read_text(encoding='utf-8')
    match=re.match(r'\A---\n(.*?)\n---\n',skill,re.S)
    need(match,'SKILL.md: YAML frontmatter required')
    fields={k:v.strip() for k,v in re.findall(r'^(name|description):\s*(.+)$',match.group(1),re.M)}
    need(fields.get('name')=='ai-native-crm-resume-skill','invalid skill name')
    need(fields.get('description'),'description required')
    check_links(root)
    objects=validate_data(read_json(root/'assets/candidate-bank.json'),read_json(root/'assets/evidence-ledger.json'))
    state_ledger=read_json(root/'assets/implementation-state-ledger.json')
    evidence_ids={e['id'] for e in read_json(root/'assets/evidence-ledger.json')['evidence']}
    states=by_id(state_ledger.get('states'), 'implementation states')
    for sid,state in states.items():
        need(set(state.get('evidence_ids',[])) <= evidence_ids, f'{sid}: unknown state evidence')
        for key in ('implementation','wiring','tested','demo','integration','business_acceptance','ownership','planned_or_missing'):
            need(state.get(key),f'{sid}: missing state dimension {key}')
    paths=[Path(selection_path)] if selection_path else sorted((root/'samples').glob('*.selection.json'))
    need(not resume_path or selection_path,'resume: --selection is required with --resume')
    results=[]
    for path in paths:
        selection=read_json(path)
        results.append({'file':path.name,**validate_selection(selection,*objects,stage=stage)})
        md=Path(resume_path) if resume_path else root/'samples'/f'{selection["role"]}-project-draft.md' if not selection_path else None
        if md:
            results[-1]['delivered_resume']=validate_resume_text(md.read_text(encoding='utf-8'),selection)
    return {'ok':True,'candidate_count':len(objects[0]),'technical_claim_count':len(objects[1]),'selections':results,'scope':'Package structure only; no CRM application test, semantic proof or ownership verification performed'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',nargs='?',default=str(Path(__file__).resolve().parents[1]))
    p.add_argument('--selection',type=Path)
    p.add_argument('--stage',choices=['draft','final'])
    p.add_argument('--resume',type=Path,help='Actual paste-ready Markdown; requires --selection; validates background and bullet order')
    a=p.parse_args()
    try:
        print(json.dumps(validate_package(a.root,a.selection,a.stage,a.resume),ensure_ascii=False,indent=2))
        return 0
    except (ValidationError,OSError,KeyError,TypeError) as exc:
        print(f'VALIDATION FAILED: {exc}',file=sys.stderr)
        return 1
if __name__=='__main__':
    raise SystemExit(main())
