# Convierte el render de Blender en archivos para la web:
#  render/intro/f_*.png  -> intro/intro.mp4, intro/intro.webm, intro/poster.jpg
#  render/fotos/*.png    -> img/*.webp (800x1280, con transparencia)
import glob, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
B = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(B)
FONDO = (10, 9, 8)
os.makedirs(f'{R}/intro', exist_ok=True); os.makedirs(f'{R}/img', exist_ok=True)

fr = sorted(glob.glob(f'{B}/render/intro/f_*.png'))
if fr:
    w, h = Image.open(fr[0]).size
    # fondo: mismo color de la página con un resplandor latón muy suave en el centro (bordes = color exacto)
    bg = Image.new('RGB', (w, h), FONDO); glow = Image.new('L', (w, h), 0)
    ImageDraw.Draw(glow).ellipse((w*0.1, h*0.2, w*0.9, h*0.8), fill=255); glow = glow.filter(ImageFilter.GaussianBlur(w*0.18))
    bg = Image.composite(Image.new('RGB', (w, h), (34, 29, 22)), bg, glow)
    tmp = f'{B}/render/comp'; os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(fr):
        im = Image.open(f).convert('RGBA'); c = bg.convert('RGBA'); c.alpha_composite(im)
        c.convert('RGB').save(f'{tmp}/c_{i:04d}.png')
        if i == 0: c.convert('RGB').save(f'{R}/intro/poster.jpg', quality=82)
    common = ['-y', '-framerate', '30', '-i', f'{tmp}/c_%04d.png']
    subprocess.run(['ffmpeg', *common, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'slow', '-movflags', '+faststart', '-an', f'{R}/intro/intro.mp4'], check=True, capture_output=True)
    subprocess.run(['ffmpeg', *common, '-c:v', 'libvpx-vp9', '-pix_fmt', 'yuv420p', '-crf', '30', '-b:v', '0', '-row-mt', '1', '-an', f'{R}/intro/intro.webm'], check=True, capture_output=True)
for f in sorted(glob.glob(f'{B}/render/fotos/*.png')):
    im = Image.open(f).convert('RGBA').resize((800, 1280), Image.LANCZOS)
    im.save(f'{R}/img/{os.path.basename(f)[:-4]}.webp', quality=86, method=6)
os.system(f'ls -la {R}/intro {R}/img')
