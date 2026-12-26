"""Camera, rotating toys and timed display materials. The bus remains parked.
"""
from pathlib import Path
from math import pi
from mathutils import Quaternion
import json
import bpy

def tracks(scene):
    obj=scene.camera
    obj.rotation_mode='QUATERNION'
    keyfile=Path(__file__).resolve().parents[1]/'src'/'scene33Path.json'
    rows=json.loads(keyfile.read_text(encoding='utf8'))
    scene.render.fps=30
    scene.render.fps_base=1.0
    scene.frame_start=2
    scene.frame_end=6804
    scene.frame_set(1)
    up=Quaternion((1.,0.,0.),pi*.5)
    def save(frame):
        obj.keyframe_insert(data_path='location',frame=frame)
        obj.keyframe_insert(data_path='rotation_quaternion',frame=frame)
        obj.data.keyframe_insert(data_path='lens',frame=frame)
    save(1)
    j=1
    # Sample at frame times, including every sub-second transition.
    for k in range(6803):
        t=k/30
        while j<len(rows)-1 and t>rows[j][0]:j+=1
        a,b=rows[j-1],rows[j]
        dt=b[0]-a[0]
        u=min(1,(t-a[0])/dt)
        v=u*u*(3-2*u)
        x,z,my,yaw,pitch,bank,lens=[
            a[i]+(b[i]-a[i])*v+dt*u*(1-u)*((1-u)*a[i+7]-u*b[i+7])
            for i in range(1,8)]
        obj.location=(x,-my,z)
        obj.rotation_quaternion=(up @ Quaternion((0,1,0),yaw*pi/180)
                                 @ Quaternion((1,0,0),pitch*pi/180)
                                 @ Quaternion((0,0,1),bank*pi/180))
        obj.data.lens=lens
        save(k+2)
    for t in (0,4,24,25.5,26.7,44,49.5,62,78,81,85.5,90,92.5,154,162,166,221,226):
        scene.timeline_markers.new('%02d:%04.1f'%(int(t//60),t%60),frame=round(t*30)+2)

    def image(mat):
        return next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
    def sequence(prefix,keys,delay,period,default):
        obj=next(o for o in scene.objects if o.name.startswith(prefix) and
                 any(m.name==keys[default] for m in o.data.materials))
        slot=next(s for s in obj.material_slots if s.material.name==keys[default])
        mat=slot.material.copy()
        slot.material=mat
        tree=mat.node_tree
        tex=image(mat)
        outs=[l.to_socket for l in tex.outputs[0].links]
        prev=tex.outputs[0]
        def factor(socket,i):
            def setkey(k,v):
                socket.default_value=float(v)
                socket.keyframe_insert(data_path='default_value',frame=k)
            setkey(1,i==default)
            setkey(2,i==0)
            for n in range(1,1+int((226.74-delay)/period)):
                extra=9 if prefix=='33 Boutique slide' and n>=3 else 0
                k=round((n*period+delay+extra)*30)+2
                if k>scene.frame_end:break
                state=n%len(keys)
                if state==i or (state-1)%len(keys)==i:
                    setkey(k-1,state!=i)
                    setkey(k,state==i)
        x,y=tex.location
        for i,key in enumerate(keys):
            if i==default: continue
            node=tree.nodes.new('ShaderNodeTexImage')
            node.image=image(bpy.data.materials[key]).image
            node.location=(x,y-330*(i+1))
            if tex.inputs[0].links:
                tree.links.new(tex.inputs[0].links[0].from_socket,node.inputs[0])
            mix=tree.nodes.new('ShaderNodeMixRGB')
            mix.location=(x+365+i*192,y-150)
            tree.links.new(prev,mix.inputs[1])
            tree.links.new(node.outputs[0],mix.inputs[2])
            factor(mix.inputs[0],i)
            prev=mix.outputs[0]
        for out in outs:tree.links.new(prev,out)
    pink=['海报粉嘉','海报粉乃','海报粉贝']
    sequence('33 Boutique slide',pink,.63,9,2)
    sequence('33 Junction slide',pink[1:]+pink[:1],.74,9,0)
    sequence('33 Carousel',['Bella','Eileen','Diana'],0,8,0)
    from mathutils import Matrix
    for j in range(5):
        pony=next(o for o in scene.objects if o.name.startswith('33 Pony '+str(j)+' '))
        pivot=bpy.data.objects.new('33 转台 '+str(j+1),None)
        scene.collection.objects.link(pivot)
        pivot.location=(24.801-.471,-39.536+(.427,1.752,2.953,4.058,5.143)[j],.545)
        pivot.empty_display_size=.12
        pony.parent=pivot
        pony.matrix_parent_inverse=Matrix.Translation(-pivot.location)
        for k in (1,2,6804):
            pivot.rotation_euler.z=0 if k==1 else -(k-2-1635)*pi/270
            pivot.keyframe_insert(data_path='rotation_euler',index=2,frame=k)
        for layer in pivot.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for key in fc.keyframe_points:key.interpolation='LINEAR'
    # One independent emission channel per lens. Frame 1 is the default view.
    def linear(x):
        return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
    for name,color in (('red','ff2b45'),('yellow','ffc32a'),('green','64fa20')):
        signal=next(o for o in scene.objects if o.name.startswith('33 Crossing signal '+name))
        slot=signal.material_slots[0]
        slot.material=slot.material.copy()
        tree=slot.material.node_tree
        channel=next(n for n in tree.nodes if n.type=='EMISSION').inputs[0]
        for link in list(channel.links):tree.links.remove(link)
        previous=None
        for k in range(1,scene.frame_end+1):
            phase=(k-2-2919)%960
            active='green' if k==1 or phase>=481 else 'red' if phase<241 else 'yellow'
            paint=color if name==active else '191d26'
            if paint==previous:continue
            if previous:channel.keyframe_insert(data_path='default_value',frame=k-1)
            channel.default_value=[linear(n/255) for n in bytes.fromhex(paint)]+[1]
            channel.keyframe_insert(data_path='default_value',frame=k)
            previous=paint
        for layer in tree.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for key in fc.keyframe_points:key.interpolation='CONSTANT'
    scene.frame_set(1)
