import bpy,pathlib,json,math
root=pathlib.Path('/workspace/production/recovered-assets');out=root/'audit';results=[]
bpy.context.preferences.filepaths.use_scripts_auto_execute=False
for name in ['MIDNIGHT_Entrance.blend','MIDNIGHT_Bedroom_Approach.blend']:
 bpy.ops.wm.open_mainfile(filepath=str(root/name),load_ui=False,use_scripts=False);sc=bpy.context.scene
 packed=[{'name':i.name,'packed':bool(i.packed_file or i.packed_files),'size':list(i.size),'has_data':i.has_data} for i in bpy.data.images if i.source=='FILE']
 frames=sorted({sc.frame_start,(sc.frame_start+sc.frame_end)//2,sc.frame_end});samples=[]
 for f in frames:
  sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();dg.update()
  invalid=[]
  for x in list(bpy.data.objects)+list(bpy.data.shape_keys):
   ad=x.animation_data
   if ad:
    invalid += [x.name+':'+d.data_path for d in ad.drivers if not d.driver.is_valid]
  samples.append({'frame':f,'active_camera':sc.camera.name if sc.camera else None,'invalid_drivers':invalid})
 constraints=[]
 for o in sc.objects:
  for target,cs in [(o.name,o.constraints)]+([(o.name+'/'+b.name,b.constraints) for b in o.pose.bones] if o.type=='ARMATURE' else []):
   for c in cs:
    if hasattr(c,'target') and c.target is None and not c.mute and c.influence>0:constraints.append({'owner':target,'constraint':c.name,'type':c.type})
 row={'file':name,'packed_images':packed,'libraries_missing':[l.filepath for l in bpy.data.libraries if not pathlib.Path(bpy.path.abspath(l.filepath)).exists()],'unresolved_linked_objects':[o.name for o in bpy.data.objects if getattr(o,'is_missing',False)],'samples':samples,'constraints_without_targets':constraints,'markers':[{'name':m.name,'frame':m.frame,'camera':m.camera.name if m.camera else None} for m in sc.timeline_markers],'scene_custom_properties':{k:str(sc[k]) for k in sc.keys()},'collections':[c.name for c in bpy.data.collections],'camera_names':[o.name for o in sc.objects if o.type=='CAMERA'],'audio_datablocks':len(bpy.data.sounds),'packed_files':len(bpy.utils.blend_paths(absolute=True,packed=True))}
 results.append(row);print(name,'PACKED',packed,'INVALID_DRIVERS',sum(len(x['invalid_drivers']) for x in samples),'MISSING_TARGETS',len(constraints),'markers',row['markers'],flush=True)
(out/'new-scene-dependencies.json').write_text(json.dumps(results,indent=2))
