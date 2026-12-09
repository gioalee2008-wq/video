"""Procedural Cycles materials (no image textures)."""
import bpy


def _new(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out


def setin(node, name, val):
    try:
        node.inputs[name].default_value = val
    except Exception as e:  # keep going, but make it visible
        print('[mat] missing input', node.bl_idname, name, e)


def principled(name, color, rough=0.5, metal=0.0, sss=0.0, sss_r=(1.0, 0.35, 0.2), sss_s=0.01,
               coat=0.0, coat_r=0.1, sheen=0.0, sheen_r=0.5, spec=0.5, emit=None, estr=0.0):
    m, nt, out = _new(name)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled')
    setin(p, 'Base Color', (*color, 1))
    setin(p, 'Roughness', rough)
    setin(p, 'Metallic', metal)
    setin(p, 'Specular IOR Level', spec)
    if sss:
        setin(p, 'Subsurface Weight', sss)
        setin(p, 'Subsurface Radius', sss_r)
        setin(p, 'Subsurface Scale', sss_s)
    if coat:
        setin(p, 'Coat Weight', coat)
        setin(p, 'Coat Roughness', coat_r)
    if sheen:
        setin(p, 'Sheen Weight', sheen)
        setin(p, 'Sheen Roughness', sheen_r)
    if emit is not None:
        setin(p, 'Emission Color', (*emit, 1))
        setin(p, 'Emission Strength', estr)
    nt.links.new(p.outputs[0], out.inputs[0])
    return m, nt, p


def add_bump(nt, p, scale=50.0, strength=0.2, detail=6.0, dist=0.0, coords='Object', stretch=None):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    setin(nz, 'Scale', scale)
    setin(nz, 'Detail', detail)
    setin(nz, 'Distortion', dist)
    if stretch is not None:
        mp = nt.nodes.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = stretch
        nt.links.new(tc.outputs[coords], mp.inputs['Vector'])
        nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    else:
        nt.links.new(tc.outputs[coords], nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump')
    setin(bp, 'Strength', strength)
    setin(bp, 'Distance', 0.02)
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return nz, bp


def ramp_node(nt, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for pos, col in stops[1:-1]:
        e = el.new(pos)
        e.color = (*col, 1)
    return r


def wood(name, dark, light, rough=0.45, stretch=(1.0, 22.0, 22.0), scale=2.5, coat=0.15):
    """Streaky wood grain; grain runs along the object's local X (stretch Y/Z)."""
    m, nt, p = principled(name, dark, rough, coat=coat, coat_r=0.25)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = stretch
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    setin(nz, 'Scale', scale)
    setin(nz, 'Detail', 10.0)
    setin(nz, 'Roughness', 0.62)
    setin(nz, 'Distortion', 0.6)
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    setin(wv, 'Scale', 1.2)
    setin(wv, 'Distortion', 6.0)
    setin(wv, 'Detail', 3.0)
    nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath')
    mx.operation = 'MULTIPLY'
    nt.links.new(nz.outputs['Fac'], mx.inputs[0])
    nt.links.new(wv.outputs['Fac'], mx.inputs[1])
    mixv = nt.nodes.new('ShaderNodeMath')
    mixv.operation = 'ADD'
    nt.links.new(nz.outputs['Fac'], mixv.inputs[0])
    nt.links.new(mx.outputs[0], mixv.inputs[1])
    r = ramp_node(nt, [(0.35, dark), (0.75, light), (1.0, dark)])
    nt.links.new(mixv.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], p.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump')
    setin(bp, 'Strength', 0.08)
    nt.links.new(mixv.outputs[0], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return m


def fabric(name, color, rough=0.85, sheen=0.6, scale=260.0, strength=0.12, sss=0.0):
    m, nt, p = principled(name, color, rough, sheen=sheen, sheen_r=0.4, spec=0.3, sss=sss)
    add_bump(nt, p, scale=scale, strength=strength, detail=2.0)
    return m


def plaid(name, c_base, c_line, c_line2, rough=0.9):
    m, nt, p = principled(name, c_base, rough, sheen=0.7, sheen_r=0.35, spec=0.25)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    facs = []
    for comp, sc in ((0, 7.0), (1, 7.0)):
        wv = nt.nodes.new('ShaderNodeTexWave')
        wv.wave_type = 'BANDS'
        wv.bands_direction = 'X' if comp == 0 else 'Y'
        setin(wv, 'Scale', sc)
        setin(wv, 'Distortion', 0.0)
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        facs.append(wv)
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(facs[0].outputs['Fac'], mul.inputs[0])
    nt.links.new(facs[1].outputs['Fac'], mul.inputs[1])
    mxn = nt.nodes.new('ShaderNodeMath')
    mxn.operation = 'MAXIMUM'
    nt.links.new(facs[0].outputs['Fac'], mxn.inputs[0])
    nt.links.new(facs[1].outputs['Fac'], mxn.inputs[1])
    r1 = ramp_node(nt, [(0.0, c_base), (0.86, c_base), (0.9, c_line), (0.97, c_line2), (1.0, c_line)])
    nt.links.new(mxn.outputs[0], r1.inputs[0])
    nt.links.new(r1.outputs[0], p.inputs['Base Color'])
    add_bump(nt, p, scale=320.0, strength=0.15, detail=2.0)
    return m


def wallpaper(name, base, stripe, grime):
    m, nt, p = principled(name, base, 0.92, spec=0.2)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'X'
    setin(wv, 'Scale', 14.0)
    setin(wv, 'Distortion', 0.0)
    nt.links.new(tc.outputs['Generated'], wv.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    setin(nz, 'Scale', 3.0)
    setin(nz, 'Detail', 8.0)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    r1 = ramp_node(nt, [(0.0, base), (0.62, base), (0.75, stripe), (1.0, base)])
    nt.links.new(wv.outputs['Fac'], r1.inputs[0])
    # grime multiply
    r2 = ramp_node(nt, [(0.35, grime), (0.7, (1.0, 1.0, 1.0))])
    nt.links.new(nz.outputs['Fac'], r2.inputs[0])
    mul = nt.nodes.new('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(r1.outputs[0], mul.inputs[0])
    nt.links.new(r2.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], p.inputs['Base Color'])
    add_bump(nt, p, scale=180.0, strength=0.06)
    return m


def floor_planks(name, dark, light):
    m, nt, p = principled(name, dark, 0.5, coat=0.25, coat_r=0.3)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick')
    setin(br, 'Scale', 1.0)
    setin(br, 'Mortar Size', 0.004)
    setin(br, 'Brick Width', 1.3)
    setin(br, 'Row Height', 0.17)
    setin(br, 'Color1', (*light, 1))
    setin(br, 'Color2', (*dark, 1))
    setin(br, 'Mortar', (0.01, 0.006, 0.004, 1))
    br.offset = 0.37
    nt.links.new(tc.outputs['Object'], br.inputs['Vector'])
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 30.0, 30.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    setin(nz, 'Scale', 3.0)
    setin(nz, 'Detail', 10.0)
    setin(nz, 'Distortion', 0.7)
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    r = ramp_node(nt, [(0.3, (0.55, 0.55, 0.55)), (0.7, (1.1, 1.1, 1.1))])
    nt.links.new(nz.outputs['Fac'], r.inputs[0])
    mul = nt.nodes.new('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(br.outputs['Color'], mul.inputs[0])
    nt.links.new(r.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], p.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump')
    setin(bp, 'Strength', 0.35)
    nt.links.new(br.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return m


def emission(name, color, strength):
    m, nt, out = _new(name)
    e = nt.nodes.new('ShaderNodeEmission')
    setin(e, 'Color', (*color, 1))
    setin(e, 'Strength', strength)
    nt.links.new(e.outputs[0], out.inputs[0])
    return m, e


def camera_only_emission(name, color, strength):
    """Visible to camera only; transparent to all lighting (fake glows)."""
    m, nt, out = _new(name)
    lp = nt.nodes.new('ShaderNodeLightPath')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    e = nt.nodes.new('ShaderNodeEmission')
    setin(e, 'Color', (*color, 1))
    setin(e, 'Strength', strength)
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(tr.outputs[0], add.inputs[0])
    nt.links.new(e.outputs[0], add.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    tr2 = nt.nodes.new('ShaderNodeBsdfTransparent')
    nt.links.new(tr2.outputs[0], mix.inputs[1])
    nt.links.new(add.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m, e, nt


def light_beam(name, color, strength, length):
    """God-ray shaft: camera-only additive glow, fading with distance and broken by dust noise."""
    m, e, nt = camera_only_emission(name, color, strength)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.0
    mr.inputs['From Max'].default_value = length
    mr.inputs['To Min'].default_value = 1.0
    mr.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    setin(nz, 'Scale', 4.0)
    setin(nz, 'Detail', 3.0)
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (3.0, 3.0, 0.4)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    r = ramp_node(nt, [(0.3, (0.25, 0.25, 0.25)), (0.7, (1.0, 1.0, 1.0))])
    nt.links.new(nz.outputs['Fac'], r.inputs[0])
    m1 = nt.nodes.new('ShaderNodeMath')
    m1.operation = 'MULTIPLY'
    nt.links.new(mr.outputs[0], m1.inputs[0])
    nt.links.new(r.outputs[0], m1.inputs[1])
    m2 = nt.nodes.new('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    m2.inputs[1].default_value = strength
    nt.links.new(m1.outputs[0], m2.inputs[0])
    nt.links.new(m2.outputs[0], e.inputs['Strength'])
    return m


def iris(name, inner, outer, ring):
    m, nt, p = principled(name, outer, 0.25, coat=1.0, coat_r=0.02)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    # radius in the XZ plane (iris faces -Y)
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs['X'], comb.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb.inputs['Y'])
    ln = nt.nodes.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    nt.links.new(comb.outputs[0], ln.inputs[0])
    sc = nt.nodes.new('ShaderNodeMath')
    sc.operation = 'DIVIDE'
    sc.inputs[1].default_value = 0.0205
    nt.links.new(ln.outputs['Value'], sc.inputs[0])
    r = ramp_node(nt, [(0.0, inner), (0.45, inner), (0.75, outer), (0.9, ring), (1.0, ring)])
    nt.links.new(sc.outputs[0], r.inputs[0])
    vo = nt.nodes.new('ShaderNodeTexNoise')
    setin(vo, 'Scale', 220.0)
    setin(vo, 'Detail', 4.0)
    nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
    r2 = ramp_node(nt, [(0.3, (0.55, 0.55, 0.55)), (0.7, (1.5, 1.5, 1.5))])
    nt.links.new(vo.outputs['Fac'], r2.inputs[0])
    mul = nt.nodes.new('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(r.outputs[0], mul.inputs[0])
    nt.links.new(r2.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], p.inputs['Base Color'])
    return m


def creature_skin(name):
    m, nt, p = principled(name, (0.022, 0.02, 0.022), 0.55, coat=0.35, coat_r=0.32,
                          sss=0.08, sss_r=(0.9, 0.2, 0.15), sss_s=0.02, spec=0.6)
    add_bump(nt, p, scale=38.0, strength=0.45, detail=8.0, dist=1.5)
    return m


def sky_backdrop(name, top, bottom, strength):
    m, nt, out = _new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    r = ramp_node(nt, [(0.0, bottom), (1.0, top)])
    nt.links.new(sep.outputs['Z'], r.inputs[0])
    nz = nt.nodes.new('ShaderNodeTexNoise')
    setin(nz, 'Scale', 2.5)
    setin(nz, 'Detail', 6.0)
    nt.links.new(tc.outputs['Generated'], nz.inputs['Vector'])
    r2 = ramp_node(nt, [(0.4, (0.7, 0.7, 0.7)), (0.75, (1.4, 1.4, 1.5))])   # clouds
    nt.links.new(nz.outputs['Fac'], r2.inputs[0])
    mul = nt.nodes.new('ShaderNodeVectorMath')
    mul.operation = 'MULTIPLY'
    nt.links.new(r.outputs[0], mul.inputs[0])
    nt.links.new(r2.outputs[0], mul.inputs[1])
    e = nt.nodes.new('ShaderNodeEmission')
    setin(e, 'Strength', strength)
    nt.links.new(mul.outputs[0], e.inputs['Color'])
    nt.links.new(e.outputs[0], out.inputs[0])
    return m


def glass(name):
    m, nt, out = _new(name)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    setin(gl, 'Roughness', 0.03)
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = 0.08
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


def lampshade(name, color):
    """Translucent fabric shade with animatable inner glow (Emission Strength on principled)."""
    m, nt, p = principled(name, color, 0.8, sss=0.0, emit=(1.0, 0.62, 0.32), estr=0.0, sheen=0.4)
    setin(p, 'Transmission Weight', 0.0)
    tl = nt.nodes.new('ShaderNodeBsdfTranslucent')
    setin(tl, 'Color', (1.0, 0.7, 0.45, 1))
    mix = nt.nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = 0.35
    out = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'][0]
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(tl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m, p
