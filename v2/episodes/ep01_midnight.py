"""IN THIS TOWN...  Episode 01 - "Midnight" (10 s benchmark).

Premise: in this town everyone must pretend to sleep at midnight; something enters and counts the
sleepers. Every shot adds information or tension. Coordinates are world metres in the bedroom
location (bed head at +Y, window at -Y, door in the +X wall).
"""
import math
import numpy as np
from mathutils import Vector
from pipeline.anim import Track, track, tremble, breath, vnoise, fbm, smoothstep, pulse
from pipeline import face as F

META = dict(title='IN THIS TOWN... Ep.01 Midnight', frames=300, last_render_frame=296, fps=30,
            post=dict(bloom=0.35, haze=0.0))

# ----------------------------------------------------------------------------------------------
# shot table (frames are inclusive)
# ----------------------------------------------------------------------------------------------
T = dict(hook=(1, 30), clock=(31, 50), squeeze=(51, 76), door=(77, 118), approach=(119, 152),
         hands=(153, 174), face=(175, 226), whisper=(227, 284), eye=(285, 296))

DIALOGUE = [
    dict(t0=1.05, t1=3.20, who='NARRATOR (calm, low, close-mic)', line='In this town... never open your eyes at midnight.'),
    dict(t0=7.65, t1=9.35, who='THE COUNTER (gentle, warm female voice - mother-like, intimate)', line='Sweetheart... open your eyes.'),
]

BED_X = 0.2
FACE = Vector((0.2, 1.955, 0.917))           # boy face centre (front plane) lying on the pillow
EAR_L = Vector((0.37, 1.985, 0.78))           # boy's left ear (+X side, toward the nightstand)


def V(*a):
    return Vector(a)


def bv(P, v):
    """World direction -> boy armature space."""
    return P.boy.rig.ob.matrix_world.to_3x3().inverted() @ Vector(v)


# ----------------------------------------------------------------------------------------------
# the boy (lying on his back, hands on the blanket edge)
# ----------------------------------------------------------------------------------------------
def boy_base(f, P, fear=0.5, grip=0.5, pull=0.0, shrug=0.3, trem=0.0, br_period=3.0, br_sharp=0.0):
    b = breath(f, br_period, sharp=br_sharp)
    tr = tremble(f, trem, hz=8.0, seed=3.0)
    c = dict(breath=b, shrug=shrug + 0.4 * pull, head_pitch=6 + 2 * b, neck_pitch=8)
    for s, sx in (('L', 1), ('R', -1)):
        # wrists ride ON TOP of the blanket just below its folded edge; the fingers wrap over the edge
        wrist = V(BED_X + sx * (0.13 - 0.02 * pull), 1.645 + 0.03 * pull + tr * 0.004, 0.900 + 0.012 * b + 0.01 * pull)
        wrist += V(tremble(f, trem * 0.004, 9.0, 1 + sx), 0, tremble(f, trem * 0.003, 11.0, 4 + sx))
        c['arm_' + s] = dict(target=P.to_boy_arm(wrist), pole=P.to_boy_arm(V(BED_X + sx * 0.6, 1.45, 0.55)),
                             fwd=bv(P, (0, 0, 1)), hand_dir=bv(P, (sx * -0.1, -0.55, -0.8)), hand_z=bv(P, (sx, 0, 0)))
        c['grip_' + s] = grip + 0.25 * pull
        c['finger_tremble_' + s] = trem * 0.08
    return c


def face_track(keys, f):
    """keys: [(frame, preset_or_dict, ease)] -> control dict (pose-to-pose with easing)."""
    for (f0, e0, _), (f1, e1, ease) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            from pipeline.anim import _ease
            t = _ease(ease, (f - f0) / max(f1 - f0, 1e-6))
            a = F.EXPRESSIONS[e0] if isinstance(e0, str) else e0
            b = F.EXPRESSIONS[e1] if isinstance(e1, str) else e1
            return F.mix(a, b, t)
    last = keys[-1][1] if f > keys[-1][0] else keys[0][1]
    return dict(F.EXPRESSIONS[last] if isinstance(last, str) else last)


def add(c, extra):
    out = dict(c)
    for k, v in extra.items():
        out[k] = out.get(k, 0.0) + v
    return out


SHALLOW = F.blend((1.0, 'squeeze'), (0.6, {'mouth_teeth': 0.7, 'mouth_wide': 0.3, 'mouth_press': -0.6, 'mouth_open': 0.04}),
                  (0.5, {'brow_inner': 0.7}))


# ----------------------------------------------------------------------------------------------
# the creature ("The Counter")
# ----------------------------------------------------------------------------------------------
def stance(loc, yaw, spread=0.2, fwd=0.0, back=0.0, toe=0.0):
    """Ankle targets for a planted stance around `loc` (world) facing yaw (deg; 0 = -Y)."""
    r = math.radians(yaw)
    fx, fy = math.sin(r), -math.cos(r)        # facing
    lx, ly = math.cos(r), math.sin(r)         # creature's left (+X local)
    legs = {}
    for s, sx in (('L', 1), ('R', -1)):
        o = fwd if s == 'L' else -back
        p = Vector(loc) + Vector((lx * sx * spread + fx * o, ly * sx * spread + fy * o, 0.09))
        legs['leg_' + s] = dict(target=p, pole=p + Vector((fx * 1.5 + lx * sx * 0.4, fy * 1.5 + ly * sx * 0.4, 0.9)),
                                foot_dir=(fx, fy, -0.3), toe=toe)
    return legs


def step(f, f0, f1, a, b, lift=0.12):
    """Ankle position during a deliberate step from a to b (slow lift, quick reach, soft plant)."""
    a, b = Vector(a), Vector(b)
    if f <= f0:
        return a
    if f >= f1:
        return b
    t = (f - f0) / (f1 - f0)
    u = t * t * (3 - 2 * t)
    p = a.lerp(b, u)
    p.z += lift * math.sin(math.pi * min(t * 1.15, 1.0)) ** 0.8
    return p


def cr_over_bed(f, P, snap_t=None, lean_in=0.0):
    """Looming over the bed from the nightstand side: tall, folded at the chest, head hanging over his face.
    R hand grips the headboard, L hand spreads on the blanket beside him."""
    loc = V(1.06, 1.52, 0.0)
    c = dict(loc=loc, yaw=-90, hunch=0.85, lean=24 + 10 * lean_in, pelvis_offset=(0, 0.0, -0.10), neck_pitch=40,
             glow=9.0, breath=breath(f, 2.6) * 0.8)
    c.update(stance(loc, -90, spread=0.22, fwd=0.10, back=0.12))
    c['leg_L']['pole'] = c['leg_L']['target'] + V(-1.2, -0.5, 0.9)
    c['leg_R']['pole'] = c['leg_R']['target'] + V(-1.2, 0.5, 0.9)
    c['arm_R'] = dict(target=V(0.72, 2.30, 1.12), pole=V(1.3, 2.7, 2.2), hand_dir=(-0.6, 0.2, -0.8), hand_up=(0, 1, 0), curl=0.8)
    c['arm_L'] = dict(target=V(0.50, 1.50, 0.88), pole=V(1.3, 0.8, 2.2), hand_dir=(-0.7, -0.1, -0.7), hand_up=(0, -1, 0),
                      curl=0.35, spread=0.6)
    c['head_look'] = FACE
    return c


# ----------------------------------------------------------------------------------------------
# SHOTS
# ----------------------------------------------------------------------------------------------
def _cam(pos, target, lens, fstop=None, focus=None, roll=0.0):
    return dict(pos=pos, target=target, lens=lens, fstop=fstop, focus=focus, roll=roll)


# 1. HOOK 0.0-1.0 s : the creature is already over the sleeping boy - its head snaps to the camera.
def hook_cam(f, P):
    k = (f - 1) / 29
    pos = V(-0.72, 0.62, 1.50) + V(0.10, 0.10, -0.04) * k
    return _cam(pos, V(0.50, 1.80, 1.12), 24, fstop=2.8, focus=V(0.45, 1.8, 1.2))


def hook_cr(f, P):
    c = cr_over_bed(f, P)
    cam = hook_cam(f, P)['pos']
    w = Track([(1, 0.0), (12, 0.0), (16, 1.0, 'snap'), (30, 1.0)])(f)
    c['head_look'] = FACE.lerp(Vector(cam), w)
    c['head_roll'] = Track([(1, -6), (12, -6), (16, 18, 'snap'), (30, 22)])(f)
    c['glow'] = Track([(1, 7.0), (14, 7.0), (17, 26.0, 'snap'), (30, 16.0)])(f)
    c['curl_L'] = 0.4
    return c


def hook_boy(f, P):
    c = boy_base(f, P, grip=0.75, pull=0.6, trem=0.6, br_period=1.4, br_sharp=0.7)
    c['face'] = add(SHALLOW, {'brow_inner': 0.2 * tremble(f, 1.0, 6.0, 2)})
    c['head_yaw'] = -8
    return c


def hook_world(f, P):
    return dict(door=78, clock='1200', blanket_pull=0.6, lamp=0.55,
                lights=dict(rim=dict(energy=28, loc=(1.6, 2.2, 1.9), target=(0.7, 1.7, 1.3)),
                            char_fill=dict(energy=8, loc=(-0.6, 0.9, 1.6), target=(0.4, 1.8, 0.9)),
                            lamp_key=dict(energy=6, loc=(1.15, 2.15, 0.95), target=(0.3, 1.9, 0.9)),
                            hall=dict(energy=25)))


# 2. THE RULE 1.0-1.7 s : the clock flips 11:59 -> 12:00.
def clock_cam(f, P):
    k = smoothstep(31, 50, f)
    pos = V(0.62, 2.16, 0.68).lerp(V(0.68, 2.12, 0.665), k)
    return _cam(pos, V(0.965, 1.90, 0.627), 50, fstop=2.2, focus=V(0.955, 1.885, 0.625))


def clock_world(f, P):
    return dict(door=6, clock='1159' if f < 41 else '1200', lamp=1.0,
                lights=dict(char_fill=dict(energy=1.5, loc=(0.5, 2.2, 0.9), target=(0.95, 1.9, 0.62))))


# 3. ...and the boy squeezes his eyes shut.
def squeeze_cam(f, P):
    k = smoothstep(51, 76, f)
    pos = V(-0.05, 1.45, 1.55).lerp(V(0.0, 1.52, 1.48), k)
    return _cam(pos, FACE + V(0.02, 0.02, 0.0), 45, fstop=2.8, focus=FACE)


def squeeze_boy(f, P):
    e = face_track([(51, F.blend((1, 'fear'), (0.4, {'look_x': 0.9, 'look_z': -0.3})), 'io'),
                    (55, F.blend((1, 'fear'), (0.4, {'look_x': 0.9, 'look_z': -0.3})), 'io'),
                    (57, F.blend((1, 'surprise'), (0.3, {'look_x': -0.2})), 'out'),          # the click registers
                    (61, SHALLOW, 'snap'), (76, SHALLOW, 'io')], f)
    pull = Track([(51, 0.15), (58, 0.15), (63, 0.75, 'out'), (76, 0.8)])(f)
    c = boy_base(f, P, grip=0.5 + 0.4 * smoothstep(57, 63, f), pull=pull, trem=0.4 * smoothstep(60, 70, f),
                 br_period=2.0, br_sharp=0.6)
    c['face'] = add(e, {'brow_inner': 0.12 * tremble(f, 1.0, 7.0, 1)})
    c['head_yaw'] = Track([(51, 22), (56, 24), (61, 6, 'snap'), (76, 4)])(f)
    c['shrug'] = c['shrug'] + 0.5 * smoothstep(58, 62, f)
    return c


def squeeze_world(f, P):
    return dict(door=6, clock='1200', blanket_pull=Track([(51, 0.15), (58, 0.15), (63, 0.75, 'out'), (76, 0.8)])(f),
                lamp=1.0, lights=dict(char_fill=dict(energy=5, loc=(-0.4, 1.4, 1.5), target=FACE),
                                      lamp_key=dict(energy=9, loc=(1.1, 2.15, 1.0), target=FACE)))


# 4. ESCALATION 2.5-3.9 s : the door swings open - fingers curl round it, the Counter ducks in.
DOOR_FEET = dict(L0=V(2.35, -0.95, 0.09), R0=V(2.35, -1.25, 0.09), L1=V(1.62, -0.92, 0.09), R1=V(1.7, -1.22, 0.09))


def door_cam(f, P):
    k = smoothstep(77, 118, f)
    pos = V(0.62, 2.12, 0.98).lerp(V(0.66, 2.0, 1.0), k)
    return _cam(pos, V(1.75, -1.0, 1.25), 26, fstop=4.0, focus=V(1.8, -1.0, 1.3))


def door_cr(f, P):
    loc = V(2.25, -1.08, 0).lerp(V(1.70, -1.06, 0), smoothstep(98, 118, f))
    c = dict(loc=loc, yaw=-90, hunch=0.8, lean=22, neck_pitch=Track([(77, 40), (100, 45), (112, 22, 'io')])(f), glow=8,
             breath=breath(f, 2.5) * 0.6, pelvis_offset=(0, 0, -0.06))
    legs = stance(loc, -90, spread=0.15)
    legs['leg_L']['target'] = step(f, 100, 112, DOOR_FEET['L0'], DOOR_FEET['L1'])
    legs['leg_R']['target'] = step(f, 108, 118, DOOR_FEET['R0'], DOOR_FEET['R1'])
    c.update(legs)
    # R hand: long fingers curl around the door edge first (frame 84 on)
    th = math.radians(Track([(77, 6), (80, 6), (100, 76, 'creep'), (118, 80)])(f))
    edge = V(1.83 + 0.82 * math.sin(th), -0.62 - 0.82 * math.cos(th), 1.42)
    c['arm_R'] = dict(target=edge + V(0.05, -0.06, 0.0), pole=loc + V(0.2, 1.0, 2.0), hand_dir=(-1, 0.2, -0.3), hand_up=(0, 0, 1),
                      curl=Track([(77, 0.2), (86, 0.9, 'io')])(f))
    c['head_look'] = V(0.2, 1.9, 0.9) if f > 104 else V(1.0, -1.0, 1.0)
    c['head_roll'] = Track([(77, 0), (104, 0), (108, 24, 'snap'), (118, 26)])(f)
    return c


def door_world(f, P):
    ang = Track([(77, 6), (80, 6), (100, 76, 'creep'), (118, 80)])(f)
    return dict(door=ang, clock='1200', lamp=1.0, blanket_pull=0.8,
                lights=dict(hall=dict(energy=Track([(77, 20), (100, 160, 'io')])(f)),
                            rim=dict(energy=18, loc=(2.4, -1.6, 2.2), target=(1.9, -1.0, 1.5))))


def door_boy(f, P):
    c = boy_base(f, P, grip=0.9, pull=0.8, trem=0.5, br_period=1.6, br_sharp=0.6)
    c['face'] = SHALLOW
    c['head_yaw'] = 4
    return c


# 5. ...it crosses the room. Low angle, the lamp throws its shadow over the door wall; the lamp flickers.
WALK = [(119, 131, 'L', V(1.62, -0.92, 0.09), V(1.45, -0.30, 0.09)),
        (127, 141, 'R', V(1.70, -1.22, 0.09), V(1.32, 0.10, 0.09)),
        (139, 152, 'L', V(1.45, -0.30, 0.09), V(1.22, 0.55, 0.09))]


def walk_feet(f):
    pos = {'L': V(1.62, -0.92, 0.09), 'R': V(1.70, -1.22, 0.09)}
    for f0, f1, s, a, b in WALK:
        if f >= f0:
            pos[s] = step(f, f0, f1, a, b, lift=0.16)
    return pos


def approach_cam(f, P):
    k = smoothstep(119, 152, f)
    pos = V(1.05, 1.55, 0.30).lerp(V(1.02, 1.42, 0.32), k)
    return _cam(pos, V(1.38, -0.4, 1.55).lerp(V(1.3, -0.1, 1.6), k), 22, fstop=4.0, focus=V(1.4, -0.3, 1.4))


def approach_cr(f, P):
    ft = walk_feet(f)
    mid = (ft['L'] + ft['R']) / 2
    loc = V(mid.x, mid.y + 0.05, 0)
    yaw = Track([(119, -150), (152, -168)])(f)           # facing +Y: toward the bed (and the camera)
    c = dict(loc=loc, yaw=yaw, hunch=0.85, lean=24, neck_pitch=30, glow=9,
             pelvis_offset=(0, 0, -0.08 - 0.03 * math.sin(f * 0.35)), breath=0.5)
    legs = stance(loc, yaw)
    legs['leg_L']['target'] = ft['L']
    legs['leg_R']['target'] = ft['R']
    c.update(legs)
    # arms swing slowly, fingers dragging; a sudden head snap toward the bed at f142
    cam = approach_cam(f, P)['pos']
    c['head_look'] = V(1.1, 1.2, 0.5) if f < 141 else Vector(cam)       # eyes on the floor ahead, then SNAP to the lens
    c['head_roll'] = Track([(119, 10), (140, 12), (143, -28, 'snap'), (152, -30)])(f)
    c['neck_pitch'] = Track([(119, 34), (140, 30), (143, 12, 'snap'), (152, 14)])(f)
    return c


LAMP_FLICKER = [(119, 1.0), (128, 1.0), (129, 0.25), (130, 0.9), (132, 0.1), (134, 0.85), (137, 0.05), (139, 0.7),
                (141, 0.08), (144, 0.95), (146, 0.4), (148, 1.0)]


def lamp_level(f):
    lv = 1.0
    for fr, v in LAMP_FLICKER:
        if f >= fr:
            lv = v
    return lv


def approach_world(f, P):
    return dict(door=80, clock='1200', lamp=lamp_level(f), blanket_pull=0.8,
                lights=dict(hall=dict(energy=160),
                            lamp_key=dict(energy=40 * lamp_level(f), loc=(1.15, 2.1, 0.92), target=(1.35, -0.2, 1.4)),
                            rim=dict(energy=14, loc=(2.2, -1.8, 2.3), target=(1.4, -0.2, 1.5))))


# 6. EMOTIONAL REACTION 5.07-5.8 s : his hands crush the blanket, trembling.
def hands_cam(f, P):
    k = smoothstep(153, 174, f)
    pos = V(0.31, 1.18, 1.16).lerp(V(0.29, 1.27, 1.11), k)            # from his chest, both fists on the blanket edge
    return _cam(pos, V(0.2, 1.66, 0.87), 40, fstop=2.8, focus=V(0.2, 1.64, 0.88), roll=-4)


def hands_boy(f, P):
    c = boy_base(f, P, grip=Track([(153, 0.75), (160, 1.05, 'out')])(f), pull=Track([(153, 0.8), (161, 1.0, 'out')])(f),
                 trem=1.0, br_period=1.0, br_sharp=0.8)
    c['face'] = SHALLOW
    return c


def hands_world(f, P):
    return dict(door=80, clock='1200', lamp=0.9, blanket_pull=Track([(153, 0.8), (161, 1.0, 'out')])(f),
                lights=dict(lamp_key=dict(energy=10, loc=(1.1, 2.1, 1.05), target=(0.2, 1.58, 0.8)),
                            char_fill=dict(energy=3, loc=(-0.3, 1.3, 1.4), target=(0.2, 1.58, 0.8))))


# 7. Close-up: shallow, held breaths; the Counter's shadow slides over his face; its fingers land on the pillow.
def face_cam(f, P):
    k = smoothstep(175, 226, f)
    pos = V(0.06, 1.62, 1.62).lerp(V(0.10, 1.68, 1.55), k)
    return _cam(pos, FACE + V(0.01, 0.01, 0), 52, fstop=2.4, focus=FACE, roll=4)


def face_boy(f, P):
    hold = smoothstep(196, 200, f) * (1 - smoothstep(212, 216, f))          # breath hold when the fingers land
    c = boy_base(f, P, grip=1.0, pull=1.0, trem=1.0 - 0.6 * hold, br_period=0.9 + 2 * hold, br_sharp=0.8)
    e = add(SHALLOW, {'mouth_teeth': 0.2 * hold, 'brow_inner': 0.15 * tremble(f, 1.0, 6.0, 5),
                      'mouth_open': max(0.0, 0.05 * math.sin(f * 0.7)) * (1 - hold)})
    c['face'] = e
    c['head_yaw'] = Track([(175, 4), (199, 4), (201, -10, 'snap'), (226, -12)])(f)       # flinch away from the hand
    c['shrug'] = c.get('shrug', 0) + 0.4 * smoothstep(199, 202, f)
    return c


def face_cr(f, P):
    loc = V(1.05, 1.52, 0)
    c = cr_over_bed(f, P)
    c['loc'] = loc
    c.update(stance(loc, -90, spread=0.24, fwd=0.12, back=0.1))
    c['lean'] = Track([(175, 30), (200, 44, 'creep')])(f)
    land = V(0.47, 2.06, 0.74)
    c['arm_L'] = dict(target=V(0.85, 1.75, 1.3).lerp(land, smoothstep(186, 199, f)), pole=V(1.3, 0.9, 2.0),
                      hand_dir=(-0.8, 0.1, -0.5), hand_up=(0, -1, 0), curl=Track([(175, 0.2), (199, 0.2), (205, 0.6, 'out')])(f),
                      spread=0.8)
    return c


def face_world(f, P):
    return dict(door=80, clock='1200', lamp=1.0, blanket_pull=1.0,
                lights=dict(lamp_key=dict(energy=12, loc=(1.15, 2.12, 1.0), target=FACE),
                            char_fill=dict(energy=4, loc=(-0.4, 1.6, 1.5), target=FACE)))


# 8. UNEXPECTED THREAT 7.5-9.47 s : it leans to his ear and speaks with a gentle voice.
def whisper_cam(f, P):
    k = smoothstep(227, 284, f)
    pos = V(-0.18, 1.56, 1.52).lerp(V(-0.13, 1.62, 1.47), k)
    return _cam(pos, V(0.33, 1.95, 0.95), 32, fstop=2.8, focus=V(0.30, 1.95, 0.95))


def whisper_cr(f, P):
    c = cr_over_bed(f, P)
    k = smoothstep(227, 262, f)
    loc = V(0.98, 1.70, 0.0)
    c['loc'] = loc
    c.update(stance(loc, -90, spread=0.22, fwd=0.10, back=0.12))
    c['pelvis_offset'] = (0, 0.0, -0.10 - 0.20 * k)        # folds down, knees bending
    c['lean'] = 30 + 24 * k
    c['neck_pitch'] = 36 + 16 * k
    c['arm_L'] = dict(target=V(0.50, 1.62, 0.88), pole=V(1.3, 0.9, 2.2), hand_dir=(-0.7, -0.1, -0.7), hand_up=(0, -1, 0),
                      curl=0.5, spread=0.6)
    c['head_look'] = EAR_L + V(-0.5, -0.30, -0.05).lerp(V(-0.5, -0.12, 0.10), k)     # face turned toward the lens side
    c['head_roll'] = 8 + 16 * k
    # mouth: soft speech shapes while the voice plays (7.65-9.35 s -> f230-281)
    sp = smoothstep(229, 233, f) * (1 - smoothstep(279, 283, f))
    c['jaw'] = sp * (0.18 + 0.16 * max(0.0, math.sin(f * 0.9)) * (0.5 + 0.5 * vnoise(f * 0.21, 9)))
    c['glow'] = 6.0
    return c


def whisper_boy(f, P):
    c = boy_base(f, P, grip=1.0, pull=1.0, trem=0.8, br_period=1.2, br_sharp=0.8)
    # the voice reaches him: the squeeze softens - he is tempted (brows lift, mouth slackens)
    soft = smoothstep(245, 270, f)
    c['face'] = F.mix(SHALLOW, F.blend((1.0, 'blink'), (1.0, {'brow_inner': 1.0, 'brow_raise': 0.35, 'mouth_open': 0.08})), soft)
    c['head_yaw'] = Track([(227, -10), (260, -16), (284, -6)])(f)
    return c


def whisper_world(f, P):
    return dict(door=80, clock='1200', lamp=0.75, blanket_pull=1.0,
                lights=dict(lamp_key=dict(energy=5, loc=(1.2, 2.2, 1.25), target=V(0.4, 1.95, 1.0)),
                            char_fill=dict(energy=3.5, loc=(-0.6, 1.3, 1.3), target=V(0.2, 1.95, 0.9)),
                            rim=dict(energy=26, loc=(0.9, 2.35, 1.9), target=V(0.5, 1.9, 1.2))))


# 9. CLIFFHANGER 9.47-9.87 s : his eyelid starts to open... the Counter lunges. Cut to black.
def eye_cam(f, P):
    sh = 0.006 * smoothstep(291, 293, f) * math.sin(f * 2.3)
    eye = FACE + V(0.073, 0.0, 0.0)
    # ...and on the lunge the camera whips onto the Counter's flaring face (motion-blurred), then black
    w = Track([(285, 0.0), (292, 0.0), (294, 1.0, 'snap'), (300, 1.0)])(f)
    tgt = eye.lerp(V(0.365, 1.585, 1.14), w)          # the Counter's eyes at f294 (probed)
    return _cam(V(0.20, 1.78, 1.25) + V(sh, sh * 0.5, 0), tgt, 70 - 42 * w, fstop=2.0 + 2.0 * w, focus=tgt)


def eye_boy(f, P):
    c = boy_base(f, P, grip=1.0, pull=1.0, trem=0.6, br_period=2.0)
    soft = F.blend((0.0, 'squeeze'), (1.0, {'eye_blink': 1.0, 'brow_inner': 1.0, 'brow_raise': 0.4}))
    crack = F.mix(soft, F.blend((0.62, 'blink'), (1.0, {'brow_inner': 1.0, 'brow_raise': 0.5, 'look_x': 0.4, 'pupil': 0.6})),
                  smoothstep(287, 293, f))
    c['face'] = crack
    c['head_yaw'] = -6
    return c


def eye_cr(f, P):
    c = whisper_cr(284, P)                      # continue from the whisper pose (it is still at his ear)
    c['jaw'] = 0.0
    k = Track([(285, 0.0), (291, 0.0), (294, 1.0, 'snap'), (300, 1.0)])(f)
    c['lean'] = c['lean'] - 6 * k                                 # head jerks up off his ear...
    c['neck_pitch'] = c['neck_pitch'] - 10 * k
    cam = eye_cam(f, P)['pos']
    c['head_look'] = c['head_look'].lerp(Vector(cam), k)          # ...and the face turns into the lens
    c['head_roll'] = c['head_roll'] * (1 - k) - 20 * k
    c['jaw'] = Track([(285, 0.1), (291, 0.1), (294, 1.0, 'snap')])(f)
    c['glow'] = Track([(285, 7), (291, 7), (293, 20, 'snap')])(f)
    return c


def eye_world(f, P):
    return dict(door=80, clock='1200', lamp=1.0 if f < 293 else 0.15, blanket_pull=1.0,
                lights=dict(lamp_key=dict(energy=12, loc=(1.1, 2.15, 1.05), target=FACE),
                            char_fill=dict(energy=3, loc=(-0.2, 1.7, 1.4), target=FACE)))


SHOTS = [
    dict(name='hook', f0=1, f1=30, cam=hook_cam, boy=hook_boy, creature=hook_cr, world=hook_world, exposure=0.4),
    dict(name='clock', f0=31, f1=50, cam=clock_cam, boy=lambda f, P: boy_base(f, P), world=clock_world, exposure=0.3),
    dict(name='squeeze', f0=51, f1=76, cam=squeeze_cam, boy=squeeze_boy, world=squeeze_world, exposure=0.3),
    dict(name='door', f0=77, f1=118, cam=door_cam, boy=door_boy, creature=door_cr, world=door_world, exposure=1.0),
    dict(name='approach', f0=119, f1=152, cam=approach_cam, boy=lambda f, P: boy_base(f, P, grip=0.9, pull=0.8),
         creature=approach_cr, world=approach_world, exposure=1.0),
    dict(name='hands', f0=153, f1=174, cam=hands_cam, boy=hands_boy, world=hands_world, exposure=0.3),
    dict(name='face', f0=175, f1=226, cam=face_cam, boy=face_boy, creature=face_cr, world=face_world, exposure=0.3),
    dict(name='whisper', f0=227, f1=284, cam=whisper_cam, boy=whisper_boy, creature=whisper_cr, world=whisper_world, exposure=0.15),
    dict(name='eye', f0=285, f1=300, cam=eye_cam, boy=eye_boy, creature=eye_cr, world=eye_world, exposure=0.3),
]

# sound events (seconds) for the audio tool; frames -> seconds = f/30
SOUND = dict(
    clock_flip=41 / 30, squeeze_gasp=57 / 30, door_creak=(80 / 30, 100 / 30), hinge_fingers=86 / 30,
    footsteps=[112 / 30, 118 / 30, 131 / 30, 141 / 30, 152 / 30], head_snap=[15 / 30, 107 / 30, 142 / 30],
    flicker=LAMP_FLICKER, fabric=[(58 / 30, 63 / 30), (153 / 30, 161 / 30)], finger_land=199 / 30,
    voice=(DIALOGUE[1]['t0'], DIALOGUE[1]['t1']), lunge=292 / 30, cut=297 / 30,
)
