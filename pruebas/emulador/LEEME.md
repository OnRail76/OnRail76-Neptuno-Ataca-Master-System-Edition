# Emulador de verificación

`z80.py` (CPU Z80), `sms.py` (mapper Sega, VDP modo 4, PSG registrado, pad 1) y `cyc.py` (estimación de T-estados) forman un emulador mínimo escrito para este proyecto. No es un emulador de uso general: no genera audio ni emula temporización de línea; sirve para ejecutar la ROM, mirar capturas, leer/escribir RAM por símbolo (`build/symbols.sym`) y medir la carga de CPU por cuadro (estimada, ±15 %).

- `python prueba_humo.py [carpeta]`: recorre las cinco fases con la nave invulnerable, destruye a cada jefe y comprueba el avance de fase y el final.
- `harness.py`: clase `Game(fase)` para pruebas propias (`peek`, `poke`, `actors`, `step`).

Los resultados no sustituyen a una prueba en un emulador real ni en consola física.
