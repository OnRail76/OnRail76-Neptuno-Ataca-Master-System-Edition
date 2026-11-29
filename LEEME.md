# NEPTUNO ATACA — Master System · ROM V1.0
Tony C. Ware · Sega Master System · ROM de 256 KiB · 29/11/2026

Abrir `NEPTUNO_ATACA_SMS_V1.0.sms` en un emulador de Master System. Cruceta: movimiento en ocho direcciones. Botón 1: comenzar y mantener la ametralladora. Tres vidas iniciales. P mejora el arma; la cápsula de reparación recupera una vida, hasta tres.

## Historial de desarrollo — cambios de V0.7: terrenos rediseñados

Los cinco terrenos se han dibujado de nuevo con código (`proyecto/terrenos.py`), cada uno con su propio juego de tiles y un mapa de 112 filas sin bloques repetidos (el mapa se recorre en bucle: una fase dura más que una pasada):

1. Mediterráneo: costa irregular con aguas profundas, bajíos, espuma y playa; convoy de tres buques en alta mar, islote, faro en el cabo, campos, casas, arbolado y una pista de tierra junto a la costa.
2. Grecia: mar Egeo con islotes, costa de roca caliza, pueblo blanco con cúpulas azules, dos templos, ruinas y carretera costera.
3. Siria: dunas diagonales, afloramientos rocosos, dos pistas para blindados, carretera, poblados de adobe, pozos petrolíferos, blindados calcinados y un oasis.
4. Francia nocturna: el Sena serpenteando con tres puentes, Campo de Marte con la torre Eiffel, manzanas de edificios con ventanas encendidas, bulevar, granjas y chopos.
5. Barcelona: puerto con buques y almacén de contenedores, playa, ensanche con manzanas achaflanadas y patios, Sagrada Familia y la Gran Vía.

Las plataformas de las torretas de suelo (fases 2 a 5) están dibujadas en el mapa justo bajo ellas. Los enemigos terrestres salen ahora sobre terreno transitable: la infantería (x=160–175) siempre sobre la carretera o el bulevar del lateral derecho; los tanques de Siria (x=40 y x=128) sobre sus pistas. `terrenos.py` lo comprueba al generar los mapas y falla si algún tramo no es transitable.

## Cambios de la revisión 2 (historial V0.7)

- **Enemigos rediseñados** (`proyecto/enemigos.py`, dibujados con código): interceptores azules en flecha, bombarderos pesados, soldados verdes, tanques verdes con orugas animadas, cuñas gris/naranja y enjambre cian. Los jefes, la nave del jugador, disparos, premios y explosiones no cambian.
- **Muchos más tanques en las tres últimas fases**: 14 en la fase 3, 15 en la fase 4 y 16 en la fase 5 (antes sólo había en Siria), acompañados de infantería por carreteras y bulevares. Cada fase tiene ahora un guion de 110 entradas. El terreno de las fases 3–5 tiene carriles transitables para los tanques.
- **Marcador nuevo** (`proyecto/marcador.py`): marco de acero con placa NEPTUNO ATACA, cifras de siete segmentos con segmentos apagados, naves en miniatura para las vidas (las perdidas quedan apagadas), fase y franja de peligro.
- **Banda sonora nueva y distinta por pantalla** (`proyecto/music.py`): título (Re menor, himno), fase 1 marcha naval, fase 2 Egeo en Re dórico, fase 3 escala siria hijaz con bordón, fase 4 nocturno francés lento, fase 5 flamenco rápido en La frigio, final sereno y un tema distinto para cada jefe. Todo original. En `wav/` hay vistas previas aproximadas en onda cuadrada (el PSG real suena distinto).

## Cambios de la revisión 3 (historial V0.7)

- **El dron cuadricóptero ya no existe.** Su lugar lo ocupa el bombardero pesado (escolta, danmaku) y el resto de aviones tienen más peso en las oleadas.
- **Diez oleadas aéreas clásicas**, cada una con su propio movimiento: formación en bloque (dos filas que barren juntas de lado a lado), lluvia directa (columna aleatoria y velocidad variable), serpiente (misma curva en S con retardo entre naves; versión ancha), pinza lateral (entra por los bordes a media altura y converge), kamikaze (se detiene, fija la posición del jugador y se lanza), francotiradores (bajan al tercio superior, disparan tres tiros dirigidos y huyen hacia arriba), escolta (bombardero grande con cuatro insectos orbitando), emboscada inferior (parpadea un segundo en el borde inferior, sin dañar, y sube a gran velocidad), danmaku (pesado fijo arriba que lanza anillos radiales y espirales lentas) y oleada bonus (escuadrón rápido en diagonal que no dispara y suelta un premio si se destruye entero).
- **Tierra:** infantería al ataque (corre por la carretera o bulevar), emboscadas laterales (salen de los bordes izquierdo y derecho; sólo en Siria, donde el borde de pantalla es terreno firme; en las demás fases se sustituyen por infantería de avance) y columnas de tanques por los carriles de terreno transitable, sin salir nunca sobre agua ni edificios.
- **Jefes más duros:** 32, 40, 48, 56 y 64 de resistencia por módulo (antes 10–18) y balas de estilo danmaku: espirales de dos brazos en cada ráfaga y anillos radiales en el ciclo de ataque.
- **Zona de impacto de la nave:** sólo el centro (5×5 contra balas, 3×3 contra cuerpos enemigos).
- **GAME OVER nuevo:** rótulo enorme de ladrillos biselados en degradado, centrado, y debajo únicamente la puntuación final en cifras grandes.
- **Hasta seis actores simultáneos y hasta 32 balas enemigas.**
- **Muerte de los jefes espectacular:** al caer el último módulo se borran las balas y durante 2,5 s estallan en cadena hasta diez explosiones a la vez repartidas por todo el casco, con ruido continuo y un remate de tres explosiones por cuadro.
- **Corregido** un cuadradito con una X roja que aparecía en el borde izquierdo al empezar el combate contra el jefe (marca de «montaje destruido» pintada con coordenadas sin inicializar).

### Verificación

La revisión 3 se ha ejecutado en un emulador mínimo escrito para el proyecto (`pruebas/emulador/`, sólo Z80, VDP y mapper; sin audio). `prueba_humo.py` recorre las cinco fases con la nave invulnerable, comprueba que aparecen los patrones, destruye a cada jefe y verifica el avance de fase y el final; detectó y corrigió un fallo real (el danmaku no se retiraba nunca). El emulador estima la carga de CPU: media de 36.000–40.000 T-estados por cuadro y picos de unos 65.000 en escenas con muchas balas; en NTSC (≈59.700 por cuadro) puede haber ralentizaciones breves en esos picos, en PAL (≈71.000) no. **No se ha probado en un emulador comercial ni en consola física, y el audio no se ha podido escuchar.** Los informes de `pruebas/resultados_v0.6.1_historico/` corresponden a la ROM V0.6.1.

## Truco opcional

En la pantalla de título, pulsa ABAJO, suelta, ABAJO, suelta y BOTÓN 2 para activar invulnerabilidad. Pulsa BOTÓN 1 para comenzar.

## Campaña jugable

| Fase | Escenario | Jefe |
| --- | --- | --- |
| 1 | Mediterráneo: costa, convoy, faro y campos | Acorazado Glacial |
| 2 | Grecia: islotes, pueblo blanco, templos y fortificaciones | Rodas II |
| 3 | Siria: dunas, pistas, poblados de adobe y pozos de petróleo | Tanque Maestro |
| 4 | Francia nocturna: el Sena, puentes y Campo de Marte con la torre | Eiffel Mutante |
| 5 | Barcelona: puerto, ensanche y Sagrada Familia | Trono Helado XV |

Los tanques salen en las fases 3, 4 y 5 (14, 15 y 16). Aviones e infantería se distribuyen por las cinco fases. Las torretas de suelo aparecen desde la fase 2. Sólo la emboscada inferior entra desde abajo.

Cada fase utiliza un guion de 110 entradas, con un máximo de seis actores simultáneos, compuesto por escenas (ver revisión 3). La combinación y el orden cambian entre fases; las fases 4 y 5 incluyen emboscadas inferiores y danmaku. Después de despejar la última oleada hay un respiro sin proyectiles antes del aviso.

Los cinco jefes utilizan el arte aportado convertido en tiles de fondo. Cada uno tiene cuatro blancos luminosos integrados en el casco. Alternan tiro dirigido, abanico, barrido y anillos radiales, con espirales continuas; con poca resistencia aumentan la cadencia. La resistencia sube gradualmente entre fases. Antes del combate aparece el aviso enmarcado y parpadeante con alarma; después se revela el jefe progresivamente y comienza la música de combate.

Al morir hay medio segundo de pausa y una reaparición con dos segundos de invulnerabilidad parpadeante. Al cambiar de fase se conservan vidas y puntuación, y se reinicia la mejora del arma. El marcador sólo informa de puntos, vidas y fase. La nave sólo recibe daño en su centro.

Tras el Trono Helado aparece la escena final aportada: vuelo sobre Barcelona al atardecer, con THE END recompuesto para que resulte legible. GAME OVER (rótulo y puntuación final, nada más) y el final requieren al menos tres segundos y soltar/pulsar de nuevo el botón para regresar al título.

## Qué contiene

- `NEPTUNO_ATACA_SMS_V1.0.sms`: ROM lista para emulador.
- `proyecto/`: código Z80 (`src/`), generadores Python (`terrenos.py` dibuja los terrenos), datos de ROM (`assets/`), salida de compilación (`build/`) y el ensamblador incluido (`tools/z80asm.py`).
- `pruebas/`: verificaciones reproducibles. `pruebas/emulador/` contiene el emulador mínimo y la prueba de humo de esta versión; el resto y sus resultados guardados son de la ROM V0.6.1 y están marcados como históricos.
- `NOTAS_TECNICAS.md` y `RECURSOS.md`: arquitectura y correspondencia de recursos.
- `SHA256.txt`: hashes de todos los archivos de este paquete.

Este paquete contiene el código, los datos ya generados, el atlas, el folleto, capturas de la ROM, la carátula y el sheet industrial. No incluye la carpeta `proyecto/art/` con el banco completo de PNG originales; por eso `build.py` usa los datos de `assets/` y sólo vuelve a generarlos si `art/` está presente; los terrenos los dibuja siempre `terrenos.py`.

No se incluyen vídeos. El código está bajo la licencia MIT incluida; los recursos artísticos aportados se conservan con su procedencia.

## Compilar

Se necesita Python 3 y Pillow (instalar con `python -m pip install Pillow`). Desde `proyecto/`:

```sh
python build.py
```

`build.py` usa SjASMPlus 1.24.1 o compatible si está en el PATH o en la variable `SJASMPLUS`; si no, usa `tools/z80asm.py`, un ensamblador incluido que produce una ROM idéntica byte a byte (comprobado contra la ROM V0.6.1). Si existe `proyecto/art/`, además se regeneran los recursos con `assets.py` (requiere Pillow); `terrenos.py` también necesita Pillow. La salida es `build/NEPTUNO_ATACA_SMS_V1.0.sms`, junto con `build_manifest.json` (hashes de ROM y símbolos, que las pruebas exigen).

## Estado y límites de esta versión

La publicación V1.0 conserva exactamente la ROM de la última revisión V0.7 aportada. Los resultados históricos de SMS Plus GX PAL y NTSC corresponden a V0.6.1; no constituyen una validación independiente de V1.0. No se ha probado esta ROM en una consola física.

El límite real de ocho sprites por línea sigue presente: las partidas históricas verificadas tuvieron 14 cuadros PAL y 35 NTSC con nueve tiles coincidentes. Puede faltar un fragmento de un objeto de menor prioridad en esos solapamientos. Se priorizan nave y proyectiles, y cuñas/enjambres usan versiones compactas para reducir el problema.

No se cargan simultáneamente todos los fotogramas de los paquetes originales. Se seleccionan poses y animaciones que caben en VRAM. Los jefes conservan su ilustración principal; sus animaciones completas de daño/destrucción quedan preservadas como recursos para una siguiente revisión. Su destrucción actual utiliza impactos y explosiones del motor. Movimiento y música se basan en cuadros y resultan más rápidos en NTSC; pausa, protección y aviso sí respetan su duración en segundos.
