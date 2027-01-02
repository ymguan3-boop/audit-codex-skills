import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import h3_motion_derope as h

class H3MotionTests(unittest.TestCase):
    def setUp(self): self.base=h.read_json(h.EXAMPLE)
    def test_real_schema_preserves_all_shared_stage1_and_true_C_graph(self):
        g=h.make_graphs(self.base)
        a,b,c=(g[n][0] for n in 'ABC')
        for k in map(str,range(1,15)):
            if k in a:self.assertEqual(a[k],b[k]);self.assertEqual(a[k],c[k])
        self.assertEqual(c['30']['inputs'],{'images':['14',0],'dilation':2})
        self.assertEqual(c['31']['inputs']['pixels'],['30',0])
        self.assertEqual(c['32']['inputs']['length'],['30',2])
        self.assertEqual(c['33']['inputs']['length'],['30',2])
        self.assertEqual(c['36']['inputs']['latent_image'],['32',0])
        self.assertEqual(c['38']['inputs']['hold_map'],['30',1])
        self.assertEqual(c['39']['inputs']['images'],['38',0])
        self.assertEqual(b['20'],c['20']);self.assertEqual(b['21'],c['21'])
        self.assertEqual(c['20']['inputs']['inject'],.48)
        self.assertEqual(a['6']['inputs']['length'],56)
        self.assertEqual(c['39']['inputs']['fps'],24)
        self.assertNotIn('audio',c['39']['inputs'])
        self.assertNotEqual(c['40']['inputs']['filename_prefix'],a['17']['inputs']['filename_prefix'])
    def test_reject_foreign_models_nodes_and_connections(self):
        for k,field,value in [('1','unet_name','another_model.safetensors'),('8','lora_name','custom.safetensors'),('11','steps',20),('12','noise_seed',-1),('6','length',124),('6','width',1536),('5','image','../secret.png'),('7','image',['2',0]),('17','filename_prefix','../../overwrite')]:
            with self.subTest(k=k,field=field):
                g=copy.deepcopy(self.base);g[k]['inputs'][field]=value
                with self.assertRaises(ValueError):h.make_graphs(g)
        g=copy.deepcopy(self.base);g['70']=h.node('SnapVault')
        with self.assertRaises(ValueError):h.make_graphs(g)
    def test_stage_no_overwrite_and_sha(self):
        self.assertEqual(h.normalized_sha(h.RESOURCE/'__init__.py'),h.NODE_SHA256)
        with tempfile.TemporaryDirectory() as tmp:
            b=Path(tmp).resolve()/'candidate';h.stage(b)
            self.assertTrue((b/'custom_nodes'/'dot-mainodes-reviewed'/'LICENSE').is_file())
            self.assertEqual(h.normalized_sha(b/'custom_nodes'/'dot-mainodes-reviewed'/'__init__.py'),h.NODE_SHA256)
            with self.assertRaises(ValueError):h.stage(b)
    def test_loopback_and_no_proxy(self):
        self.assertEqual(h.base_url(8192),'http://127.0.0.1:8192')
        for i in [8188,0,99999,'8192']:
            with self.assertRaises(ValueError):h.base_url(i)
    def test_provenance_guard(self):
        g=h.make_graphs(self.base); types={v['class_type'] for graph,_ in g.values() for v in graph.values()}
        o={kind:{'python_module':'comfy_extras.fixture'} for kind in types}
        for kind in h.NODES:o[kind]['python_module']='custom_nodes.dot-mainodes-reviewed'
        a=g['A'][0]
        for key,field in [('1','unet_name'),('2','clip_name'),('3','vae_name'),('4','vae_name'),('8','lora_name')]:
            kind=a[key]['class_type']; o[kind].setdefault('input',{}).setdefault('required',{}).setdefault(field,[[],{}])[0].append(a[key]['inputs'][field])
        h.verify_whitelist(o,g)
        for mode in ('foreign_module','bad_provenance','forbidden','missing_model'):
            z=copy.deepcopy(o)
            if mode=='foreign_module':z['Other']={'python_module':'custom_nodes.unreviewed'}
            if mode=='bad_provenance':z['DotH3ExactRecover']['python_module']='custom_nodes.other'
            if mode=='forbidden':z['H3LatentBank']={}
            if mode=='missing_model':z['UNETLoader']['input']['required']['unet_name'][0]=[]
            with self.subTest(mode=mode):
                with self.assertRaises(ValueError):h.verify_whitelist(z,g)

if __name__=='__main__':unittest.main()
