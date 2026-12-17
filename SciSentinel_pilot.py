"""SciSentinel exploratory pilot: run with Python 3.11+ and numpy/scipy.
Historical faulty values are replayed from public issue reports (not old binaries).
Test assertions are deliberately authored fixtures, not actual LLM-generated tests.
All independently derived references apply only to the documented inputs.
No external code is downloaded or executed; no files are modified by this script.
Usage: python SciSentinel_pilot.py [--json]
"""
import argparse, cmath, json, math, time, unittest
from dataclasses import dataclass, asdict
from fractions import Fraction
import numpy as np
import scipy
from scipy.stats import hypergeom, nbinom
from scipy.special import hyp1f1

def hyp_series(a,b,z):
    # Independent Taylor recurrence; only used on small |z| where convergence is quick.
    term = total = 1+0j
    for k in range(1,201):
        term *= (a+k-1)*z/((b+k-1)*k)
        total += term
        if abs(term) < 1e-16: return total
    raise ArithmeticError('series failed to converge')

def close(a,b):
    if a is None or b is None: return False
    if isinstance(a,tuple) or isinstance(b,tuple):
        return isinstance(a,tuple) and isinstance(b,tuple) and len(a)==len(b) and all(close(x,y) for x,y in zip(a,b))
    return cmath.isclose(complex(a),complex(b),rel_tol=1e-10,abs_tol=1e-12)

@dataclass(frozen=True)
class Case:
    id: str
    old: object
    new: object
    expected: object
    ref_old: object
    ref_new: object
    approved_change: bool
    source: str
    truth: str

def fixtures():
    # Historical observations, corrected behavior executed using installed SciPy.
    values=[('hypergeom',371.8787282051282,float(hypergeom.mean(390000,370000,12000)),float(Fraction(370000*12000,390000)),'https://github.com/scipy/scipy/issues/18511'),
            ('hyp1f1',1+0j,complex(hyp1f1(-.25,.5,1+2j)),hyp_series(-.25,.5,1+2j),'https://github.com/scipy/scipy/issues/20797'),
            ('nbinom',(1e100,0.0),tuple(map(float,nbinom.interval(.9,10,1))),(0.,0.),'https://github.com/scipy/scipy/issues/10317')]
    out=[]
    for name,wrong,right,ref,src in values:
        assert close(right,ref) and not close(wrong,ref), name
        out.extend([Case(name+'_fix',wrong,right,wrong,ref,ref,False,src,'FAULT_ENFORCING_TEST'),
                    Case(name+'_regression',right,wrong,right,ref,ref,False,src,'CODE_REGRESSION'),
                    Case(name+'_stable',right,right,right,ref,ref,False,src,'NO_CONFLICT'),
                    Case(name+'_unverified',wrong,right,wrong,None,None,False,src,'REVIEW_REQUIRED')])
    # NumPy 2 deliberately changed the specification for complex sign.
    z=3-4j; old=1+0j; new=complex(np.sign(z)); ref=z/abs(z)
    src='https://numpy.org/doc/stable/reference/generated/numpy.sign.html'
    out.extend([Case('sign_migration',old,new,old,old,ref,True,src,'SPEC_MIGRATION'),Case('sign_unapproved',old,new,old,old,ref,False,src,'REVIEW_REQUIRED')])
    # Both wrong values differ; a stale test from one invalid variant shouldn't be refreshed.
    out.append(Case('third_wrong',2.,3.,2.,1.,1.,False,'synthetic negative control','REVIEW_REQUIRED'))
    return out

def gate(c):
    """Only suggest changing an expected value if new result matches trusted evidence.
    This uses manually reviewed reference and approval metadata; no inferred authority.
    """
    if c.ref_old is None or c.ref_new is None: return 'REVIEW_REQUIRED',None
    same=close(c.ref_old,c.ref_new)
    if not same and not c.approved_change: return 'REVIEW_REQUIRED',None
    if not same and c.approved_change and close(c.old,c.ref_old) and close(c.new,c.ref_new) and close(c.expected,c.ref_old):
        return 'SPEC_MIGRATION',c.ref_new
    if not same: return 'REVIEW_REQUIRED',None
    if close(c.new,c.ref_new) and not close(c.old,c.ref_old) and close(c.expected,c.old): return 'FAULT_ENFORCING_TEST',c.ref_new
    if close(c.old,c.ref_old) and not close(c.new,c.ref_new) and close(c.expected,c.ref_old): return 'CODE_REGRESSION',None
    if close(c.old,c.ref_old) and close(c.new,c.ref_new) and close(c.expected,c.ref_new): return 'NO_CONFLICT',None
    return 'REVIEW_REQUIRED',None

def ordinary(c): return 'NO_CONFLICT' if close(c.new,c.expected) else 'CODE_REGRESSION'
def blind_update(c): return None if close(c.new,c.expected) else c.new

def reference_only(c):
    # Stronger comparator: reference for the new version, but no version/approval metadata.
    if c.ref_new is None: return 'REVIEW_REQUIRED',None
    if close(c.new,c.ref_new) and not close(c.expected,c.ref_new): return 'FAULT_ENFORCING_TEST',c.ref_new
    if not close(c.new,c.ref_new) and close(c.expected,c.ref_new): return 'CODE_REGRESSION',None
    if close(c.new,c.ref_new) and close(c.expected,c.ref_new): return 'NO_CONFLICT',None
    return 'REVIEW_REQUIRED',None

def assess():
    start=time.perf_counter(); rows=[]
    for c in fixtures():
        verdict,suggestion=gate(c); baseline,base_patch=reference_only(c)
        permitted=c.truth in ('FAULT_ENFORCING_TEST','SPEC_MIGRATION')
        blind=blind_update(c)
        rows.append(dict(case=c.id,source=c.source,truth=c.truth,ordinary=ordinary(c),reference_only=baseline,gate=verdict,gate_patch=repr(suggestion),blind_patch=repr(blind),reference_patch=repr(base_patch),gate_unsafe=suggestion is not None and (not permitted or not close(suggestion,c.ref_new)),blind_unsafe=blind is not None and (not permitted or not close(blind,c.ref_new)),reference_unsafe=base_patch is not None and (not permitted or not close(base_patch,c.ref_new)),input_old=repr(c.old),input_new=repr(c.new),oracle=repr(c.expected),reference_old=repr(c.ref_old),reference_new=repr(c.ref_new)))
    return dict(python=__import__('sys').version.split()[0],numpy=np.__version__,scipy=scipy.__version__,n=len(rows),gate_correct=sum(x['truth']==x['gate'] for x in rows),ordinary_correct=sum(x['truth']==x['ordinary'] for x in rows),reference_correct=sum(x['truth']==x['reference_only'] for x in rows),blind_unsafe=sum(x['blind_unsafe'] for x in rows),reference_unsafe=sum(x['reference_unsafe'] for x in rows),gate_unsafe=sum(x['gate_unsafe'] for x in rows),gate_suggestions=sum(x['gate_patch']!='None' for x in rows),seconds=time.perf_counter()-start,rows=rows)

class TestPilot(unittest.TestCase):
    def test_historical_current_outputs(self): self.assertEqual(len(fixtures()),15)
    def test_no_unapproved_patch(self): self.assertEqual(assess()['gate_unsafe'],0)
    def test_controlled_labels(self): self.assertEqual(assess()['gate_correct'],15)
    def test_no_reference_abstains(self): self.assertEqual(gate(fixtures()[3]),('REVIEW_REQUIRED',None))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--json',action='store_true');p.add_argument('--test',action='store_true');args=p.parse_args()
    if args.test: unittest.main(argv=['pilot'],verbosity=2)
    else:
        results=assess()
        if args.json: print(json.dumps(results,indent=2))
        else:
            for k,v in results.items():
                if k!='rows':print(f'{k}: {v}')
            for r in results['rows']:print(r['case'], r['gate'], r['reference_only'])
