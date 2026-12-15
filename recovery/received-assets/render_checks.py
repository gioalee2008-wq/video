import bpy,pathlib,json
root=pathlib.Path('/workspace/production/recovered-assets');out=root/'audit'
bpy.context.preferences.filepaths.use_scripts_auto_execute=False
for name,frame in [('MIDNIGHT_Blanket_Grip',36),('MIDNIGHT_Visitor_Motion',86)]:
 bpy.ops.wm.open_mainfile(filepath=str(root/(name+'.blend')),load_ui=False,use_scripts=False)
 sc=bpy.context.scene;sc.frame_set(frame);sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=4
 scale=320/max(sc.render.resolution_x,sc.render.resolution_y)
 sc.render.resolution_x=round(sc.render.resolution_x*scale);sc.render.resolution_y=round(sc.render.resolution_y*scale);sc.render.resolution_percentage=100
 sc.render.filepath=str(out/(name+'-recovery-preview.png'));bpy.ops.render.render(write_still=True)
 print('RENDER_PASS',name,frame,sc.render.resolution_x,sc.render.resolution_y,flush=True)
 stats={'meshes':[{'name':o.name,'vertices':len(o.data.vertices),'triangles':sum(len(p.vertices)-2 for p in o.data.polygons)} for o in sc.objects if o.type=='MESH'],'curves':[{'name':o.name,'splines':len(o.data.splines)} for o in sc.objects if o.type=='CURVE']}
 (out/(name+'-geometry.json')).write_text(json.dumps(stats,indent=2))
