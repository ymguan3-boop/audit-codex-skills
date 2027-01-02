# GPLv3+ restricted calculation-only subset of MatlowAI MAINodes v1.2.27.
# Only local tensor/JSON math, no IO, server routes, runtime patches, subprocess or network.
import json
import torch
import comfy.nested_tensor
from comfy_extras.nodes_minimax_h3 import temporal_shape
class DotH3DeropeSigmas:
 @classmethod
 def INPUT_TYPES(cls): return {'required':{'model':('MODEL',),'sigmas':('SIGMAS',),'inject':('FLOAT',{'default':0.48,'min':0.05,'max':1.0,'step':.01})}}
 RETURN_TYPES=('SIGMAS',); FUNCTION='calculate'; CATEGORY='Dot reviewed MAINodes'
 def calculate(self,model,sigmas,inject):
  start=model.get_model_object('model_sampling').percent_to_sigma(1.0-inject)
  points=[float(start)]+[float(s) for s in sigmas if s<start]
  assert 2<=len(points)<=5 and points[-1]==0.0 and all(a>=b for a,b in zip(points,points[1:])),points
  print('[Dot reviewed MAINodes] sigma tail',points,flush=True)
  return (torch.FloatTensor(points),)
class DotH3UniformSmear:
 @classmethod
 def INPUT_TYPES(cls):return {'required':{'images':('IMAGE',),'dilation':('INT',{'default':2,'min':2,'max':2})}}
 RETURN_TYPES=('IMAGE','STRING','INT');FUNCTION='smear';CATEGORY='Dot reviewed MAINodes'
 def smear(self,images,dilation):
  assert len(images)==56 and dilation==2, 'benchmark fixed 56 frames x2'
  images=images.detach().cpu();n=len(images);holds=[dilation]*n
  target=17*max(2,-(-(sum(holds)-5)//17))+5;holds[-1]+=target-sum(holds)
  assert target==124
  idx=torch.tensor([i for i,h in enumerate(holds) for _ in range(h)])
  print('[Dot reviewed MAINodes] time smear',n,target,flush=True)
  return (images[idx],json.dumps({'holds':holds,'world_len':n}),target)
class DotH3V2VInit:
 @classmethod
 def INPUT_TYPES(cls):return {'required':{'samples':('LATENT',),'length':('INT',{'default':124,'min':124,'max':124})}}
 RETURN_TYPES=('LATENT',);FUNCTION='build';CATEGORY='Dot reviewed MAINodes'
 def build(self,samples,length):
  v=samples['samples'];v=v.tensors[0] if getattr(v,'is_nested',False) else v
  _,tl,at=temporal_shape(length)
  assert length==124 and v.ndim==5 and v.shape[1]==24 and v.shape[2]==tl,(v.shape,tl)
  a=torch.zeros(v.shape[0],32,2,at,device=v.device,dtype=v.dtype)
  print('[Dot reviewed MAINodes] validated AV latent',v.shape,a.shape,flush=True)
  return ({'samples':comfy.nested_tensor.NestedTensor((v,a))},)
class DotH3ExactRecover:
 @classmethod
 def INPUT_TYPES(cls):return {'required':{'images':('IMAGE',),'hold_map':('STRING',{'default':''})}}
 RETURN_TYPES=('IMAGE',);FUNCTION='recover';CATEGORY='Dot reviewed MAINodes'
 def recover(self,images,hold_map):
  assert len(hold_map)<4096
  holds=json.loads(hold_map)['holds'];assert len(holds)==56 and all(type(h)==int and 1<=h<=14 for h in holds) and sum(holds)==len(images)==124
  starts=[];cur=0
  for h in holds:starts.append(cur);cur+=h
  return (images[torch.tensor(starts)].cpu(),)
NODE_CLASS_MAPPINGS={cls.__name__:cls for cls in (DotH3DeropeSigmas,DotH3UniformSmear,DotH3V2VInit,DotH3ExactRecover)}
