# Arquitectura V1.0 (base V0.7)

Z80, SjASMPlus, mapper Sega, 256 KiB. Mode 4 a 256×192. Campo de 192×192 y HUD de 64 píxeles con scroll vertical bloqueado en sus ocho columnas. Transferencias de juego en VBlank; cargas de título, fase y final con pantalla apagada.

| Banco de ROM | Contenido |
| --- | --- |
| 0–1 | Código fijo, sprites, HUD/fuentes, mapas de jefe y aviso |
| 2 | Título, tema de fase y tema de jefe |
| 3–7 | Cinco bancos de terreno: 320 patrones y mapa 24×112 |
| 8–12 | Cinco bancos de patrones exclusivos para los jefes |
| 13 | Pantalla final: 448 patrones, mapa 32×24 y paleta |
| 14–15 | Reserva FF |

`build.py` ejecuta los generadores y el ensamblador (SjASMPlus o `tools/z80asm.py`), lee `base.bin`, añade los bancos, verifica tamaños y sella el checksum Sega. La ROM definitiva sólo se escribe tras ensamblar correctamente. `build_manifest.json` vincula sus hashes con los de los símbolos usados en las pruebas.

## VRAM

0000–27FF: 320 tiles de fondo. 2800–37FF: 128 tiles de sprites, 127 utilizados. 3800–3EFF: tabla de nombres 32×28. 3F00: SAT. Título y final son pantallas independientes que sustituyen estos recursos con los sprites ocultos.

Los bancos de terreno y jefe se compactan preservando los índices de HUD, cifras y vidas. Las torretas de suelo sólo se conservan en los bancos que las necesitan. El tile 319 está reservado al estado destruido de los blancos del jefe. Los patrones 256–319 alojan temporalmente el aviso; antes del combate se cargan los 320 tiles del jefe en bloques de 256 bytes durante cuarenta VBlank. Después se publica su mapa de arriba abajo y se concede un breve margen antes de disparar. Es una entrada progresiva por filas, no un segundo framebuffer.

## Gráficos y entidades

La nave conserva tres poses de 24×24: central y dos inclinaciones. Interceptor y bombardero pesado: dos fotogramas de 24×24. Cuña: 16×24; insecto de escolta: 16×16. Soldado: dos poses de 16×16. Tanque: dos de 24×24, fases 3–5. Todos los enemigos normales los dibuja `enemigos.py`. Los sprites completamente vacíos no se envían a SAT. Orden de prioridad: jugador, balas hostiles, balas propias, actores, cápsulas y efectos.

`MAX_ACT` = 6 registros de actor de ocho bytes (Y, X, familia, resistencia, reloj, ancla, disparo, patrón), doce tiros propios y `MAX_SHELL` = 32 hostiles. Las balas son sprites 8×8; la dirección hostil usa DDA. `launch_target` separa el origen y el destino (abanicos, barridos) y `launch_dir` lanza en uno de 16 rumbos fijos (`dir_table`) para anillos y espirales. `pattern_table` asocia cada patrón con su rutina y su periodo de disparo; `kind_info` da sprite, tamaño de impacto y puntos por familia. Hitbox: el jugador sólo recibe daño de balas en un cuadro de 5×5 en el centro y de cuerpos en 3×3. Las torretas costeras viven en el tilemap y giran su cañón hacia la nave.

`waves.py` genera cinco guiones del mismo tamaño y compone cada fase con escenas (serpiente, bloque, lluvia, pinza, kamikaze, francotiradores, escolta, emboscada inferior, danmaku, bonus, infantería, emboscada lateral y columnas de tanques), comprueba que los tanques existan únicamente en las fases 3–5, en carriles transitables, y que las emboscadas laterales sólo salgan por bordes de terreno firme. Cada guion tiene 110 entradas; la lluvia usa x=255 para pedir una columna pseudoaleatoria (`random_x`). Si no queda hueco de actor, la entrada espera. Algunos enemigos pueden morir en su mismo cuadro de aparición; por ello la lista de patrones observados en RAM no siempre incluye todas las entradas programadas. El test comprueba también que se agota el guion antes del jefe.

Los jefes tienen cuatro módulos. Su resistencia inicial por módulo es 24 + 8×fase. El contador de cuadros y la fase seleccionan tiro dirigido, abanico de tres destinos, barrido y anillo radial de ocho balas; además cada ráfaga lanza dos balas de espiral (`boss_spiral`). La cadencia pasa de 20 a 12 cuadros cuando quedan menos de unos 96 puntos de resistencia. Los proyectiles activos están limitados a 32. Al morir el último módulo (`boss_state` 3) se llama a `clear_projectiles` y durante `boss_timer` = 150 cuadros `boss_sinking` lanza `sink_blast` en cada cuadro (tres en los últimos 12) sobre la reserva `blasts` de `MAX_BLAST` = 10 ranuras (Y, X, reloj de 18 cuadros) que dibuja `blasts_draw`. `boss_approach` inicializa `turret_hp` a 1 para que `publish_boss_turret` no pinte el tile 319 en la columna 0.

## Audio y final

PSG SN76489: tres voces tonales y ruido. `music.py` genera siete temas de 128 pasos (título, fases 1–5, final; 1280 bytes cada uno, en el área de código siempre visible, tabla `theme_table`) y cinco temas de jefe de 64 pasos (banco 2, `boss_table`). Formato de paso: 10 bytes. RAM nueva: `music_theme`, `music_base` (cuadros por paso, de `theme_tempo`) y `music_ptr`; `music_reset` elige el tema según `music_mode` (jefe) o `music_theme`. Los temas normales alternan base y base+1 cuadros (balanceo); los de jefe no. La alarma ocupa temporalmente el audio del aviso. No se ha añadido FM ni dependencia de hardware japonés.

El banco final procede del archivo aportado. Para recomponer THE END dentro del límite de 448 patrones se liberan ocho patrones poco frecuentes aproximándolos al patrón más cercano; se conserva la escena y se coloca una cartela pequeña en su esquina inferior derecha. El original está en `art/ending/`, carpeta no incluida en este paquete.

## Validación

Core SMS Plus GX fijado a ebb3fe198834b655162aed6a58cba270ff3de508. Partidas completas mediante entradas de mando, sin escrituras de RAM. Se observan CPU/VDP, estados y SAT. PAL: 18.852 cuadros hasta el final; NTSC: 19.050 en las partidas de referencia. Cero escrituras VDP en imagen activa y cero actualizaciones perdidas fuera de las cargas entre fases, que apagan la pantalla. Pico de nueve tiles de sprite por línea en los solapamientos documentados.

Muerte natural: pausa 25/30 cuadros, protección 100/120, alternancia de visibilidad y controles bloqueados durante la pausa. Se verifica final, espera, liberación/pulsación y reinicio en fase 1. Los JSON contienen el hash exacto de la ROM. Estos resultados corresponden al emulador instrumentado, no a pruebas de hardware físico.

## Marcador
`marcador.py` dibuja el panel (tiles 73–202 de los fondos, sólo colores fijos de la paleta de fondo) y regenera `hud.bin` y `life_ids.bin` (cuatro naves vivas y cuatro siluetas apagadas); `empty_life` en `main.asm` dibuja la silueta apagada leyendo ocho bytes más allá de los ids de la nave. Debe ejecutarse antes de `terrenos.py`, que lee los huecos fijos.

## Terrenos de V0.7

`terrenos.py` y `terreno_lib.py` generan `background*.bin` y `world*.bin` de las cinco fases. Cada fase usa como máximo los 157 huecos de tile que dejan libres el HUD, las fuentes, las cifras, las vidas y las torretas (los índices fijos se leen de `assets/`). El terreno base se obtiene de un campo de clases por esquinas de tile mezclado con ruido fijo; encima se colocan máscaras de tiles (carreteras, campos), plataformas de torreta y objetos alineados a tiles. Los tiles se deduplican al empaquetar y el generador falla si una fase supera el límite. Las paletas de fase no cambian, porque el arte de los jefes depende de ellas.

Las torretas se publican en filas fijas del nametable: la de tipo 0 en la fila de mapa 7, columna 7, y la de tipo 1 en la fila 60, columna 20 (ambas de 2×2 tiles); sus plataformas de 4×4 tiles están en (6,6) y (19,59). La infantería nace en x=160 y 168 y los tanques en x=40 y 128, por lo que las columnas 20–21 (y 5 y 16 en Siria) son siempre transitables.
