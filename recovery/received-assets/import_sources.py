import bpy,json,pathlib
root=pathlib.Path('/workspace/production/recovered-assets');results=[]
for rel in ['Monster_Source/Monster.glb','Village_Source/Village.glb']:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(root/rel))
 sc=bpy.context.scene;row={'file':rel,'imported':True,'meshes':len([o for o in sc.objects if o.type=='MESH']),'materials':len(bpy.data.materials),'external_images':[i.filepath for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not pathlib.Path(bpy.path.abspath(i.filepath)).exists()]};results.append(row)
print(json.dumps(results,indent=2));(root/'audit/source-glb-imports.json').write_text(json.dumps(results,indent=2))
