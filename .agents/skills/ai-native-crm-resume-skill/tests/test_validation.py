import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from validate_package import ValidationError, validate_data, validate_selection, validate_package, validate_resume_text
from snapshot_evidence import inspect, safe_path

def data():
    bank=json.loads((ROOT/'assets/candidate-bank.json').read_text())
    ledger=json.loads((ROOT/'assets/evidence-ledger.json').read_text())
    sel=json.loads((ROOT/'samples/fullstack.selection.json').read_text())
    return bank,ledger,sel
class ValidationTests(unittest.TestCase):
    def test_package_drafts_validate(self):
        self.assertTrue(validate_package(ROOT)['ok'])
    def test_formal_requires_ownership(self):
        b,l,s=data()
        with self.assertRaisesRegex(ValidationError,'ownership'):
            validate_selection(s,*validate_data(b,l),stage='final')
    def test_owner_name_is_not_contribution(self):
        b,l,s=data(); s['bullets'][0]['ownership_claim_ids']=['repo-owner']
        l['ownership_claims']=[{'id':'repo-owner','kind':'ownership','status':'confirmed','statement':'I own the repository'}]
        with self.assertRaisesRegex(ValidationError,'user_verbatim'):
            validate_selection(s,*validate_data(b,l),stage='final')
    def test_confirmed_scope_still_must_cover_selection(self):
        b,l,s=data(); ids=['FS01']
        l['ownership_claims']=[{'id':'O1','kind':'ownership','status':'confirmed','statement':'仅测试用合成确认','user_verbatim':'测试 fixture，不是真实用户贡献','source':'synthetic-test-only','confirmed_at':'2026-10-04','candidate_ids':ids}]
        for x in s['bullets']: x['ownership_claim_ids']=['O1']
        s['introduction']['ownership_claim_ids']=['O1']
        with self.assertRaisesRegex(ValidationError,'scope'):
            validate_selection(s,*validate_data(b,l),stage='final')
    def test_positive_synthetic_ownership_not_persisted(self):
        b,l,s=data(); ids=[x for bullet in s['bullets'] for x in bullet['candidate_ids']]
        l['ownership_claims']=[{'id':'O1','kind':'ownership','status':'confirmed','statement':'合成测试','user_verbatim':'仅测试 fixture','source':'synthetic-test-only','confirmed_at':'2026-10-04','candidate_ids':ids}]
        for x in s['bullets']: x['ownership_claim_ids']=['O1']
        s['introduction']['ownership_claim_ids']=['O1']
        self.assertEqual(validate_selection(s,*validate_data(b,l),stage='final')['stage'],'final')
    def test_no_fixed_bullet_count(self):
        b,l,s=data(); s['bullets']=s['bullets'][:1]; s['scope_kind']='subsystem'; s['declared_scope']='仅选定子模块'
        self.assertEqual(validate_selection(s,*validate_data(b,l))['bullets'],1)
    def test_backend_is_not_third_output_role(self):
        b,l,s=data(); s['role']='backend'
        with self.assertRaisesRegex(ValidationError,'only agent/fullstack'):
            validate_selection(s,*validate_data(b,l))
    def test_whole_project_cannot_drop_evo(self):
        b,l,s=data(); s['bullets']=[x for x in s['bullets'] if x['agent_layer']!='evo']
        with self.assertRaisesRegex(ValidationError,'data/harness/evo coverage'):
            validate_selection(s,*validate_data(b,l))
    def test_fullstack_cannot_be_agent_with_renamed_title(self):
        b,l,s=data(); s['bullets']=[x for x in s['bullets'] if x['agent_layer']!='delivery']
        with self.assertRaisesRegex(ValidationError,'delivery increment'):
            validate_selection(s,*validate_data(b,l))
    def test_pure_agent_rejects_deployment_bullet(self):
        b,l,s=data(); s['role']='agent'; s['scope_kind']='subsystem'
        s['bullets']=[x for x in s['bullets'] if x['agent_layer']=='delivery']
        with self.assertRaisesRegex(ValidationError,'pure Agent'):
            validate_selection(s,*validate_data(b,l))
    def test_subsystem_scope_must_be_declared(self):
        b,l,s=data(); s['scope_kind']='subsystem'; s.pop('declared_scope')
        with self.assertRaisesRegex(ValidationError,'declared_scope'):
            validate_selection(s,*validate_data(b,l))
    def test_selected_external_memory_cannot_be_hidden_as_generic_service(self):
        b,l,s=data(); s['scope_kind']='subsystem'; s['bullets']=s['bullets'][:1]
        x=s['bullets'][0]; x['candidate_ids']=['AG08']; x['claim_ids']=['T-AG08']; x['agent_layer']='data'
        next(c for c in b['candidates'] if c['id']=='AG08')['resume_named_integrations']=['Mem0']
        x['text']='**'+x['summary_title']+'**：通过外部记忆服务组织客户信息。'
        with self.assertRaisesRegex(ValidationError,'Mem0 must be named'):
            validate_selection(s,*validate_data(b,l))
        x['text']='**'+x['summary_title']+'**：以 SQL 为确认事实权威，由 Mem0 辅助排序。'
        self.assertEqual(validate_selection(s,*validate_data(b,l))['bullets'],1)
    def test_unknown_claim_rejected(self):
        b,l,s=data();s['bullets'][0]['claim_ids']=['T-NOT-REAL']
        with self.assertRaisesRegex(ValidationError,'unknown technical'):
            validate_selection(s,*validate_data(b,l))
    def test_no_evidence_rejected(self):
        b,l,s=data();l['technical_claims'][0]['evidence_ids']=[]
        with self.assertRaisesRegex(ValidationError,'empty'):validate_data(b,l)
    def test_historical_report_alone_insufficient(self):
        b,l,s=data();l['technical_claims'][0]['evidence_ids']=['E50']
        with self.assertRaisesRegex(ValidationError,'code source'):validate_data(b,l)
    def test_duplicate_candidate_rejected(self):
        b,l,s=data();b['candidates'].append(copy.deepcopy(b['candidates'][0]))
        with self.assertRaisesRegex(ValidationError,'duplicate'):validate_data(b,l)
    def test_unmeasured_percentage_rejected(self):
        b,l,s=data();s['bullets'][0]['text']+=' 提升效率80%'
        with self.assertRaisesRegex(ValidationError,'percentage'):
            validate_selection(s,*validate_data(b,l))
    def test_incomplete_metric_rejected(self):
        b,l,s=data();l['quantitative_claims']=[{'id':'M1','value':80}];s['bullets'][0]['metric_ids']=['M1']
        with self.assertRaisesRegex(ValidationError,'metric M1 needs'):
            validate_selection(s,*validate_data(b,l))
    def test_out_of_file_claim_range_rejected(self):
        b,l,s=data(); l['evidence'][0]['claim_line_ranges']=[[1,999999]]
        with self.assertRaisesRegex(ValidationError,'claim line range'):validate_data(b,l)
    def test_backend_architecture_cannot_be_omitted(self):
        b,l,s=data();b['primary_groups'].pop('backend')
        with self.assertRaisesRegex(ValidationError,'include agent and backend'):validate_data(b,l)
    def test_tradeoff_required_for_candidates(self):
        b,l,s=data();b['candidates'][0]['architecture_review'].pop('tradeoff')
        with self.assertRaisesRegex(ValidationError,'tradeoff'):validate_data(b,l)
    def test_selection_must_explain_architecture_lens(self):
        b,l,s=data();s.pop('selection_lens')
        with self.assertRaisesRegex(ValidationError,'architecture lens'):validate_selection(s,*validate_data(b,l))
    def test_selection_requires_architecture_axes(self):
        b,l,s=data();s['architecture_axes']=[]
        with self.assertRaisesRegex(ValidationError,'architecture axes'):validate_selection(s,*validate_data(b,l))
    def test_missing_star_result_rejected(self):
        b,l,s=data(); s['bullets'][0]['star_semantics'].pop('result')
        with self.assertRaisesRegex(ValidationError,'STAR result'):
            validate_selection(s,*validate_data(b,l))
    def test_plain_bullet_cannot_bypass_capability_lead(self):
        b,l,s=data(); s['bullets'][0]['text']='仅列技术机制，没有能力摘要。'
        with self.assertRaisesRegex(ValidationError,'bold capability lead'):
            validate_selection(s,*validate_data(b,l))
    def test_actual_markdown_wrong_order_rejected(self):
        b,l,s=data(); text=(ROOT/'samples/fullstack-project-draft.md').read_text()
        first,second=s['bullets'][0]['text'],s['bullets'][1]['text']
        text=text.replace(first,'__TEMP_BULLET__').replace(second,first).replace('__TEMP_BULLET__',second)
        with self.assertRaisesRegex(ValidationError,'bullets/order'):
            validate_resume_text(text,s)
    def test_actual_markdown_missing_background_rejected(self):
        b,l,s=data(); text=(ROOT/'samples/fullstack-project-draft.md').read_text()
        text=text.replace(s['introduction']['text'],'')
        with self.assertRaisesRegex(ValidationError,'background'):
            validate_resume_text(text,s)
    def test_actual_markdown_inflated_result_rejected(self):
        b,l,s=data(); text=(ROOT/'samples/fullstack-project-draft.md').read_text()
        text=text.replace(s['bullets'][0]['text'],s['bullets'][0]['text']+' 已服务大量生产客户。')
        with self.assertRaisesRegex(ValidationError,'bullets/order'):
            validate_resume_text(text,s)
    def test_source_changed_or_missing_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'a.ts').write_text('export const A = 1;')
            e={'id':'e','path':'a.ts','symbol':'A','sha256':hashlib.sha256((p/'a.ts').read_bytes()).hexdigest()}
            ledger={'baseline':{'commit':'a'*40},'evidence':[e]}
            self.assertTrue(inspect(p,ledger)['ok'])
            (p/'a.ts').write_text('export const A = 2;'); self.assertFalse(inspect(p,ledger)['ok'])
            (p/'a.ts').unlink();self.assertEqual(inspect(p,ledger)['files'][0]['status'],'missing')
    def test_secret_and_escape_paths_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            for value in ['../a','.env','.env.local','auth.json','/etc/passwd']:
                with self.assertRaises(ValueError):safe_path(Path(d),value)
if __name__=='__main__':unittest.main()
