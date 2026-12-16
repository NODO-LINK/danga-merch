#!/bin/bash
# Renderiza la intro (60 cuadros) y las fotos de los 8 modelos
B=~/opt/blender-5.0.1-linux-x64/blender
cd "$(dirname "$0")"
mkdir -p render/intro render/fotos
$B -b -P reloj.py -- anim clasico-azul "$PWD/render/intro/f_" 40 > render/intro.log 2>&1
for id in clasico-azul buceo-negro buceo-verde gmt-rojo-azul clasico-bicolor presidente-oro crono-panda oyster-menta; do
  $B -b -P reloj.py -- still $id "$PWD/render/fotos/$id.png" 96 > render/foto-$id.log 2>&1
done
echo LISTO > render/LISTO
