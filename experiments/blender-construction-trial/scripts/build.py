"""Disposable Blender construction and evidence runner, owned by Main."""
import argparse, hashlib, json, math, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import bmesh
import bpy
from mathutils import Vector
import recipe, limbs, render_scene


def primitive_mesh(t):
    if t['kind']=='ellipsoid':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=t['center'])
        ob=bpy.context.object; ob.scale=t['radii']
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    else:
        pts=[Vector(p) for p in t['points']]; rs=t['radii']; verts=[]; faces=[]; n=24
        # Interpolation of stations preserves dependency endpoints; no per-character edits.
        samples=[]
        for i in range(len(pts)-1):
            for j in range(3):
                a=j/3; samples.append((pts[i].lerp(pts[i+1],a),[rs[i][k]*(1-a)+rs[i+1][k]*a for k in (0,1)]))
        samples.append((pts[-1],rs[-1]))
        for i,(p,r) in enumerate(samples):
            direction=(samples[min(i+1,len(samples)-1)][0]-samples[max(i-1,0)][0]).normalized()
            u=Vector((1,0,0));u-=direction*u.dot(direction)
            if u.length <.05:
                u=Vector((0,1,0));u-=direction*u.dot(direction)
            u.normalize();v=direction.cross(u).normalized()
            for k in range(n):
                ang=2*math.pi*k/n;verts.append(tuple(p+u*(r[0]*math.cos(ang))+v*(r[1]*math.sin(ang))))
        for i in range(len(samples)-1):
            for k in range(n):
                a=i*n+k;b=i*n+(k+1)%n;faces.append((a,b,b+n,a+n))
        faces.append(tuple(reversed(range(n))));faces.append(tuple((len(samples)-1)*n+k for k in range(n)))
        me=bpy.data.meshes.new(t['name']);me.from_pydata(verts,[],faces);me.update()
        ob=bpy.data.objects.new(t['name'],me);bpy.context.collection.objects.link(ob)
    ob.name=t['name'];ob['source_id']=t.get('source_id','trial.'+t['region']);return ob


def distance(p,a,b):
    ab=b-a; alpha=max(0,min(1,(p-a).dot(ab)/ab.length_squared));return (p-a-ab*alpha).length


def cleanup_voxel_fragments(skin,voxel):
    mesh=skin.data;adj=[[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a,b=edge.vertices;adj[a].append(b);adj[b].append(a)
    unseen=set(range(len(adj)));components=[]
    while unseen:
        stack=[unseen.pop()];indices=[]
        while stack:
            a=stack.pop();indices.append(a)
            for b in adj[a]:
                if b in unseen:unseen.remove(b);stack.append(b)
        components.append(indices)
    largest=max(range(len(components)),key=lambda i:len(components[i]))
    threshold=min(.002,voxel*.125)
    removed=[];remove_indices=[]
    for i,indices in enumerate(components):
        if i==largest or len(indices)>8:continue
        points=[mesh.vertices[index].co for index in indices]
        bounds=[[min(point[axis] for point in points),max(point[axis] for point in points)] for axis in range(3)]
        if max(high-low for low,high in bounds)<=threshold:
            removed.append(dict(vertex_count=len(indices),bounds=bounds))
            remove_indices.extend(indices)
    if removed:
        bm=bmesh.new();bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        delete_verts=[bm.verts[index] for index in remove_indices]
        bmesh.ops.delete(bm,geom=delete_verts,context='VERTS')
        bm.to_mesh(mesh);bm.free();mesh.update()
    return dict(before_component_vertex_counts=[len(indices) for indices in components],
                size_threshold_vertices=8,max_bbox_span_m=threshold,removed=removed)


def make_skin(tissues,voxel):
    obs=[primitive_mesh(t) for t in tissues]
    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:ob.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.join();skin=bpy.context.object;skin.name='Skin'
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    mod=skin.modifiers.new('tissue_union','REMESH');mod.mode='VOXEL';mod.voxel_size=voxel;mod.use_smooth_shade=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    smooth=skin.modifiers.new('bounded_skin_relaxation','SMOOTH');smooth.factor=.5;smooth.iterations=4
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    fragment_cleanup=cleanup_voxel_fragments(skin,voxel)
    for polygon in skin.data.polygons:polygon.use_smooth=True
    return skin,fragment_cleanup


def bind(skin,r):
    data=bpy.data.armatures.new('Source-derived skeleton');rig=bpy.data.objects.new('Rig',data);bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    for b in r['bones']:
        bone=data.edit_bones.new(b['name']);bone.head=b['head'];bone.tail=b['tail']
        if b['parent']:bone.parent=data.edit_bones[b['parent']]
    bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
    for b in r['bones']:skin.vertex_groups.new(name=b['name'])
    segs=[(Vector(b['head']),Vector(b['tail'])) for b in r['bones']]
    # Source-region locality prevents a nearby hanging hand from owning hip skin.
    rows=[]
    for v in skin.data.vertices:
        raw=[]
        for bone,(a,b) in zip(r['bones'],segs):
            name=bone['name'];d=distance(v.co,a,b)
            arm=any(k in name for k in ('arm','hand','clavicle'))
            leg=any(k in name for k in ('thigh','shin','foot'))
            gate=1.
            if arm and v.co.z<1.33:
                side='L' if v.co.x>=0 else 'R'
                route=[r['landmarks'][part+'.'+side] for part in ('shoulder','elbow','wrist','hand')]
                axis_x=abs(route[-1][0])
                for upper,lower in zip(route,route[1:]):
                    if v.co.z>=lower[2]:
                        alpha=max(0.,min(1.,(upper[2]-v.co.z)/(upper[2]-lower[2])))
                        axis_x=abs(upper[0]*(1-alpha)+lower[0]*alpha);break
                # Medial support follows source arm route and tissue fullness,
                # rather than a fixed X threshold that leaks into a full hip.
                boundary=axis_x-.082*r['controls']['fullness']
                gate=max(0.,min(1.,(abs(v.co.x)-boundary)/.035))
            if leg and v.co.z>1.08:gate=max(0.,1-(v.co.z-1.08)/.09)
            if name in ('pelvis','spine','neck','head') and abs(v.co.x)>.22:
                gate=max(0.,1-(abs(v.co.x)-.22)/.08)
            if name.endswith('.L') and v.co.x<-.025:gate*=max(0.,1-(-v.co.x-.025)/.08)
            if name.endswith('.R') and v.co.x>.025:gate*=max(0.,1-(v.co.x-.025)/.08)
            raw.append(gate*math.exp(-(d/.065)**2))
        total=sum(raw)
        if total<1e-100:raise ValueError('Unbound vertex')
        rows.append([x/total for x in raw])
    neighbors=[[] for _ in skin.data.vertices]
    for edge in skin.data.edges:
        a,b=edge.vertices;neighbors[a].append(b);neighbors[b].append(a)
    for iteration in range(6):
        rows=[[.55*w+.45*sum(rows[j][i] for j in neighbors[v])/len(neighbors[v])
               for i,w in enumerate(row)] for v,row in enumerate(rows)]
    all_weights=[];regions=[]
    for v,row in enumerate(rows):
        total=sum(row);weights=[(i,w/total) for i,w in enumerate(row) if w/total>1e-6]
        total=sum(w for i,w in weights);weights=[(i,w/total) for i,w in weights]
        for i,w in weights:skin.vertex_groups[i].add([v],w,'REPLACE')
        all_weights.append(weights);regions.append(r['bones'][max(weights,key=lambda t:t[1])[0]]['region'])
    mod=skin.modifiers.new('source_weights_pose','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=False
    return rig,all_weights,regions


def set_pose(rig,posed):
    for bone in rig.pose.bones:bone.rotation_mode='XYZ';bone.rotation_euler=(0,0,0)
    if posed:
        # Local X produces sagittal flexion; local Z abducts source-aligned limb axes.
        for name,angles in {'upper_arm.L':(18,0,-24),'upper_arm.R':(-12,0,16),
                            'forearm.L':(25,0,0),'forearm.R':(15,0,0),
                            'thigh.L':(-15,0,4),'thigh.R':(8,0,-3),
                            'shin.L':(22,0,0),'shin.R':(10,0,0),
                            'spine':(0,0,4)}.items():
            rig.pose.bones[name].rotation_euler=tuple(math.radians(x) for x in angles)
    bpy.context.view_layer.update()


def geometry_report(skin):
    mesh=skin.data;adj=[[] for _ in mesh.vertices];counts={}
    for edge in mesh.edges:
        a,b=edge.vertices;adj[a].append(b);adj[b].append(a)
    unseen=set(range(len(adj))); components=[]
    while unseen:
        stack=[unseen.pop()];count=0
        while stack:
            a=stack.pop();count+=1
            for b in adj[a]:
                if b in unseen:unseen.remove(b);stack.append(b)
        components.append(count)
    for face in mesh.polygons:
        vs=face.vertices
        for i,a in enumerate(vs):
            key=tuple(sorted((a,vs[(i+1)%len(vs)])));counts[key]=counts.get(key,0)+1
    coords=[[round(x,7) for x in v.co] for v in mesh.vertices]
    faces=[list(p.vertices) for p in mesh.polygons]
    return dict(vertices=len(coords),faces=len(faces),components=components,
                nonmanifold_edges=sum(n!=2 for n in counts.values()),
                finite=all(math.isfinite(x) for p in coords for x in p),
                mesh_sha256=hashlib.sha256(json.dumps([coords,faces],separators=(',',':')).encode()).hexdigest())


def material(name,color):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1);mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF');bsdf.inputs['Base Color'].default_value=(*color,1);bsdf.inputs['Roughness'].default_value=.8
    return mat


def overlay_objects(rig,r,tissues):
    obs=[]; gold=material('Structure',(1,.32,.035));green=material('Tissue anchors',(.035,.38,.25))
    for b in r['bones']:
        pb=rig.pose.bones[b['name']];a=rig.matrix_world@pb.head;z=rig.matrix_world@pb.tail
        t=dict(kind='loft',name='structure.'+b['name'],region=b['region'],points=[tuple(a),tuple(z)],radii=[(.008,.008),(.008,.008)])
        ob=primitive_mesh(t);ob.data.materials.append(gold);obs.append(ob)
    for name in ['clavicle.L','clavicle.R','shoulder.L','shoulder.R','pelvic_rim.L','pelvic_rim.R','hip.L','hip.R']:
        p=Vector(r['landmarks'][name]);parent='spine' if 'clavicle' in name or 'shoulder' in name else 'pelvis'
        p=rig.pose.bones[parent].matrix@rig.data.bones[parent].matrix_local.inverted()@p
        ob=primitive_mesh(dict(kind='ellipsoid',name='anchor.'+name,region='anchor',center=tuple(p),radii=(.016,.016,.016)))
        ob.data.materials.append(green);obs.append(ob)
    return obs


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--context',choices=['human','anthro'],default='human');parser.add_argument('--width',type=float,default=1);parser.add_argument('--length',type=float,default=1);parser.add_argument('--fullness',type=float,default=1);parser.add_argument('--views',default='front,side,rear,threequarter');parser.add_argument('--no-render',action='store_true');parser.add_argument('--render-poses',default='rest,pose');parser.add_argument('--voxel',type=float,default=.016);parser.add_argument('--export',action='store_true');parser.add_argument('--layers',action='store_true');parser.add_argument('--probe-landmark',choices=['shoulder.L','pelvic_rim.L'])
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(args.output);out.mkdir(parents=True,exist_ok=False);started=time.monotonic()
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    r=recipe.make_recipe(args.context,args.width,args.length,args.fullness)
    if args.probe_landmark:
        if not args.no_render:raise ValueError('Landmark injection is an unposed dependency probe only')
        p=list(r['landmarks'][args.probe_landmark]);p[0]+=.02;r['landmarks'][args.probe_landmark]=p
    ts=recipe.make_core_tissues(r)+limbs.make_tissues(r)
    skin,fragment_cleanup=make_skin(ts,args.voxel);rig,weights,regions=bind(skin,r);report=geometry_report(skin)
    report['voxel_fragment_cleanup']=fragment_cleanup
    clay=material('Neutral clay',(.48,.51,.55));render_scene.configure_scene();skin.data.materials.clear();skin.data.materials.append(clay)
    posed_points={}; matrices={}
    for pose in ('rest','pose'):
        set_pose(rig,pose=='pose'); dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
        points=[list(v.co) for v in me.vertices];posed_points[pose]=points;ev.to_mesh_clear()
        matrices[pose]={b.name:[list(row) for row in b.matrix@rig.data.bones[b.name].matrix_local.inverted()] for b in rig.pose.bones}
        report[pose]=dict(finite=all(math.isfinite(x) for p in points for x in p),bounds=[[min(p[k] for p in points),max(p[k] for p in points)] for k in range(3)])
        if not args.no_render and pose in args.render_poses.split(','):
            for view in args.views.split(','):render_scene.render_view(str(out/f'{pose}-{view}.png'),view)
            # Real translucent skin overlay, no projection shift of skeleton.
            nodes=clay.node_tree.nodes;links=clay.node_tree.links;bsdf=nodes.get('Principled BSDF');output=nodes.get('Material Output');mix=nodes.new('ShaderNodeMixShader');transparent=nodes.new('ShaderNodeBsdfTransparent');mix.inputs[0].default_value=.16;links.new(transparent.outputs[0],mix.inputs[1]);links.new(bsdf.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],output.inputs['Surface'])
            overlays=overlay_objects(rig,r,ts);render_scene.render_view(str(out/f'{pose}-overlay.png'),'threequarter')
            for ob in overlays:bpy.data.objects.remove(ob,do_unlink=True)
            links.new(bsdf.outputs[0],output.inputs['Surface']);nodes.remove(mix);nodes.remove(transparent)
    if args.layers and not args.no_render:
        set_pose(rig,False);skin.hide_render=True;layer_objects=[]
        layer_mats=[material('Layer '+str(i),color) for i,color in enumerate([(.28,.38,.48),(.05,.45,.24),(.15,.3,.68)])]
        for t in ts:
            ob=primitive_mesh(t);color=1 if 'deltoid' in t['name'] or 'clavicle' in t['name'] else 2 if 'gluteal' in t['name'] or 'thigh' in t['name'] else 0
            ob.data.materials.append(layer_mats[color]);layer_objects.append(ob)
        render_scene.render_view(str(out/'tissue-layer.png'),'threequarter')
        for ob in layer_objects:bpy.data.objects.remove(ob,do_unlink=True)
        skin.hide_render=False
    report.update(context=args.context,controls=r['controls'],elapsed_seconds=time.monotonic()-started,voxel=args.voxel,probe_landmark=args.probe_landmark,blender_version=bpy.app.version_string,weight_sum_max_error=max(abs(sum(w for i,w in row)-1) for row in weights),region_counts={k:regions.count(k) for k in set(regions)},recipe_sha256=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest())
    (out/'recipe.json').write_text(json.dumps(r,indent=2));(out/'tissues.json').write_text(json.dumps(ts,indent=2));(out/'metrics.json').write_text(json.dumps(report,indent=2))
    if args.export:
        bundle=dict(format='trial-lbs-v1',vertices=[list(v.co) for v in skin.data.vertices],faces=[list(p.vertices) for p in skin.data.polygons],bones=r['bones'],weights=weights,regions=regions,matrices=matrices,expected_posed_vertices=posed_points['pose'],pose_operation='linear blend skinning; no live corrective')
        (out/'thin-export.json').write_text(json.dumps(bundle,separators=(',',':')))
    set_pose(rig,False);bpy.ops.wm.save_as_mainfile(filepath=str(out/'body.blend'));print('TRIAL_REPORT '+json.dumps(report),flush=True)

if __name__=='__main__':main()
