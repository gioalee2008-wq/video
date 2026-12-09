"""Neutral look-development studio (turnarounds, expression sheets)."""
import math
import bpy
from mathutils import Vector
from . import geo as G
from . import materials as M


def setup(res=(480, 800), samples=24, bg=(0.18, 0.19, 0.21)):
    s = bpy.context.scene
    r = s.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_depth = '8'
    cy = s.cycles
    cy.device = 'CPU'
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.use_denoising = True
    cy.denoising_quality = 'FAST'
    cy.max_bounces = 4
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 1
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'None'
    w = bpy.data.worlds.new('studio')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*bg, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    s.world = w
    # cyclorama
    mat = M.principled('cyc', (0.32, 0.33, 0.36), 0.9)[0]
    def fn(u, v):
        import numpy as np
        x = (u - 0.5) * 12
        t = v * 10
        bend = np.clip((t - 6.0) / 2.0, 0, 1)
        y = -(3.0 - np.minimum(t, 6.0) - 1.0 * np.sin(bend * np.pi / 2))
        z = (1 - np.cos(bend * np.pi / 2)) * 1.0 + np.clip(t - 8.0, 0, None)
        return x, y, z
    v, f = G.grid_geo(8, 40, fn)
    G.mesh_obj('cyc', v, f, mat, recalc=False)
    def area(name, loc, target, size, energy, color):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.size = size
        ld.energy = energy
        ld.color = color
        ob = bpy.data.objects.new(name, ld)
        G.link(ob)
        ob.location = loc
        ob.rotation_mode = 'QUATERNION'
        ob.rotation_quaternion = G.look_quat(Vector(loc), Vector(target))
        return ob
    area('key', (-1.6, -2.4, 2.3), (0, 0, 0.8), 1.6, 260, (1.0, 0.93, 0.85))
    area('fill', (2.2, -1.8, 1.2), (0, 0, 0.8), 2.5, 90, (0.8, 0.88, 1.0))
    area('rim', (0.8, 2.4, 2.4), (0, 0, 1.0), 1.2, 220, (0.85, 0.92, 1.0))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    G.link(cam)
    s.camera = cam
    cam.rotation_mode = 'QUATERNION'
    return cam


def aim(cam, pos, target, lens=50, roll=0.0):
    cam.location = Vector(pos)
    cam.rotation_quaternion = G.look_quat(Vector(pos), Vector(target), roll=roll)
    cam.data.lens = lens
    cam.data.sensor_width = 36


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
