# NEPTUNO ATACA — Master System Edition

<p align="center"><img src="arte/caratula_oficial.png" width="440" alt="Carátula oficial de NEPTUNO ATACA — Master System Edition"></p>

**Tony C. Ware · Sega Master System · V1.0 · 2026**

Matamarcianos vertical de cinco fases. Los mutantes helados de Neptuno pretenden apoderarse de la energía del Sol. La Fuerza Anti Mutante Europea (F.A.M.E.) despliega su interceptor aeroespacial **Cielo Rojo**. Tú estás a sus mandos.

## Descarga y controles

- [ROM oficial V1.0 (.sms)](NEPTUNO_ATACA_SMS_V1.0.sms) — 256 KiB.
- Cruceta: movimiento en ocho direcciones. Botón 1: comenzar y disparar.
- Tres vidas iniciales, cápsulas de mejora y reparación.

## Campaña

| Fase | Escenario | Jefe |
| --- | --- | --- |
| 1 | Mediterráneo | Acorazado Glacial |
| 2 | Grecia | Rodas II |
| 3 | Siria | Tanque Maestro |
| 4 | Francia nocturna | Eiffel Mutante |
| 5 | Barcelona | Trono Helado XV |

Diez patrones aéreos, enemigos terrestres, cinco jefes con múltiples módulos, banda sonora PSG original y escena final sobre Barcelona.

## Capturas de la ROM

<p align="center"><img src="atlas/img/titulo.png" width="256" alt="Título"> <img src="atlas/img/juego1.png" width="256" alt="Fase 1"> <img src="atlas/img/jefe2.png" width="256" alt="Rodas II"></p>

## Documentación y recursos

- [Manual e instrucciones](LEEME.md)
- [Atlas ilustrado (PDF)](NEPTUNO_ATACA_atlas.pdf)
- [Folleto de referencia (PDF)](NEPTUNO_ATACA_folleto_referencia.pdf)
- [Notas técnicas](NOTAS_TECNICAS.md) · [Recursos](RECURSOS.md)
- [Carátula original PNG](arte/caratula_oficial.png) · [Sheet industrial Cielo Rojo PNG](arte/cielo_rojo_sheet_industrial.png)
- [Código Z80 y generadores](proyecto/) · [Banda sonora WAV](wav/) · [Pruebas](pruebas/)

Los PDF originales se conservan; pueden contener referencias históricas a V0.7. El binario V1.0 es idéntico al de esa revisión final.

## Compilación reproducible

```sh
python3 -m pip install -r requirements.txt
python3 proyecto/build.py
sha256sum NEPTUNO_ATACA_SMS_V1.0.sms proyecto/build/NEPTUNO_ATACA_SMS_V1.0.sms
```

El ensamblador Z80 incluido permite compilar sin SjASMPlus. El checksum Sega es `0x2575`. SHA-256 de la ROM:

```text
f0fa928a688ef0f55ba45c22663436eb4dc8887b0a68e0dc9e25e911188d01b9
```

La prueba de humo usa el emulador mínimo incluido: `python3 pruebas/emulador/prueba_humo.py`. No sustituye a la validación en consola física.

## Licencias

Código [MIT](LICENSE). Arte, música y otros recursos con [derechos separados](DERECHOS.md).

**© 2026 Tony C. Ware.**
