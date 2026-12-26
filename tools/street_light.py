"""Small-radius ambient visibility, localized to the junction. Leave the
interior alley and its lightmaps alone. Ray probes and vehicle base coats
are baked into 2.blend and remain available to the web export."""
import numpy as np
from street_layout import S,Y

GAIN = {'live':1.39, 'portrait':1.28, 'store':1.16, 'group':1.18, 'winter':1.31,
        'trafficA':1.58, 'trafficB':1.96, 'network':1.17, 'shadow':.84}

def bake(objects,tag,layer):
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    batches=[]
    verts=[]
    tris=[]
    offset=0
    def data(items, name, dim, dtype=np.float32):
        out=np.empty(dim*len(items),dtype)
        items.foreach_get(name,out)
        return out.reshape(-1,dim)
    for ob in objects:
        if ob.get(tag)!='paint' or not ob.name.startswith(('东侧','西楼','广场东','广场西','东段','北侧')):
            continue
        mesh=ob.data
        p=data(mesh.vertices,'co',3)
        n=data(mesh.vertex_normals,'vector',3)
        verts.append(p)
        tris.append(data(mesh.loop_triangles,'vertices',3,np.int32)+offset)
        batches.append((mesh,p,n))
        offset+=len(p)
    if not offset:
        return
    bvh=BVHTree.FromPolygons(np.vstack(verts).tolist(),np.vstack(tris).tolist(),all_triangles=True)
    # Cosine-weighted short-range hemisphere. The palette already includes
    # deep ambient, so limit the maximum reduction on hidden returns.
    phi=np.arange(10)*2.3999632
    t=np.arange(10)/10+.05
    samples=np.column_stack((np.sqrt(t)*np.sin(phi),np.sqrt(t)*np.cos(phi),np.sqrt(1-t)))
    count=0
    for mesh,p,n in batches:
        attr=mesh.color_attributes[layer]
        c=data(attr.data,'color',4)
        z=p[:,2]/S
        key=np.clip((n[:,2]+.51)*.52,0,1)
        near=np.abs(p[:,0])<35
        # Sample the broader planes of the distant facades and every
        # brick, pane, AC housing, plinth and metal awning on street level.
        area=data(mesh.polygons,'area',1).ravel()
        sizes=data(mesh.polygons,'loop_total',1,np.int32).ravel()
        selected=(np.repeat(area,sizes)>np.where(near&(z<6),.016,.82)) & (z<36.)
        selected &= (c[:,0]<.7) & (np.abs(n[:,2])<.97)
        ids=np.flatnonzero(selected)
        occ=np.ones(len(p),np.float32)
        if len(ids):
            centers=np.repeat(data(mesh.polygons,'center',3),sizes,axis=0)
            u=p[ids]*.982+centers[ids]*.018+n[ids]*.008
            tangent=np.stack((n[ids,1],-n[ids,0],np.zeros(len(ids))),axis=1)
            tangent/=np.maximum(.001,np.linalg.norm(tangent,axis=1,keepdims=True))
            v=np.cross(n[ids],tangent)
            dirs=(samples[:,0,None]*tangent[:,None,:]+samples[:,1,None]*v[:,None,:]+
                  samples[:,2,None]*n[ids,None,:])
            ray=bvh.ray_cast
            for i,a,row in zip(ids,u.tolist(),dirs):
                origin=Vector(a)
                total=0.
                for d in row.tolist():
                    dist=ray(origin,d,.873)[3]
                    if dist is not None:
                        total+=1.-dist/.873
                occ[i]=1.-.046*total
            count+=len(ids)
        # Slight weathering follows the building, including in the packed
        # Blender mesh. Keep fluorescent signs and lit windows untouched.
        u = .713*p[:,0]+1.11*p[:,1]
        stain = .033*np.sin(u*2.17+.23*z)+.039*np.cos(3.86*z-.665*u)
        under = .135*np.exp(-np.maximum(0,z-.11)*4.)
        coat = np.clip(1.5-2.8*c[:,:3].max(axis=1),0,1)
        c[:,:3]*=(occ*(1.025+.115*key)*(1+coat*(stain-under)))[:,None]
        attr.data.foreach_set('color',c.ravel())
    print('2 street AO',count,'probes',flush=True)


def finish(key,p,v):
    """Illuminated trims and vehicle paint at the body control points."""
    x,y,z=((p-np.float32([0,Y,0]))/S).T
    if key=='paint.metal':
        # Keep the emitting strip at one temperature down to the plinth.
        lit = (v[:,2]>.4)&(v[:,1]>.21)&(v[:,0]<.34)&(np.abs(x+2.429)<.026)&(np.abs(y+10.136)<.008)
        v*=np.where((z>.18)&(z<1.),.72,1.09)[:,None]
        v[lit]=(.142,.491,1.)
        return
    v*=np.interp(z,(0,.26,.49,.78,1.,1.78),(.30,.43,.59,1.,1.08,.95))[:,None]
    tone=key.split('.')[1]
    if tone=='red':
        v*=.828
    if tone in ('pewter','gold','silver'):
        cx,cy,ang={'pewter':(13.75,-11.59,2.356194),'gold':(20.40,-17.42,2.356194),
                   'silver':(-17.12,-18.41,.44)}[tone]
        along=(x-cx)*np.cos(ang)+(y-cy)*np.sin(ang)
        center,spread=(1.061,.59) if tone=='silver' else (1.204,.514)
        band=np.exp(-((z-.755)/.085)**2-((along-center)/(spread*.796))**2)
        band*=np.clip((v[:,0]-.068)*18,0,1)
        v+=band[:,None]*np.float32([.65,.586,.545] if tone=='silver' else [.627,.58,.493])
    if tone=='camper':
        west = (x+19.27)*np.cos(.79)+(y+16.94)*np.sin(.79)
        near = (-(x+13.048)-(y+10.676))*.707
        cab = np.where(x < -16.1, west, near)
        # The box body is shaded by the overhang. Windshield and doors
        # return the soft pearl light that falls on the cab.
        light=np.where((cab>.792) & (cab<3.5),1.12,.801)
        v*=light[:,None]
        v[(z<.422)&(v[:,0]>.014)]*=1.468
    v[:]=v.clip(0,1)
