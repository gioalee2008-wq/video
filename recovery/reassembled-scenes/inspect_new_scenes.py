import bpy,json,pathlib,math
root=pathlib.Path('/workspace/production/recovered-assets');out=root/'audit'
bpy.context.preferences.filepaths.use_scripts_auto_execute=False
for file in [root/'MIDNIGHT_Bedroom_Approach.blend',root/'MIDNIGHT_Entrance.blend']:
 try:
  bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
  scene=bpy.context.scene
  def external(kind,items):
   result=[]
   for x in items:
    p=getattr(x,'filepath','')
    packed=bool(getattr(x,'packed_file',None) or getattr(x,'packed_files',[]))
    if p:
     resolved=bpy.path.abspath(p,library=getattr(x,'library',None))
     result.append({'kind':kind,'name':x.name,'path':p,'resolved':resolved,'packed':packed,'exists':pathlib.Path(resolved).exists(),'source':getattr(x,'source',None)})
   return result
  deps=external('image',bpy.data.images)+external('sound',bpy.data.sounds)+external('library',bpy.data.libraries)+external('font',bpy.data.fonts)+external('cache',bpy.data.cache_files)+external('movie',bpy.data.movieclips)
  arms=[]
  for o in scene.objects:
   if o.type=='ARMATURE':
    ad=o.animation_data
    arms.append({'name':o.name,'bones':len(o.data.bones),'bone_names':[b.name for b in o.data.bones],'action':ad.action.name if ad and ad.action else None,'constraints':sum(len(b.constraints) for b in o.pose.bones)})
  shapes=[{'object':o.name,'keys':[k.name for k in o.data.shape_keys.key_blocks]} for o in scene.objects if o.type=='MESH' and o.data.shape_keys]
  skins=[{'object':o.name,'rig':m.object.name if m.object else None,'groups':len(o.vertex_groups)} for o in scene.objects for m in o.modifiers if m.type=='ARMATURE']
  frames=sorted(set([scene.frame_start,(scene.frame_start+scene.frame_end)//2,scene.frame_end]));samples=[]
  def action_channels(a):
   fc=list(getattr(a,'fcurves',[]))
   for layer in getattr(a,'layers',[]):
    for strip in layer.strips:
     if hasattr(strip,'channelbags'):
      for bag in strip.channelbags:fc.extend(bag.fcurves)
   return fc
  actions=[{'name':a.name,'range':list(a.frame_range),'channels':len(action_channels(a)),'keyframes':sum(len(c.keyframe_points) for c in action_channels(a))} for a in bpy.data.actions]
  for f in frames:
   scene.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
   sample={'frame':f,'rigs':{},'mesh_samples':{}}
   for o in scene.objects:
    if o.type=='ARMATURE':sample['rigs'][o.name]=[[round(v,5) for row in b.matrix for v in row] for b in o.pose.bones]
   for o in scene.objects:
    if o.type=='MESH' and (o.vertex_groups or o.data.shape_keys):
     eo=o.evaluated_get(dg)
     sample['mesh_samples'][o.name]=[list(eo.matrix_world@eo.data.vertices[i].co) for i in sorted(set([0,len(eo.data.vertices)//2,len(eo.data.vertices)-1]))] if eo.data.vertices else []
   samples.append(sample)
  row={'file':file.name,'opened':True,'runtime':bpy.app.version_string,'objects':len(scene.objects),'types':{t:sum(o.type==t for o in scene.objects) for t in ['MESH','ARMATURE','CURVE','CAMERA','LIGHT']},'frames':[scene.frame_start,scene.frame_end],'fps':scene.render.fps/scene.render.fps_base,'camera':scene.camera.name if scene.camera else None,'rigs':arms,'shapes':shapes,'skins':skins,'actions':actions,'drivers':sum(len(x.animation_data.drivers) for x in list(bpy.data.objects)+list(bpy.data.shape_keys) if x.animation_data),'external':deps,'embedded_texts':[t.name for t in bpy.data.texts],'samples':samples}
  (out/(file.stem+'.json')).write_text(json.dumps(row,indent=2))
  print('OPEN_PASS',file.name,'objects',len(scene.objects),'arms',[(a['name'],a['bones']) for a in arms],'actions',[(a['name'],a['keyframes']) for a in actions],'missing',[(d['kind'],d['path']) for d in deps if not d['packed'] and not d['exists']],flush=True)
 except Exception as e:
  (out/(file.stem+'.json')).write_text(json.dumps({'file':file.name,'opened':False,'error':str(e)}));print('FAIL',file.name,str(e),flush=True)
