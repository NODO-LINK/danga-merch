# Recorta la foto del reloj (sin fondo) en piezas para la intro 3D:
# pulsera arriba/abajo (3 tiras c/u), caja, bisel, esfera.  Todas con el mismo lienzo para que encajen.
import sys
from PIL import Image, ImageDraw, ImageFilter
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGBA')
CX, CY, R_ESF, R_BIS = 357, 447, 133, 168
Y_ARR, Y_ABA = 262, 640
CROP = (150, 80, 575, 890)
W, H = im.size
def mascara(dibujo):
    m = Image.new('L', (W, H), 0); dibujo(ImageDraw.Draw(m)); return m.filter(ImageFilter.GaussianBlur(0.8))
def guardar(nombre, m):
    p = Image.new('RGBA', (W, H), (0, 0, 0, 0)); a = Image.composite(im, p, m)
    a.crop(CROP).save(f'{dst}/{nombre}.webp', quality=88, method=6)
circ = lambda r: (lambda d: d.ellipse((CX-r, CY-r, CX+r, CY+r), fill=255))
guardar('esfera', mascara(circ(R_ESF)))
def anillo(d): d.ellipse((CX-R_BIS, CY-R_BIS, CX+R_BIS, CY+R_BIS), fill=255); d.ellipse((CX-R_ESF, CY-R_ESF, CX+R_ESF, CY+R_ESF), fill=0)
guardar('bisel', mascara(anillo))
# caja: zona media sin bisel; el hueco se rellena con un "fondo" oscuro metálico
def media(d): d.rectangle((0, Y_ARR, W, Y_ABA), fill=255); d.ellipse((CX-R_BIS+2, CY-R_BIS+2, CX+R_BIS-2, CY+R_BIS-2), fill=0)
m = mascara(media)
caja = Image.composite(im, Image.new('RGBA', (W, H), (0,0,0,0)), m)
fondo = Image.new('RGBA', (W, H), (0,0,0,0)); fd = ImageDraw.Draw(fondo)
for k in range(R_BIS, 0, -2):
    t = k / R_BIS; c = int(28 + 40*(1-t)**0.6)
    fd.ellipse((CX-k, CY-k, CX+k, CY+k), fill=(c, c+2, c+6, 255))
fondo.alpha_composite(caja); guardar_img = fondo
guardar_img.crop(CROP).save(f'{dst}/caja.webp', quality=88, method=6)
# pulsera en tiras
for nombre, y0, y1 in [('pa1', 196, Y_ARR), ('pa2', 140, 196), ('pa3', 0, 140), ('pb1', Y_ABA, 712), ('pb2', 712, 784), ('pb3', 784, H)]:
    guardar(nombre, mascara(lambda d, y0=y0, y1=y1: d.rectangle((0, y0, W, y1-1), fill=255)))
# foto completa para catálogo / portada (lienzo 800x1280 como las demás)
full = im.crop(CROP); fw, fh = full.size; esc = min(760/fw, 1240/fh)
full = full.resize((int(fw*esc), int(fh*esc)), Image.LANCZOS)
lienzo = Image.new('RGBA', (800, 1280), (0,0,0,0)); lienzo.alpha_composite(full, ((800-full.width)//2, (1280-full.height)//2))
lienzo.save(sys.argv[3], quality=90, method=6)
print('ok', CROP)
