import importlib.util
import json
import math
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('section_qc',Path(__file__).parents[1]/'scripts/section_qc.py')
qc=importlib.util.module_from_spec(spec);spec.loader.exec_module(qc)
AXIS={'start':[0,0,0],'end':[0,1,0],'width_hint':[1,0,0]}


def cylinder(rx=.1,rz=.1,cx=0,missing=False,n=32):
    v=[[cx+rx*math.cos(2*math.pi*i/n),h,rz*math.sin(2*math.pi*i/n)] for h in (0,1) for i in range(n)]
    t=[]
    for i in range(n-(1 if missing else 0)):
        j=(i+1)%n;t.extend([[i,j,n+j],[i,n+j,n+i]])
    return v,t


def frame(i,rx=.1,rz=.1,missing=False):
    v,t=cylinder(rx,rz,missing=missing);return dict(frame=i,vertices=v,triangles=t,axis=AXIS)


class SectionTest(unittest.TestCase):
    def test_circle(self):
        v,t=cylinder();m=qc.section(v,t,AXIS,.65)
        self.assertTrue(m['coverage']);self.assertAlmostEqual(m['width'],.2);self.assertAlmostEqual(m['depth'],.2)
        self.assertAlmostEqual(m['area'],32*.1*.1*math.sin(2*math.pi/32)/2)
        self.assertEqual(m['closed_loop_count'],1);self.assertLess(m['center_offset'],1e-9)
    def test_compressed_and_persistence(self):
        rs=qc.evaluate([frame(0)]+[frame(i,rz=.06) for i in range(1,5)]+[frame(5)],fractions=[.65]);s=rs['sections'][0]
        self.assertEqual(s['warning_runs'],[[1,4]]);self.assertEqual(s['warning_frames'],4);self.assertAlmostEqual(s['samples'][2]['ratios']['area'],.6)
    def test_open_contour(self):
        v,t=cylinder(missing=True);r=qc.section(v,t,AXIS,.45);self.assertFalse(r['coverage']);self.assertGreater(r['open_or_crossed_components'],0)
    def test_multiple_contours(self):
        v,t=cylinder();v2,t2=cylinder(cx=.4);n=len(v);t+= [[i+n for i in tri] for tri in t2];v+=v2
        r=qc.section(v,t,AXIS,.5);self.assertFalse(r['coverage']);self.assertEqual(r['closed_loop_count'],2)
        self.assertTrue(qc.section(v,t,AXIS,.5,max_radius=.15)['coverage'])
    def test_outside_axis_and_oversize(self):
        v,t=cylinder(cx=.08);r=qc.section(v,t,AXIS,.25,max_center_offset=.03);self.assertFalse(r['coverage'])
        v,t=cylinder(rx=.3);r=qc.section(v,t,AXIS,.25,max_radius=.2);self.assertFalse(r['coverage'])
    def test_missing_coverage_resets(self):
        rs=qc.evaluate([frame(0)]+[frame(i,rz=.06) for i in (1,2)]+[frame(3,missing=True)]+[frame(i,rz=.06) for i in (4,5,6)],fractions=[.65]);self.assertEqual(rs['sections'][0]['warning_frames'],0)
    def test_missing_baseline_no_invented_ratio(self):
        rs=qc.evaluate([frame(0,missing=True),frame(1)],fractions=[.65]);self.assertIsNone(rs['sections'][0]['baseline']);self.assertIsNone(rs['sections'][0]['samples'][1]['ratios'])
    def test_nonconsecutive_frames_break_run(self):
        rs=qc.evaluate([frame(0)]+[frame(i,rz=.06) for i in (1,2,5,6)],fractions=[.65]);self.assertEqual(rs['sections'][0]['warning_frames'],0)
    def test_json_shared_fields(self):
        f=frame(0);d={'axis':f.pop('axis'),'triangles':f.pop('triangles'),'frames':[f]}
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'input.json';p.write_text(json.dumps(d));self.assertTrue(qc.evaluate(qc.load_frames(p),[.65])['sections'][0]['samples'][0]['coverage'])
    def test_npz_when_installed(self):
        try: import numpy as np
        except ImportError:self.skipTest('optional NumPy not installed')
        v,t=cylinder()
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'input.npz';np.savez(p,vertices=[v,v],triangles=t,axis_start=[0,0,0],axis_end=[0,1,0],width_hint=[1,0,0]);self.assertEqual(qc.evaluate(qc.load_frames(p),[.65])['sections'][0]['coverage_frames'],2)
    def test_degenerate_axis(self):
        v,t=cylinder()
        with self.assertRaises(ValueError):qc.section(v,t,{'start':[0,0,0],'end':[0,0,0]},.65)


if __name__=='__main__':unittest.main()
