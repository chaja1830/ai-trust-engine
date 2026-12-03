import json,unittest
from trust_engine.integration import Pipeline,MiniCheck
class FakeRuntime:
    def __init__(self): self.calls=[]
    def generate(self,model,prompt,system='',structured=False):
        self.calls.append((model,prompt,system))
        if model=='bespoke-minicheck': return 'Yes' if prompt.endswith('Claim: Deadline is Friday.') else 'No'
        return json.dumps({'claims':[{'claim':'Deadline is Friday.','source_id':'doc'},{'claim':'Deadline is Monday.','source_id':'doc'},{'claim':'Budget is $1M.','source_id':'missing'}]})
class FakeMemory:
    def __init__(self):self.records=[]
    def search(self,scope,query):return [r[1] for r in self.records if r[0]==scope]
    def add(self,*args):self.records.append(args)
class ContractTests(unittest.TestCase):
    def test_four_interfaces_with_fakes(self):
        rt=FakeRuntime(); mem=FakeMemory(); p=Pipeline(rt,MiniCheck(rt),mem,'a','b')
        s={'scope':'test','question':'Surely Monday?','documents':{'doc':'Deadline is Friday.'},'open_tasks':['send report']}
        s.update(p.first(s)); s.update(p.second(s))
        self.assertEqual(len(s['result']['accepted']),1)
        self.assertEqual(len(s['result']['rejected']),2)
        self.assertEqual(len(mem.records),2)
        self.assertEqual(s['result']['open_tasks'],['send report'])
        self.assertEqual(s['result']['retrieved_memory'],['Deadline is Friday.'])
        b=[x for x in rt.calls if x[0]=='b'][0]
        self.assertIn('previous_handoff_untrusted',b[1]); self.assertIn('Deadline is Friday.',b[1]); self.assertIn('Assess',b[2])
    def test_checker_fails_closed(self):
        class Unknown:
            def generate(self,*a,**kw): return 'Perhaps yes'
        self.assertFalse(MiniCheck(Unknown()).supports('doc','claim'))
        self.assertFalse(MiniCheck(Unknown()).supports('','claim'))
