# Reloj de lujo modelado por código (Blender 5). Unidades: 1 = 1 mm.
# Uso:
#   blender -b -P reloj.py -- still <id> <salida.png> [muestras]
#   blender -b -P reloj.py -- anim  <id> <carpeta_frames/> [muestras]
import bpy, bmesh, math, sys
from math import sin, cos, pi, radians
from mathutils import Vector

ARG = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['still','clasico-azul','/tmp/reloj.png']
MODO, PID, SALIDA = ARG[0], ARG[1], ARG[2]
MUESTRAS = int(ARG[3]) if len(ARG) > 3 else (40 if MODO == 'anim' else 128)
import os as _os
PCT = int(_os.environ.get('PCT', '100'))
NOMBRE = 'TU MARCA'      # PENDIENTE: nombre de la tienda en la esfera
FECHA = '28'

F_SERIF = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
F_SANS  = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'

MODELOS = {
  'buceo-negro':   dict(metal='acero', esfera='negro', laca=True, bisel='buceo', inserto='negro', pulsera='oyster', fecha=True, deporte=True, guardas=True, texto2='300 m · AUTOMATIC'),
  'buceo-verde':   dict(metal='acero', esfera='verde', laca=False, bisel='buceo', inserto='verde', pulsera='oyster', fecha=True, deporte=True, guardas=True, texto2='300 m · AUTOMATIC'),
  'gmt-rojo-azul': dict(metal='acero', esfera='negro', laca=True, bisel='gmt', inserto='pepsi', pulsera='jubilee', fecha=True, deporte=True, guardas=True, gmt=True, texto2='GMT · AUTOMATIC'),
  'clasico-azul':  dict(metal='acero', esfera='azul', bisel='estriado', pulsera='jubilee', fecha=True, texto2='AUTOMATIC'),
  'clasico-bicolor': dict(metal='bicolor', esfera='champan', bisel='estriado', pulsera='jubilee', fecha=True, texto2='AUTOMATIC'),
  'presidente-oro': dict(metal='oro', esfera='verde', bisel='estriado', pulsera='president', fecha=True, dia=True, texto2='AUTOMATIC'),
  'crono-panda':   dict(metal='acero', esfera='blanco', laca=True, bisel='taquimetro', inserto='negro', pulsera='oyster', crono=True, texto2=''),
  'oyster-menta':  dict(metal='acero', esfera='menta', laca=True, bisel='liso', pulsera='oyster', texto2='AUTOMATIC'),
}
P = MODELOS[PID]

# ---------------------------------------------------------------- escena
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = MUESTRAS
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.015
sc.cycles.use_denoising = True
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 10
sc.cycles.glossy_bounces = 6
sc.cycles.transmission_bounces = 8
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.blur_glossy = 0.5
sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.color_depth = '8'

# ---------------------------------------------------------------- materiales
def principled(nombre, color, metal=0.0, rough=0.2, aniso=0.0, tangente=None, coat=0.0, emision=None, transm=0.0, ior=1.5, alpha=1.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = ior
    if aniso:
        b.inputs['Anisotropic'].default_value = aniso
        t = nt.nodes.new('ShaderNodeTangent'); t.direction_type = 'RADIAL'; t.axis = tangente or 'Z'
        nt.links.new(t.outputs['Tangent'], b.inputs['Tangent'])
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.03
    if transm:
        b.inputs['Transmission Weight'].default_value = transm
    if emision:
        b.inputs['Emission Color'].default_value = (*emision[0], 1)
        b.inputs['Emission Strength'].default_value = emision[1]
    return m

ACERO = (0.62, 0.62, 0.64); ORO = (1.0, 0.70, 0.33); ORO_B = (0.80, 0.80, 0.82)
M = {}
M['acero_pul'] = principled('acero_pul', ACERO, 1, 0.07)
M['acero_cep'] = principled('acero_cep', ACERO, 1, 0.24, aniso=0.7, tangente='X')
M['oro_pul']   = principled('oro_pul', ORO, 1, 0.08)
M['oro_cep']   = principled('oro_cep', ORO, 1, 0.22, aniso=0.7, tangente='X')
M['blanco_pul']= principled('blanco_pul', ORO_B, 1, 0.13)
M['lume']      = principled('lume', (0.86, 0.88, 0.80), 0, 0.45)
M['impresion'] = principled('impresion', (0.88, 0.88, 0.86), 0, 0.35)
M['tinta']     = principled('tinta', (0.01, 0.01, 0.012), 0, 0.35)
M['disco']     = principled('disco', (0.92, 0.92, 0.90), 0, 0.5)
M['vidrio']    = principled('vidrio', (1, 1, 1), 0, 0.0, transm=1.0, ior=1.12)
def mat_cristal():
    m = bpy.data.materials.new('cristal'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.02
    fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.25
    mx = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputMaterial')
    mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = 0.35; nt.links.new(fr.outputs[0], mt.inputs[0]); nt.links.new(mt.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    return m
M['cristal'] = mat_cristal()
M['rehaut']    = principled('rehaut', (0.5, 0.5, 0.52), 1, 0.38)
ESF = {'negro':(0.006,0.006,0.007), 'azul':(0.012,0.055,0.25), 'verde':(0.008,0.11,0.035),
       'blanco':(0.82,0.82,0.80), 'champan':(0.70,0.52,0.28), 'menta':(0.40,0.72,0.62)}
if P.get('laca'):
    M['esfera'] = principled('esfera', ESF[P['esfera']], 0, 0.12, coat=1.0)
else:
    M['esfera'] = principled('esfera', ESF[P['esfera']], 0.85, 0.3, aniso=0.85, tangente='Z')
INS = {'negro':(0.004,0.004,0.005), 'verde':(0.006,0.075,0.025)}
def mat_inserto():
    if P.get('inserto') == 'pepsi':
        m = bpy.data.materials.new('inserto'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
        b.inputs['Roughness'].default_value = 0.12; b.inputs['Coat Weight'].default_value = 0.8
        geo = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(geo.outputs['Object'], sep.inputs[0])
        rmp = nt.nodes.new('ShaderNodeValToRGB'); rmp.color_ramp.interpolation = 'CONSTANT'
        rmp.color_ramp.elements[0].position = 0.0; rmp.color_ramp.elements[0].color = (0.02, 0.06, 0.32, 1)
        rmp.color_ramp.elements[1].position = 0.5; rmp.color_ramp.elements[1].color = (0.42, 0.015, 0.03, 1)
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
        nt.links.new(sep.outputs['Y'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], rmp.inputs['Fac'])
        nt.links.new(rmp.outputs['Color'], b.inputs['Base Color'])
        return m
    return principled('inserto', INS.get(P.get('inserto'), INS['negro']), 0, 0.1, coat=1.0)

oro_caja = P['metal'] == 'oro'
oro_bisel = P['metal'] in ('oro', 'bicolor')
MC_PUL = M['oro_pul'] if oro_caja else M['acero_pul']
MC_CEP = M['oro_cep'] if oro_caja else M['acero_cep']
MB = M['oro_pul'] if oro_bisel else M['acero_pul']
MCENTRO = M['oro_pul'] if oro_bisel else (M['acero_pul'] if P['pulsera'] == 'jubilee' else M['acero_cep'])
if P['pulsera'] == 'oyster' and not P.get('deporte') and P['metal'] == 'acero': MCENTRO = M['acero_pul']
MMANO = M['oro_pul'] if P['metal'] == 'oro' else M['blanco_pul']

# ---------------------------------------------------------------- utilidades de geometría
GRUPOS = {}
def grupo(nombre):
    if nombre not in GRUPOS:
        e = bpy.data.objects.new('G_' + nombre, None); sc.collection.objects.link(e); GRUPOS[nombre] = e
    return GRUPOS[nombre]

def objeto(nombre, me, mat, g, suave=True, angulo=32):
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o)
    if mat: me.materials.append(mat)
    if suave:
        for pl in me.polygons: pl.use_smooth = True
        try: me.set_sharp_from_angle(angle=radians(angulo))
        except Exception: pass
    if g: o.parent = grupo(g)
    return o

def torno(nombre, perfil, mat, g, N=128, mod=None, angulo=32):
    bm = bmesh.new(); Mn = len(perfil); vs = []
    for j in range(N):
        th = 2*pi*j/N
        for i, (r, z) in enumerate(perfil):
            dr, dz = mod(th, i) if mod else (0, 0)
            rr = r + dr
            vs.append(bm.verts.new((rr*cos(th), rr*sin(th), z+dz)))
    for j in range(N):
        jn = (j+1) % N
        for i in range(Mn-1):
            try: bm.faces.new((vs[j*Mn+i], vs[jn*Mn+i], vs[jn*Mn+i+1], vs[j*Mn+i+1]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    return objeto(nombre, me, mat, g, angulo=angulo)

def prisma(nombre, pts, z0, h, mat, g, bevel=0.0, seg=2, malla=None):
    if malla is None:
        bm = bmesh.new()
        abajo = [bm.verts.new((x, y, z0)) for x, y in pts]
        f = bm.faces.new(abajo)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in r['geom']:
            if isinstance(v, bmesh.types.BMVert): v.co.z += h
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        malla = bpy.data.meshes.new(nombre); bm.to_mesh(malla); bm.free()
    o = objeto(nombre, malla, mat if not malla.materials else None, g, angulo=40)
    if bevel and len(malla.users_collection if hasattr(malla,'users_collection') else []) == 0:
        pass
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'; md.harden_normals = False
    return o

def caja(nombre, sx, sy, sz, loc, mat, g, bevel=0.15, seg=3, rot=0.0, malla=None):
    if malla is None:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        malla = bpy.data.meshes.new(nombre); bm.to_mesh(malla); bm.free()
        malla.materials.append(mat)
    o = bpy.data.objects.new(nombre, malla); sc.collection.objects.link(o)
    for pl in malla.polygons: pl.use_smooth = True
    o.location = loc; o.rotation_euler.z = rot
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'
    if g: o.parent = grupo(g)
    return o

def texto(nombre, cuerpo, tam, loc, rot, fuente, mat, g, ext=0.015, esp=1.0):
    cu = bpy.data.curves.new(nombre, 'FONT'); cu.body = cuerpo; cu.font = bpy.data.fonts.load(fuente, check_existing=True)
    cu.size = tam; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = ext; cu.space_character = esp
    cu.resolution_u = 4
    o = bpy.data.objects.new(nombre, cu); sc.collection.objects.link(o)
    cu.materials.append(mat); o.location = loc; o.rotation_euler.z = rot
    if g: o.parent = grupo(g)
    return o

def polar(r, grados):  # 0° = 12 en punto, sentido horario
    a = radians(grados); return (r*sin(a), r*cos(a))

# ---------------------------------------------------------------- CAJA
Z_TOP = 2.25
torno('caja', [(0,-6.0),(7,-5.95),(13,-5.6),(16.8,-5.0),(18.6,-4.3),(19.9,-3.6),(20.45,-2.6),(20.6,-1.0),(20.6,0.9),(20.35,1.8),(19.8,Z_TOP),(16.2,Z_TOP),(16.2,0.05),(0,0.05)], MC_PUL, 'caja', N=160)
# asas
for sxg in (-1, 1):
    for syg in (-1, 1):
        x0, x1 = 10.15*sxg, 12.7*sxg
        y0, y1 = 13.0*syg, 24.4*syg
        bm = bmesh.new()
        V = [(x0,y0,-3.7),(x1,y0,-3.7),(x1,y1,-2.7),(x0,y1,-2.7),(x0,y0,1.85),(x1,y0,1.85),(x1,y1,0.55),(x0,y1,0.55)]
        vv = [bm.verts.new(v) for v in V]
        for f in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]: bm.faces.new([vv[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('asa'); bm.to_mesh(me); bm.free()
        o = objeto('asa', me, MC_PUL, 'caja', angulo=40)
        md = o.modifiers.new('bev', 'BEVEL'); md.width = 0.9; md.segments = 4; md.limit_method = 'ANGLE'
if P.get('guardas'):
    for syg in (-1, 1):
        bm = bmesh.new()
        V = [(18.5,3.2*syg,-3.0),(22.6,4.0*syg,-2.6),(22.6,7.6*syg,-2.6),(18.0,9.6*syg,-3.0),(18.5,3.2*syg,1.4),(22.4,4.0*syg,0.8),(22.4,7.6*syg,0.8),(18.0,9.6*syg,1.4)]
        vv = [bm.verts.new(v) for v in V]
        for f in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]: bm.faces.new([vv[i] for i in f])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('guarda'); bm.to_mesh(me); bm.free()
        o = objeto('guarda', me, MC_PUL, 'caja', angulo=40)
        md = o.modifiers.new('bev', 'BEVEL'); md.width = 0.8; md.segments = 4; md.limit_method = 'ANGLE'

# ---------------------------------------------------------------- CORONA (eje X)
def corona_en(nombre, z, ang, largo, radio, estrias, g):
    perfil = [(0,20.0),(1.9,20.0),(1.9,20.9),(radio*0.92,20.9),(radio,21.3),(radio,20.9+largo-0.4),(radio*0.9,20.9+largo),(0,20.9+largo)]
    knurl = set(range(4, 6))
    o = torno(nombre, perfil, MB, g, N=144, mod=(lambda th, i: ((0.16*(1 if (int(th/(2*pi)*estrias*2) % 2) else -1)) if i in knurl else 0, 0)), angulo=50)
    o.rotation_euler = (0, radians(90), 0)
    o.location = (0, 0, z)
    if ang:
        e = bpy.data.objects.new('piv', None); sc.collection.objects.link(e); e.parent = grupo(g)
        e.rotation_euler.z = radians(ang); o.parent = e
    return o
corona_en('corona', -0.9, 0, 3.6 if not P.get('deporte') else 4.0, 3.5 if not P.get('deporte') else 3.8, 36, 'corona')
if P.get('crono'):
    for a in (38, -38): corona_en('pulsador', -0.9, a, 2.6, 2.2, 1, 'corona')

# ---------------------------------------------------------------- BISEL
def onda(th, n):
    u = (n*th/(2*pi)) % 1.0
    return 1 - abs(u - 0.5)*2   # surcos en V, crestas finas
if P['bisel'] == 'estriado':
    perfil = [(15.65,2.2),(15.65,3.45),(16.0,4.05),(16.9,4.3),(17.8,4.0),(18.9,3.45),(19.8,2.85),(20.25,2.4),(20.2,2.2),(15.65,2.2)]
    peso = {3:0.15, 4:0.9, 5:1.0, 6:0.85, 7:0.35}
    torno('bisel', perfil, MB, 'bisel', N=60*10, mod=lambda th, i: (-0.12*onda(th, 60)*peso.get(i, 0), -0.32*onda(th, 60)*peso.get(i, 0)), angulo=70)
elif P['bisel'] == 'liso':
    torno('bisel', [(15.65,2.2),(15.65,3.4),(16.1,3.9),(17.4,4.05),(19.2,3.6),(20.2,2.7),(20.2,2.2),(15.65,2.2)], MB, 'bisel', N=160, angulo=70)
else:
    canto = lambda th, i: ((0.14 if (int(th/(2*pi)*120*2) % 2) else -0.05) if i in (5, 6) else 0, 0)
    torno('bisel', [(15.65,2.2),(15.65,3.35),(16.05,3.6),(16.25,3.45),(19.35,3.3),(19.6,3.55),(20.35,3.2),(20.55,2.5),(20.3,2.2),(15.65,2.2)], MB, 'bisel', N=480, mod=canto, angulo=60)
    torno('inserto', [(16.2,3.5),(19.45,3.38),(19.45,3.2),(16.2,3.2),(16.2,3.5)], mat_inserto(), 'bisel', N=200, angulo=60)
    zi = 3.50
    plat = M['blanco_pul'] if P['bisel'] != 'taquimetro' else M['impresion']
    if P['bisel'] == 'buceo':
        for m in range(1, 60):
            a = m*6
            if m % 10 == 0:
                x, y = polar(17.75, a); texto('n%d' % m, str(m), 2.05, (x, y, zi), -radians(a), F_SANS, plat, 'bisel', ext=0.04)
            elif m % 5 == 0:
                x, y = polar(17.8, a); caja('m', 0.55, 2.3, 0.08, (x, y, zi), plat, 'bisel', bevel=0, rot=-radians(a))
            elif m < 15:
                x, y = polar(18.6, a); caja('m', 0.22, 0.9, 0.08, (x, y, zi), plat, 'bisel', bevel=0, rot=-radians(a))
    elif P['bisel'] == 'gmt':
        for h in range(1, 24):
            a = h*15
            if h % 2 == 0:
                x, y = polar(17.75, a); texto('n%d' % h, str(h), 1.85, (x, y, zi), -radians(a), F_SANS, plat, 'bisel', ext=0.04)
            else:
                x, y = polar(17.9, a); caja('m', 0.5, 1.2, 0.08, (x, y, zi), plat, 'bisel', bevel=0, rot=-radians(a))
    else:
        for s in range(60):
            x, y = polar(18.9, s*6); caja('t', 0.12, 0.7, 0.05, (x, y, zi), plat, 'bisel', bevel=0, rot=-radians(s*6))
        for v in (400, 300, 250, 200, 150, 125, 100, 90, 80, 70):
            a = 21600 / v; x, y = polar(17.55, a)
            texto('v%d' % v, str(v), 1.25, (x, y, zi), -radians(a), F_SANS, plat, 'bisel', ext=0.02)
        x, y = polar(17.55, 18); texto('tq', 'TACHYMETRE', 0.95, (x, y, zi), -radians(18), F_SANS, plat, 'bisel', ext=0.02, esp=1.15)
    if P['bisel'] in ('buceo', 'gmt'):
        x, y = polar(17.6, 0)
        prisma('triangulo', [(-1.35, 0.95), (1.35, 0.95), (0, -1.3)], zi, 0.12, plat, 'bisel')
        grupo('bisel').children[-1].location = (x, y, 0)
        o = torno('perla', [(0,0.5),(0.75,0.5),(0.8,0),(0,0)], M['lume'], 'bisel', N=32)
        o.location = (0, 17.6+0.1, zi+0.1); o.scale = (1, 1, 1)

# rehaut
torno('rehaut', [(15.0,0.25),(15.7,3.1),(15.75,3.1),(15.75,0.25),(15.0,0.25)], M['rehaut'], 'rehaut', N=160)

# ---------------------------------------------------------------- ESFERA
torno('esfera', [(0,0.3),(15.05,0.3),(15.05,0.05),(0,0.05)], M['esfera'], 'esfera', N=160)
oscura = P['esfera'] in ('negro', 'azul', 'verde')
tinta = M['impresion'] if oscura else M['tinta']
ZD = 0.3
for s in range(60):
    if P.get('crono') and False: continue
    x, y = polar(14.45, s*6)
    caja('min', 0.26 if s % 5 == 0 else 0.11, 0.75, 0.01, (x, y, ZD+0.005), tinta, 'esfera', bevel=0, rot=-radians(s*6))
y_marca = 6.6 if P.get('dia') else 7.4
if P.get('crono'): y_marca = 6.0
texto('marca', NOMBRE, 1.55, (0, y_marca, ZD+0.02), 0, F_SERIF, tinta, 'esfera', ext=0.02, esp=1.2)
if P.get('texto2'):
    texto('t2', P['texto2'], 0.72, (0, -6.3 if not P.get('crono') else -4.2, ZD+0.02), 0, F_SANS, tinta, 'esfera', ext=0.01, esp=1.15)
if P.get('crono'):
    sub_c = M['tinta'] if not oscura else M['impresion']
    sub_t = M['impresion'] if not oscura else M['tinta']
    msub = principled('sub', (0.008,0.008,0.009) if not oscura else (0.8,0.8,0.78), 0.3, 0.3, aniso=0.6, tangente='Z')
    for (cx, cy) in ((-8.4, 0), (8.4, 0), (0, -8.4)):
        o = torno('sub', [(0,0.32),(3.9,0.32),(3.9,0.2),(0,0.2)], msub, 'esfera', N=96); o.location = (cx, cy, 0)
        o = torno('aro', [(3.75,0.42),(4.1,0.42),(4.1,0.25),(3.75,0.25),(3.75,0.42)], MMANO, 'esfera', N=96); o.location = (cx, cy, 0)
        for k in range(12):
            x, y = polar(3.2, k*30); caja('st', 0.12, 0.6, 0.01, (cx+x, cy+y, 0.33), sub_t, 'esfera', bevel=0, rot=-radians(k*30))
        an = {(-8.4,0): 60, (8.4,0): 200, (0,-8.4): 320}[(cx, cy)]
        prisma('subm', [(-0.13,-0.6),(0.13,-0.6),(0.06,3.1),(-0.06,3.1)], 0.34, 0.08, MMANO, 'esfera')
        o = grupo('esfera').children[-1]; o.location = (cx, cy, 0); o.rotation_euler.z = -radians(an)

# ---------------------------------------------------------------- ÍNDICES
for h in range(12):
    a = h*30
    if P.get('fecha') and h == 3: continue
    if P.get('dia') and h == 0: continue
    if P.get('crono') and h in (3, 6, 9): continue
    if P.get('deporte'):
        if h == 0:
            prisma('i12', [(-1.7, 14.0), (1.7, 14.0), (0, 10.6)], ZD, 0.5, MMANO, 'indices', bevel=0.12)
            prisma('i12l', [(-1.2, 13.6), (1.2, 13.6), (0, 11.3)], ZD+0.5, 0.06, M['lume'], 'indices')
        elif h % 3 == 0:
            o = caja('ib', 1.6, 4.0, 0.5, (*polar(12.0, a), ZD+0.25), MMANO, 'indices', bevel=0.12, seg=2, rot=-radians(a))
            caja('ibl', 1.1, 3.5, 0.06, (*polar(12.0, a), ZD+0.52), M['lume'], 'indices', bevel=0, rot=-radians(a))
        else:
            x, y = polar(12.6, a)
            o = torno('ip', [(0,0.55),(1.25,0.55),(1.3,0),(0,0)], MMANO, 'indices', N=48); o.location = (x, y, ZD)
            o = torno('ipl', [(0,0.62),(0.98,0.62),(1.0,0.5),(0,0.5)], M['lume'], 'indices', N=48); o.location = (x, y, ZD)
    else:
        if h == 0:
            for dx in (-0.85, 0.85):
                caja('i', 1.0, 4.0, 0.55, (dx, 12.0, ZD+0.27), MMANO, 'indices', bevel=0.2, seg=1)
        else:
            caja('i', 1.15, 3.8, 0.55, (*polar(12.1, a), ZD+0.27), MMANO, 'indices', bevel=0.2, seg=1, rot=-radians(a))
            if oscura: caja('il', 0.35, 2.6, 0.04, (*polar(12.1, a), ZD+0.56), M['lume'], 'indices', bevel=0, rot=-radians(a))

# ---------------------------------------------------------------- FECHA / DÍA
if P.get('fecha'):
    caja('marco', 4.5, 3.6, 0.4, (12.0, 0, ZD+0.2), MMANO, 'fecha', bevel=0.15, seg=2)
    caja('disco', 3.7, 2.85, 0.05, (12.0, 0, ZD+0.42), M['disco'], 'fecha', bevel=0)
    texto('fecha', FECHA, 2.15, (12.0, -0.02, ZD+0.45), 0, F_SANS, M['tinta'], 'fecha', ext=0.01)
if P.get('dia'):
    caja('marcod', 9.6, 3.2, 0.4, (0, 11.2, ZD+0.2), MMANO, 'fecha', bevel=0.15, seg=2)
    caja('discod', 8.8, 2.5, 0.05, (0, 11.2, ZD+0.42), M['disco'], 'fecha', bevel=0)
    texto('dia', 'MIÉRCOLES', 1.25, (0, 11.15, ZD+0.45), 0, F_SANS, M['tinta'], 'fecha', ext=0.01, esp=1.05)

# ---------------------------------------------------------------- AGUJAS (10:10:32)
def aguja(nombre, pts, z, ang, g, lume=None, extra=None):
    o = prisma(nombre, pts, 0, 0.22, MMANO, g, bevel=0.05, seg=1)
    o.location.z = z; o.rotation_euler.z = -radians(ang)
    if lume:
        l = prisma(nombre+'l', lume, 0.22, 0.04, M['lume'], None); l.parent = o
    if extra: extra(o)
    return o
ZH = 2.0
if P.get('deporte'):
    def merc(o):
        d = torno('anillo', [(1.2,0.22),(1.75,0.22),(1.75,0),(1.2,0),(1.2,0.22)], MMANO, None, N=48); d.parent = o; d.location = (0, 5.9, 0)
        d2 = torno('anillol', [(0,0.25),(1.25,0.25),(1.25,0.05),(0,0.05)], M['lume'], None, N=48); d2.parent = o; d2.location = (0, 5.9, 0)
    aguja('horario', [(-0.6,-2.4),(0.6,-2.4),(0.6,4.3),(0.35,7.4),(0,8.9),(-0.35,7.4),(-0.6,4.3)], ZH, 10*30+10*0.5, 'horario', lume=[(-0.3,0.5),(0.3,0.5),(0.3,4.0),(-0.3,4.0)], extra=merc)
    aguja('minutero', [(-0.5,-3.0),(0.5,-3.0),(0.55,0),(0.5,12.6),(0,13.9),(-0.5,12.6),(-0.55,0)], ZH+0.3, 10*6, 'minutero', lume=[(-0.25,1.5),(0.25,1.5),(0.25,12.3),(-0.25,12.3)])
else:
    aguja('horario', [(-0.6,-2.3),(0.6,-2.3),(0.7,0),(0.62,7.4),(0,8.9),(-0.62,7.4),(-0.7,0)], ZH, 10*30+10*0.5, 'horario', lume=[(-0.22,1.5),(0.22,1.5),(0.22,7.0),(-0.22,7.0)] if oscura else None)
    aguja('minutero', [(-0.5,-2.9),(0.5,-2.9),(0.55,0),(0.5,12.8),(0,13.9),(-0.5,12.8),(-0.55,0)], ZH+0.3, 10*6, 'minutero', lume=[(-0.18,2),(0.18,2),(0.18,12.4),(-0.18,12.4)] if oscura else None)
def segx(o):
    if P.get('deporte'):
        d = torno('perla', [(0.55,0.2),(0.95,0.2),(0.95,0),(0.55,0),(0.55,0.2)], MMANO, None, N=40); d.parent = o; d.location = (0, 9.2, 0)
        d2 = torno('perlal', [(0,0.22),(0.6,0.22),(0.6,0.02),(0,0.02)], M['lume'], None, N=40); d2.parent = o; d2.location = (0, 9.2, 0)
    c = torno('contrapeso', [(0,0.2),(0.6,0.2),(0.6,0),(0,0)], MMANO, None, N=32); c.parent = o; c.location = (0, -2.6, 0)
mseg = MMANO
if P.get('gmt'):
    aguja('gmt', [(-0.2,-2),(0.2,-2),(0.2,11.6),(-0.2,11.6)], ZH+0.15, 140, 'minutero')
    prisma('gmtp', [(-1.1,11.4),(1.1,11.4),(0,14.3)], 0, 0.22, principled('rojo', (0.5,0.02,0.03), 0, 0.3), 'minutero')
    o = grupo('minutero').children[-1]; o.location.z = ZH+0.15; o.rotation_euler.z = -radians(140)
aguja('segundero', [(-0.13,-4.0),(0.13,-4.0),(0.09,14.2),(-0.09,14.2)], ZH+0.6, 32*6, 'segundero', extra=segx)
torno('pinon', [(0,ZH+1.05),(0.85,ZH+1.05),(0.95,ZH+0.8),(0.95,ZD),(0,ZD)], MMANO, 'segundero', N=48)

# ---------------------------------------------------------------- CRISTAL + LUPA
torno('cristal', [(0,4.3),(15.3,4.3),(15.7,4.1),(15.7,3.15),(0,3.15)], M['cristal'], 'cristal', N=160, angulo=60)
if P.get('fecha'):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= 6.4; v.co.y *= 5.4; v.co.z *= 1.5
    me = bpy.data.meshes.new('lupa'); bm.to_mesh(me); bm.free(); me.materials.append(M['vidrio'])
    o = bpy.data.objects.new('lupa', me); sc.collection.objects.link(o); o.parent = grupo('ciclope')
    for pl in me.polygons: pl.use_smooth = True
    o.location = (12.0, 0, 4.3+0.75)
    md = o.modifiers.new('bev', 'BEVEL'); md.width = 0.7; md.segments = 5
    md = o.modifiers.new('sub', 'SUBSURF'); md.levels = 2; md.render_levels = 2

# ---------------------------------------------------------------- BRAZALETE
RB = 25.0; Y0 = 24.35; ZB = -1.2
# eslabón final (entre asas)
for syg in (-1, 1):
    bm = bmesh.new()
    V = [(-10.05,19.0*syg,-3.3),(10.05,19.0*syg,-3.3),(10.05,Y0*syg,-2.8),(-10.05,Y0*syg,-2.8),(-10.05,19.0*syg,1.2),(10.05,19.0*syg,1.2),(10.05,Y0*syg,0.35),(-10.05,Y0*syg,0.35)]
    vv = [bm.verts.new(v) for v in V]
    for f in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]: bm.faces.new([vv[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('final'); bm.to_mesh(me); bm.free()
    o = objeto('final', me, MC_CEP, 'caja', angulo=40)
    md = o.modifiers.new('bev', 'BEVEL'); md.width = 0.6; md.segments = 3; md.limit_method = 'ANGLE'

FILAS = []
def fila(syg, k, paso, ancho):
    s = paso*(k+0.5); phi = s / RB
    e = bpy.data.objects.new('fila', None); sc.collection.objects.link(e)
    e.location = (0, syg*(Y0 + RB*sin(phi)), ZB - RB*(1-cos(phi)))
    e.rotation_euler.x = -syg*phi
    FILAS.append((e, syg, k, phi))
    return e
MALLAS = {}
def eslabon(clave, sx, sy, sz, mat, bevel):
    if clave not in MALLAS:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        me = bpy.data.meshes.new(clave); bm.to_mesh(me); bm.free(); me.materials.append(mat)
        MALLAS[clave] = (me, bevel)
    return MALLAS[clave]
def pon(e, clave, sx, sy, sz, mat, bevel, x, y=0, z=0, seg=3):
    me, bv = eslabon(clave, sx, sy, sz, mat, bevel)
    o = bpy.data.objects.new(clave, me); sc.collection.objects.link(o)
    for pl in me.polygons: pl.use_smooth = True
    o.parent = e; o.location = (x, y, z)
    md = o.modifiers.new('bev', 'BEVEL'); md.width = bv; md.segments = seg; md.limit_method = 'ANGLE'
    return o

n_filas = {'jubilee': 9, 'oyster': 6, 'president': 7}[P['pulsera']]
paso = {'jubilee': 5.0, 'oyster': 7.4, 'president': 6.6}[P['pulsera']]
for syg in (-1, 1):
    for k in range(n_filas):
        t = min(1, k/5); W = 20.0 - 2.4*t
        e = fila(syg, k, paso, W)
        if P['pulsera'] == 'jubilee':
            wo = W*0.22
            pon(e, 'jo%d' % k, wo, paso-0.25, 2.5, MC_CEP, 0.55, -(W/2 - wo/2))
            pon(e, 'jo%d' % k, wo, paso-0.25, 2.5, MC_CEP, 0.55, (W/2 - wo/2))
            wc = (W - 2*wo)/3 - 0.15
            pon(e, 'jc', wc, paso/2-0.15, 2.35, MCENTRO, 0.9, 0, -paso/4, 0.12, seg=4)
            pon(e, 'jc', wc, paso/2-0.15, 2.35, MCENTRO, 0.9, 0, paso/4, 0.12, seg=4)
            for dx in (-1, 1):
                pon(e, 'jl', wc, paso-0.2, 2.35, MCENTRO, 0.9, dx*(wc+0.15), 0, 0.12, seg=4)
        elif P['pulsera'] == 'oyster':
            wo = W*0.34
            pon(e, 'oo%d' % k, wo, paso-0.3, 2.7, MC_CEP, 0.5, -(W/2 - wo/2))
            pon(e, 'oo%d' % k, wo, paso-0.3, 2.7, MC_CEP, 0.5, (W/2 - wo/2))
            pon(e, 'oc%d' % k, W - 2*wo - 0.3, paso-0.3, 2.75, MCENTRO, 0.5, 0, 0, 0.05)
        else:
            wo = W/3 - 0.2
            for dx in (-1, 0, 1):
                pon(e, 'pr%d' % k, wo, paso-0.3, 2.8, M['oro_pul'], 1.25, dx*(wo+0.2), 0, 0, seg=5)
# los eslabones cuelgan del grupo de cada fila; los grupos se animan aparte

# ---------------------------------------------------------------- LUCES (cajas de luz, sólo en reflejos)
def caja_luz(nombre, loc, rot, tam, fuerza, color=(1,1,1)):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([(-tam[0]/2,-tam[1]/2,0),(tam[0]/2,-tam[1]/2,0),(tam[0]/2,tam[1]/2,0),(-tam[0]/2,tam[1]/2,0)], [], [(0,1,2,3)])
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*color, 1); em.inputs[1].default_value = fuerza
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    me.materials.append(m)
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    o.visible_camera = False; o.visible_shadow = False
    return o
def mirar(o, objetivo=(0,0,0)):
    d = Vector(objetivo) - o.location
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
L1 = caja_luz('luz_izq', (-140, 60, 160), (0,0,0), (60, 260), 9.0); mirar(L1)
L2 = caja_luz('luz_der', (150, -20, 120), (0,0,0), (40, 260), 6.0); mirar(L2)
L3 = caja_luz('luz_arriba', (0, 200, 140), (0,0,0), (220, 50), 5.0); mirar(L3)
L4 = caja_luz('luz_abajo', (0, -220, 60), (0,0,0), (200, 40), 2.5); mirar(L4)
BRILLO = caja_luz('barrido', (-400, 0, 260), (0,0,0), (35, 500), 0.0); mirar(BRILLO)

def domo():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=900)
    o = bpy.context.active_object; o.name = 'domo'
    m = bpy.data.materials.new('domo'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 150; mr.inputs['From Max'].default_value = 900
    mr.inputs['To Min'].default_value = 0.0; mr.inputs['To Max'].default_value = 0.9
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (0.95, 0.94, 0.92, 1)
    nt.links.new(mr.outputs['Result'], em.inputs['Strength'])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs[0])
    o.data.materials.append(m); o.visible_camera = False; o.visible_shadow = False
    for pl in o.data.polygons: pl.use_smooth = True
    for pl in o.data.polygons: pl.flip() if False else None
domo()
w = bpy.data.worlds.new('mundo'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
env = nt.nodes.new('ShaderNodeTexEnvironment')
import os
env.image = bpy.data.images.load(os.path.join(bpy.utils.system_resource('DATAFILES'), 'studiolights', 'world', 'studio.exr'))
nt.links.new(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.55

# ---------------------------------------------------------------- CÁMARA
cam_d = bpy.data.cameras.new('cam'); cam_d.lens = 85; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36
cam_d.clip_start = 5; cam_d.clip_end = 3000
cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
pivote = bpy.data.objects.new('pivote', None); sc.collection.objects.link(pivote)
cam.parent = pivote; cam.location = (0, 0, 255)

# ---------------------------------------------------------------- MODO
def fcurvas(o):
    a = o.animation_data.action if o.animation_data else None
    if not a: return []
    try: return list(a.fcurves)
    except Exception: pass
    out = []
    for ly in a.layers:
        for st in ly.strips:
            for cb in st.channelbags: out += list(cb.fcurves)
    return out
def suavizar(o, tipo='QUART', ease='EASE_IN_OUT'):
    for fc in fcurvas(o):
        for kp in fc.keyframe_points: kp.interpolation = tipo; kp.easing = ease

if MODO == 'still':
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1600
    sc.render.filepath = SALIDA
    sc.render.resolution_percentage = PCT
    bpy.ops.render.render(write_still=True)
else:
    FPS = 30; sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, 60
    sc.render.resolution_x, sc.render.resolution_y = 720, 1080
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
    # cámara: de un 3/4 desde arriba al frente
    pivote.location = (0, 0, 62); pivote.rotation_euler = (radians(50), 0, radians(-26)); cam.location = (0, 0, 400)
    pivote.keyframe_insert('location', frame=1); pivote.keyframe_insert('rotation_euler', frame=1); cam.keyframe_insert('location', frame=1)
    pivote.location = (0, 0, 0); pivote.rotation_euler = (0, 0, 0); cam.location = (0, 0, 255)
    pivote.keyframe_insert('location', frame=48); pivote.keyframe_insert('rotation_euler', frame=48); cam.keyframe_insert('location', frame=48)
    suavizar(pivote, 'CUBIC', 'EASE_IN_OUT'); suavizar(cam, 'CUBIC', 'EASE_IN_OUT')
    # piezas: [dx, dy, dz, giroZ°, orden]
    D = {'caja':(0,0,0,0,0), 'corona':(28,0,6,0,1), 'rehaut':(0,0,22,0,2), 'esfera':(0,0,34,25,3), 'indices':(0,0,48,-20,4),
         'fecha':(9,4,58,0,5), 'bisel':(0,0,70,-70,6), 'horario':(-4,6,84,-160,7), 'minutero':(5,-4,96,140,8),
         'segundero':(0,0,106,-260,9), 'cristal':(0,0,122,0,10), 'ciclope':(6,0,136,0,11)}
    for nombre, g in GRUPOS.items():
        dx, dy, dz, gz, k = D.get(nombre, (0,0,40,0,5))
        g.location = (dx, dy, dz); g.rotation_euler.z = radians(gz)
        g.keyframe_insert('location', frame=1); g.keyframe_insert('rotation_euler', frame=1)
        g.keyframe_insert('location', frame=4+k); g.keyframe_insert('rotation_euler', frame=4+k)
        g.location = (0, 0, 0); g.rotation_euler.z = 0
        g.keyframe_insert('location', frame=36+k); g.keyframe_insert('rotation_euler', frame=36+k)
        suavizar(g)
    # eslabones: llegan uno tras otro desde afuera, siguiendo la curva
    for e, syg, k, phi in FILAS:
        fin_loc = e.location.copy(); fin_rot = e.rotation_euler.copy()
        e.location = (fin_loc.x, fin_loc.y + syg*(26 + 5*k), fin_loc.z + 18 + 3*k); e.rotation_euler = (fin_rot.x - syg*radians(40), 0, syg*radians(10 + 4*k))
        e.keyframe_insert('location', frame=1); e.keyframe_insert('rotation_euler', frame=1)
        e.keyframe_insert('location', frame=2+k); e.keyframe_insert('rotation_euler', frame=2+k)
        e.location = fin_loc; e.rotation_euler = fin_rot
        e.keyframe_insert('location', frame=30+2*k); e.keyframe_insert('rotation_euler', frame=30+2*k)
        suavizar(e)
    # destello final que barre el cristal y el bisel
    BRILLO.material_slots[0].material.node_tree.nodes['Emission'].inputs[1].default_value = 14.0
    BRILLO.location = (-420, 40, 260); BRILLO.keyframe_insert('location', frame=46)
    BRILLO.location = (420, 40, 260); BRILLO.keyframe_insert('location', frame=60)
    suavizar(BRILLO, 'SINE', 'EASE_IN_OUT')
    sc.render.filepath = SALIDA
    if len(ARG) > 4:  # rango de cuadros opcional "a-b"
        a, b = ARG[4].split('-'); sc.frame_start, sc.frame_end = int(a), int(b)
    sc.frame_step = int(_os.environ.get('STEP', '1')); sc.render.resolution_percentage = PCT
    bpy.ops.render.render(animation=True)
