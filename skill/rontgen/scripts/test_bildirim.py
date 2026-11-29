import copy,json,tempfile,unittest
from pathlib import Path
from bildirim import validate,panel

def fixture():
    bi={'tr':'Özet','en':'Summary'}
    r={'name':'main','type_dependencies':['Prop'],'proof_dependencies':['helper'],'source_mapping':{},
       'evidence':{'export':'example','type_expr_id':1,'value_expr_id':2,'reader':'reader.py','reader_sha256':'test'},
       'explanation':{'summary':bi,'role':bi,'open_question':bi,'inputs':'','output':'Prop','tier':'H','review':'author-only'},
       'next_reading':['helper']}
    return {'schema_version':1,'updated':'2026-11-28','source_commit':'test',
            'export':{'sha256':'test','lean':'test','format':'3.1.0','hash_verified':False,'url':'example'},
            'verification':{'kernel_rechecked':False,'source_semantic_equivalence':'not-checked','tactic_trace':False,'second_reader':'not-performed'},
            'coverage':{'queried_declarations':1,'source_matches':0,'reading_ledger_date':'2026-11-26'},
            'declarations':[r],'edges':[{'from':'main','to':'Prop','kind':'type','evidence':'export-direct-reference'},
                     {'from':'main','to':'helper','kind':'proof','evidence':'export-direct-reference'}],
            'frontier':['Prop','helper']}
class DeclarationTests(unittest.TestCase):
    def test_valid(self): self.assertEqual(validate(fixture())['coverage']['queried_declarations'],1)
    def test_missing_edge(self):
        d=fixture();d['edges'].pop()
        with self.assertRaises(ValueError):validate(d)
    def test_wrong_edge_kind(self):
        d=fixture();d['edges'][0]['kind']='proof'
        with self.assertRaises(ValueError):validate(d)
    def test_frontier(self):
        d=fixture();d['frontier']=[]
        with self.assertRaises(ValueError):validate(d)
    def test_count(self):
        d=fixture();d['coverage']['source_matches']=1
        with self.assertRaises(ValueError):validate(d)
    def test_missing_evidence(self):
        d=fixture();del d['declarations'][0]['evidence']
        with self.assertRaises(ValueError):validate(d)
    def test_unknown_version(self):
        d=fixture();d['schema_version']=2
        with self.assertRaises(ValueError):validate(d)
    def test_embed_escape_and_dynamic_count(self):
        d=fixture();d['declarations'][0]['explanation']['summary']['tr']='</script><script>alert(1)</script>'
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'lean-export';p.mkdir();(p/'bildirimler.json').write_text(json.dumps(d),encoding='utf-8')
            h=panel(tmp,'tr');self.assertNotIn('<script>alert',h);self.assertIn('1 bildirim / declarations',h)
    def test_absent_input(self):self.assertEqual(panel(None,'tr'),'')
    def _with_transitions(self,route):
        card={'id':'a','title':{'tr':'A','en':'A'},'inputs':'i','result':'r','reason':{'tr':'n','en':'n'},'open':{'tr':'o','en':'o'},
              'source':{'path':'src/A.lean','line':1,'sha256':'x'},'evidence':'e','review':'author-only'}
        t={'schema_version':1,'title':{'tr':'T','en':'T'},'status':{'tr':'S','en':'S'},'cards':[card,dict(card,id='b')],'route':route}
        tmp=tempfile.TemporaryDirectory();p=Path(tmp.name)/'lean-export';p.mkdir()
        (p/'bildirimler.json').write_text(json.dumps(fixture()),encoding='utf-8');(p/'gecisler.json').write_text(json.dumps(t),encoding='utf-8')
        return tmp
    def test_route_first_with_steps(self):
        tmp=self._with_transitions(['b','a'])
        h=panel(tmp.name,'tr');tmp.cleanup()
        self.assertLess(h.index('id="start"'),h.index('id="math-transitions"'));self.assertLess(h.index('id="math-transitions"'),h.index('id="declarations"'))
        self.assertLess(h.index('id="t-b"'),h.index('id="t-a"'));self.assertIn('Adım 1/2',h);self.assertIn('href="#t-a"',h)
    def test_public_links(self):
        tmp=self._with_transitions(['a'])
        (Path(tmp.name)/'lean-export/yayin-baglantilari.json').write_text(json.dumps(
            {'map':{'lean-export/MATEMATIKSEL-GECIS.md':None},'prefix':{'../lean/':'https://example.org/blob/x/lean/'}}),encoding='utf-8')
        h=panel(tmp.name,'tr')
        self.assertIn('href="https://example.org/blob/x/lean/src/A.lean"',h)
        self.assertNotIn('href="lean-export/MATEMATIKSEL-GECIS.md"',h);self.assertNotIn('href="../lean/',h)
        (Path(tmp.name)/'lean-export/yayin-baglantilari.json').write_text(json.dumps({'map':{'x':'file:///C:/secret'}}),encoding='utf-8')
        with self.assertRaises(ValueError):panel(tmp.name,'tr')
        tmp.cleanup()
    def test_route_without_declarations(self):
        tmp=self._with_transitions(['b','a'])
        (Path(tmp.name)/'lean-export/bildirimler.json').unlink()
        p=Path(tmp.name)/'lean-export/gecisler.json';t=json.loads(p.read_text(encoding='utf-8'))
        t['question']={'tr':'Soru Q','en':'Question Q'};t['limits']={'tr':'Sınır L','en':'Limit L'}
        p.write_text(json.dumps(t),encoding='utf-8')
        h=panel(tmp.name,'tr');tmp.cleanup()
        self.assertIn('id="start"',h);self.assertIn('id="math-transitions"',h);self.assertNotIn('id="declarations"',h)
        self.assertIn('Soru Q',h);self.assertIn('Sınır L',h);self.assertNotIn('bildirim sorgulandı',h);self.assertIn('2</b>',h)
    def test_route_unknown_card(self):
        tmp=self._with_transitions(['zzz'])
        with self.assertRaises(ValueError):panel(tmp.name,'tr')
        tmp.cleanup()
if __name__=='__main__':
    import sys
    # tools/ci.py runs every script with --self-test; here that means the unit tests.
    if '--self-test' in sys.argv: sys.argv.remove('--self-test')
    unittest.main()
