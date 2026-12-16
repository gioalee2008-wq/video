from director import *
def approach(s,n):
 o=s.objects;vis=o['Visitor Rig'];bones=vis.pose.bones
 if n=='footfall':
  camera(s,(-.52,-2.205,.39),(.862,-.02,.659),34,(.069,.085,.024),(-.04,.1,0))
 if n=='contact':
  camera(s,(-.398,-2.055,1.166),(.52,.674,1.055),33,(.059,.075,.04))
 if n in ('footfall','contact','mother'):
  # Carry the same touch through the angle change. The index takes the weight first.
  reach=bones['Hand.L'];fingers=[bones[k+'.02.L'] for k in ('middle','ring','little')]
  original={}
  for f in range(1,s.frame_end+1):
   s.frame_set(f)
   original[f]=(reach.location.copy(),[k.rotation_quaternion.copy() for k in fingers],(vis.matrix_world@reach.matrix).to_3x3().inverted())
  for f in range(1,s.frame_end+1):
   loc,qs,_=original[f]
   at=f if n!='mother' else f+55
   land=ramp((at-38)/6)
   # PoseBone location is in the parent/rest basis, before its rotation.
   s.frame_set(f)
   basis=vis.matrix_world@reach.parent.matrix@reach.parent.bone.matrix_local.inverted()@reach.bone.matrix_local
   key(reach,'location',f,loc+basis.to_3x3().inverted()@Vector((0,.00316,-.00213))*land)
   for j,k in enumerate(fingers):
    curl=.093*pulse(at,26+j*3,36+j*2,47+j*2)+.045*pulse(at,44+j*2,52+j*3,70+j*2)
    key(k,'rotation_quaternion',f,qs[j]@Quaternion((1,0,0),curl))
 if n=='mother':
  # Sightline beside the real headboard upright. Millimetres of parallax control the reveal.
  camera(s,(.7897,2.39,.964),(1.064,.185,2.32),42,(.0023,0,.011),(-.051,.027,.09))
  for name,factor in [('Cool bounce from the bedding',.08),('Reflected moon',.34),('Reflected bedside silk',.06),('Window bounce at bedpost',.22),('char_fill',.38),('Bedroom • warm bounce',.35)]:
   if name in o:o[name].data.energy*=factor
  L.light('Strip of moonlight',(-.81,.62,2.65),(1.08,.18,2.33),13,(.37,.56,1),.48)
  # A shutter cuts the light over the temple. Use a local material copy, never edit the master.
  ob=o['Visitor'];m=ob.data.materials[0].copy();ob.data.materials[0]=m
  m.name='Half light'
  nodes=m.node_tree.nodes;ln=m.node_tree.links
  output=next(x for x in nodes if x.type=='OUTPUT_MATERIAL')
  shader=output.inputs[0].links[0].from_socket
  geo=nodes.new('ShaderNodeNewGeometry');dot=nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(1,0,.22)
  ln.new(geo.outputs['Position'],dot.inputs[0])
  band=nodes.new('ShaderNodeMapRange');band.inputs[1].default_value=1.493;band.inputs[2].default_value=1.61
  ln.new(dot.outputs['Value'],band.inputs[0])
  mix=nodes.new('ShaderNodeMixShader');dark=nodes.new('ShaderNodeBsdfDiffuse');dark.inputs['Color'].default_value=(.001,.0015,.003,1)
  ln.new(band.outputs[0],mix.inputs[0]);ln.new(shader,mix.inputs[1]);ln.new(dark.outputs[0],mix.inputs[2]);ln.new(mix.outputs[0],output.inputs['Surface'])
