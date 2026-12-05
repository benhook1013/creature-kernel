"""Pinned experimental morphology -> landmarks -> tissue; no canonical CK graph."""
import math

RANGES = {'width': (.9, 1.1), 'length': (.94, 1.06), 'fullness': (.85, 1.15)}

def make_recipe(context, width=1., length=1., fullness=1.):
    if context not in ('human', 'anthro'):
        raise ValueError('Unsupported context')
    controls = dict(width=width, length=length, fullness=fullness)
    for key, value in controls.items():
        if not isinstance(value, (int,float)) or not math.isfinite(value) or not RANGES[key][0] <= value <= RANGES[key][1]:
            raise ValueError('Unsupported '+key)
    lift = .84*(length-1)
    lm = {'root':(0,0,.91+lift), 'waist':(0,0,1.13+lift),
          'sternum':(0,-.075,1.40+lift), 'chest':(0,0,1.40+lift),
          'neck':(0,0,1.55+lift), 'head':(0,-.015,1.72+lift),
          'crown':(0,0,1.84+lift)}
    for side,sgn in [('L',1),('R',-1)]:
        shoulder=(sgn*.215*width,0,1.47+lift)
        elbow=(shoulder[0]+sgn*.115*length,0,shoulder[2]-.285*length)
        wrist=(elbow[0]+sgn*.055*length,-.012,elbow[2]-.25*length)
        hip=(sgn*.097*width,0,.94+lift)
        knee=(sgn*.105*width,-.025,.51+.40*(length-1))
        ankle=(sgn*.105*width,.025 if context=='anthro' else 0,.16 if context=='anthro' else .095)
        lm.update({f'shoulder.{side}':shoulder, f'clavicle.{side}':(sgn*.065*width,0,1.49+lift),
                   f'elbow.{side}':elbow,f'wrist.{side}':wrist,
                   f'hand.{side}':(wrist[0]+sgn*.018,-.025,wrist[2]-.085),
                   f'hip.{side}':hip,f'pelvic_rim.{side}':(sgn*.145*width,.025,1.015+lift),
                   f'knee.{side}':knee,f'ankle.{side}':ankle,
                   f'pad.{side}':(sgn*.105*width,-.055,.065),
                   f'toe.{side}':(sgn*.105*width,-.14 if context=='anthro' else -.12,.045)})
    lm['tail_base']=(0,.095,.99+lift); lm['tail_mid']=(0,.29,.78+lift); lm['tail_tip']=(0,.41,.38+lift)
    # Coarse ribcage support: inlet, main barrel and lower costal margin.
    # These are structural dimensions, independent of tissue fullness. The
    # shoulder/clavicle girdle and sternum locate the cage in both contexts.
    thorax_span=(lm['shoulder.L'][0]-lm['shoulder.R'][0])*.5
    inlet_z=(lm['clavicle.L'][2]+lm['clavicle.R'][2])*.5-.04
    lower_z=lm['waist'][2]+(lm['chest'][2]-lm['waist'][2])*.44
    for name,z,span,front,back in (
            ('ribcage_upper',inlet_z,thorax_span*.69,.076,.093),
            ('ribcage_body',lm['chest'][2]-.055,thorax_span*.80,.100,.112),
            ('ribcage_lower',lower_z,thorax_span*.75,.084,.106)):
        center_y=lm['chest'][1]
        front_y=lm['sternum'][1]-(front-.075)
        lm.update({name+'.L':(lm['chest'][0]+span,center_y,z),
                   name+'.R':(lm['chest'][0]-span,center_y,z),
                   name+'.front':(lm['chest'][0],front_y,z),
                   name+'.back':(lm['chest'][0],center_y+back,z)})
    bones=[]
    def bone(name,head,tail,parent,region):
        bones.append(dict(name=name,head=lm[head],tail=lm[tail],parent=parent,region=region,
                          source_id='trial.'+region,head_landmark=head,tail_landmark=tail))
    bone('pelvis','root','waist',None,'pelvis'); bone('spine','waist','chest','pelvis','thorax')
    bone('neck','chest','neck','spine','neck');bone('head','neck','crown','neck','head')
    for side in ('L','R'):
        bone('clavicle.'+side,'clavicle.'+side,'shoulder.'+side,'spine','shoulder.'+side)
        bone('upper_arm.'+side,'shoulder.'+side,'elbow.'+side,'clavicle.'+side,'upper_arm.'+side)
        bone('forearm.'+side,'elbow.'+side,'wrist.'+side,'upper_arm.'+side,'forearm.'+side)
        bone('hand.'+side,'wrist.'+side,'hand.'+side,'forearm.'+side,'hand.'+side)
        bone('thigh.'+side,'hip.'+side,'knee.'+side,'pelvis','thigh.'+side)
        bone('shin.'+side,'knee.'+side,'ankle.'+side,'thigh.'+side,'shin.'+side)
        bone('foot.'+side,'ankle.'+side,'toe.'+side,'shin.'+side,'foot.'+side)
    if context=='anthro':
        bone('tail.0','tail_base','tail_mid','pelvis','tail');bone('tail.1','tail_mid','tail_tip','tail.0','tail')
    return dict(version=1,context=context,controls=controls,landmarks=lm,bones=bones,
                dependencies={'shoulder':['sternum','clavicle.L','shoulder.L','elbow.L'],
                              'hip':['pelvic_rim.L','hip.L','knee.L'],
                              'axial':['root','waist','sternum','chest','neck',
                                       'clavicle.L','clavicle.R',
                                       'pelvic_rim.L','pelvic_rim.R','hip.L','hip.R']+
                                      [name+'.'+side for name in
                                       ('ribcage_upper','ribcage_body','ribcage_lower')
                                       for side in ('L','R','front','back')]},seed=0)


def make_core_tissues(recipe):
    c=recipe['controls']; f=c['fullness']; lm=recipe['landmarks']; lift=lm['waist'][2]-1.13
    def ell(name,region,center,radii,anchors):
        return dict(kind='ellipsoid',name=name,region=region,center=center,radii=radii,
                    attachments=anchors,source_id='trial.'+region)
    def mix(a,b,t):
        return tuple(a[i]*(1-t)+b[i]*t for i in range(3))
    def cage_section(name,padding):
        left,right,front,back=[lm[name+'.'+side] for side in ('L','R','front','back')]
        center=((left[0]+right[0])*.5,(front[1]+back[1])*.5,
                (left[2]+right[2]+front[2]+back[2])*.25)
        return center,((left[0]-right[0])*.5+padding*f,
                       (back[1]-front[1])*.5+padding*f)
    lower,lower_r=cage_section('ribcage_lower',.014)
    barrel,barrel_r=cage_section('ribcage_body',.016)
    upper,upper_r=cage_section('ribcage_upper',.014)
    rim=mix(lm['pelvic_rim.L'],lm['pelvic_rim.R'],.5)
    hip=mix(lm['hip.L'],lm['hip.R'],.5)
    pelvic_span=(lm['pelvic_rim.L'][0]-lm['pelvic_rim.R'][0])*.5
    hip_span=(lm['hip.L'][0]-lm['hip.R'][0])*.5
    costal_span=(lm['ribcage_lower.L'][0]-lm['ribcage_lower.R'][0])*.5
    # The anterior abdominal wall bridges the costal front and iliac envelope;
    # the posterior lumbar wall contracts toward the hip support independently.
    # Their structural midpoint fixes placement before symmetric soft padding
    # is added, so fullness changes radii only, never centers or supports.
    rim_depth=.075
    abdominal_front=lm['ribcage_lower.front'][1]*.6+(rim[1]-rim_depth)*.4
    lumbar_back=lm['ribcage_lower.back'][1]*.68+hip[1]*.32
    waist=(lm['waist'][0],(abdominal_front+lumbar_back)*.5,lm['waist'][2])
    waist_r=((pelvic_span+costal_span)*.43+.012*f,
             (lumbar_back-abdominal_front)*.5+.014*f)
    # Leave the upper pelvic envelope inside the seated posterior tissue mass,
    # rather than making its rim a competing high buttock prominence.
    rim_r=(pelvic_span+.014*f,rim_depth+.017*f)
    hip_r=(hip_span+.059*f,.085+.020*f)
    clavicle=mix(lm['clavicle.L'],lm['clavicle.R'],.5)
    shoulder_span=(lm['shoulder.L'][0]-lm['shoulder.R'][0])*.5
    sections=[(mix(lm['root'],hip,-2.5),(hip_span*.72+.014*f,.059+.012*f)),
              (mix(lm['root'],hip,-1.0),(hip_span*1.15+.018*f,.075+.015*f)),
              (mix(hip,rim,.20),hip_r),
              (rim,rim_r),
              (mix(rim,waist,.5),tuple(rim_r[i]*.4+waist_r[i]*.6 for i in range(2))),
              (waist,waist_r),
              (mix(waist,lower,.5),tuple(waist_r[i]*.6+lower_r[i]*.4 for i in range(2))),
              (lower,lower_r),(barrel,barrel_r),(upper,upper_r),
              (clavicle,(shoulder_span*.56+.014*f,.065+.014*f)),
              (mix(clavicle,lm['neck'],.55),(.068+.009*f,.053+.010*f)),
              (mix(lm['neck'],lm['head'],.12),(.049+.010*f,.047+.010*f))]
    sources=recipe['dependencies']['axial']
    tissues=[dict(kind='loft',name='axial_body',region='torso',
                  points=[point for point,radii in sections],
                  radii=[radii for point,radii in sections],sources=sources,
                  attachments=sources,source_id='trial.torso')]
    tissues.append(ell('cranium','head',(0,.01,1.718+lift),(.098,.091,.125),['neck','head']))
    tissues.append(ell('jaw','head',(0,-.032,1.65+lift),(.075,.076,.074),['head']))
    if recipe['context']=='human':
        tissues.append(ell('face','head',(0,-.064,1.70+lift),(.074,.049,.087),['head']))
        tissues.append(ell('nose','head',(0,-.112,1.70+lift),(.015,.021,.032),['head']))
        for side,sgn in [('L',1),('R',-1)]:
            tissues.append(ell('ear.'+side,'head',(sgn*.098,.002,1.716+lift),(.017,.024,.036),['head']))
    else:
        tissues.append(ell('muzzle','head',(0,-.096,1.665+lift),(.064,.108,.049),['head']))
        for side,sgn in [('L',1),('R',-1)]:
            tissues.append(dict(kind='loft',name='ear.'+side,region='head',
                points=[(sgn*.068,.015,1.79+lift),(sgn*.083,.012,1.85+lift),(sgn*.093,.015,1.92+lift)],
                radii=[(.035,.031),(.024,.019),(.003,.003)], attachments=['head'],source_id='trial.head'))
    return tissues
