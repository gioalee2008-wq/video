from build import *
from math import sin,pi
def entrance(s):
    camera(s,(.32,4.03,1.38),(1.76,10.73,1.58),32,(.19,.52,.06),(-.39,-.37,-.09))
    r=s.objects['Visitor Rig']; bones=r.pose.bones
    r.animation_data_clear()
    for k in bones:k.matrix_basis=k.matrix_basis.Identity(4)
    b.context.view_layer.update()
    def place(name,pt):
        k=bones[name]
        key(k,'location',f,(r.matrix_world@k.bone.matrix_local).inverted()@Vector(pt))
    def turn(name,x=0,y=0,z=0):
        q=Quaternion((0,1,0),y)@Quaternion((1,0,0),x)@Quaternion((0,0,1),z)
        key(bones[name],'rotation_quaternion',f,q)
    # World-space stops for the two plant targets. Ankles sit 133 mm above the sole.
    steps={'L':[(3.15,10.71,.128),(2.28,10.61,.08),(1.54,10.06,.041),(.99,9.39,.026)],
           'R':[(3.38,11.06,.13),(1.85,11.01,.045),(.97,10.08,.028)]}
    spans={'L':[(65,92),(114,141),(161,185)],'R':[(89,119),(137,165)]}
    for f in range(1,183):
        def e(a,z):return ramp((f-a)/(z-a))
        lean=e(12,54)-.84*e(73,111)
        look=e(29,62)-.84*e(80,118)+.36*e(134,158)-.25*e(164,182)
        pivot=e(95,149)
        x=3.29-.24*e(10,50)-.61*e(69,99)-.47*e(91,122)-.39*e(119,147)-.44*e(143,179)
        y=10.86-.05*lean-.1*e(85,115)-.32*e(111,149)-.59*e(145,187)
        dip=0
        for side,sign in [('L',1),('R',-1)]:
            pt=Vector(steps[side][0]);yaw=0
            for j,(a,z) in enumerate(spans[side]):
                u=e(a,z)
                pt+=u*(Vector(steps[side][j+1])-Vector(steps[side][j]))
                pt.z+=.143*sin(pi*u)
                yaw+=u*([.14,.94,.39] if side=='L' else [.60,.72])[j]
                dip+=.042*sin(pi*u)
            pt.z+=.133
            place('Plant.'+side,pt)
            k=bones['Plant.'+side];basis=k.bone.matrix_local.to_quaternion()
            key(k,'rotation_quaternion',f,basis.inverted()@Quaternion((0,0,1),yaw)@basis)
            place('Knee aim.'+side,(x-1.06+.72*pivot+.25*sign*pivot,y-.32*sign-1.15*pivot,.86))
            swing=sin((f-67)*pi/27)*e(64,83)
            turn('Upper arm.'+side,.28*lean+.24*sign*swing-.24*sign*e(70,100)*(1-pivot),0,.045*sign)
            turn('Forearm.'+side,-.13-.08*sign*swing)
            turn('Clavicle.'+side,0,0,sign*.09*look)
            for j,finger in enumerate(['index','middle','ring','little']):
                turn(finger+'.02.'+side,sign*(.055+.065*sin(f*.093+j*.69)))
        place('Pelvis',(x,y,1.665-.095*lean-.115*e(66,111)-dip))
        turn('Pelvis',-.07*lean,1.17*pivot,.045*sin(.109*f))
        turn('Spine',-.27*lean-.06, .15*pivot)
        turn('Chest',-.24*lean,.10*look,.075*look)
        turn('Breath',.021*sin(f*.086))
        turn('Neck',-.32*lean,.46*look,.06*look)
        turn('Head',.52*lean-.1,.72*look,-.26*e(48,63)+.21*e(78,113)+.06*sin(f*.075))
        for j,side in enumerate(['rear','left','right']):
            turn('Crown '+side,.09*lean+.047*sin(f*.125-j*.7))
    s.objects['Cool edge from lane'].data.energy=57
    s.frame_set(1)
