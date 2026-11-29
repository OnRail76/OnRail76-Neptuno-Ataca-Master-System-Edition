# Recursos y uso

| Carpeta original | Uso en V0.7 |
| --- | --- |
| 01_TERRENOS/01_MEDITERRANEO | Costa, mar y barcos de la fase 1; barcos sin torretas añadidas |
| 01_TERRENOS/02_GRECIA | Costa, ciudad y templo de la fase 2 |
| 01_TERRENOS/03_SIRIA | Suelo desértico y accidentes de la fase 3 |
| 01_TERRENOS/04_FRANCIA_NOCHE | Terreno nocturno y monumento lateral de la fase 4 |
| 01_TERRENOS/05_BARCELONA | Terreno urbano y Sagrada Familia de la fase 5 |
| NAVE_VERTICAL | Enemigo aéreo frontal; nunca entra desde abajo |
| DRON | Dron, órbitas, retaguardia y enjambre |
| SOLDADO | Infantería de suelo, distribuida en las cinco fases |
| TANQUE_SIRIA | Blindados de la fase 3 exclusivamente |
| TORRETA | Bases dirigidas desde la fase 2 |
| 01_ACORAZADO_GLACIAL | Jefe del Mediterráneo, nuevo diseño del paquete completo |
| 02_RODAS_II | Jefe de Grecia |
| 03_TANQUE_MAESTRO | Jefe de Siria |
| 04_EIFFEL_MUTANTE | Jefe de Francia |
| 05_TRONO_HELADO_XV | Jefe de Barcelona |
| art/ending | Escena final aportada, original y datos nativos |
| art/logo_rgba.png y aviso_rgba.png | Logo del título y señal de jefe anteriores |

El paquete completo de arte (`proyecto/art/resources/`) no se incluye en esta entrega; los datos ya convertidos están en `proyecto/assets/`. Sus LEEME y RESUMEN originales describen el banco de trabajo recibido y pueden contener notas históricas anteriores; este documento y NOTAS_TECNICAS describen la integración vigente.

Las paletas independientes de los recursos se remapean a las dos paletas físicas de Master System. Los mapas originales de índices no se copian directamente como mapas de nivel: el generador construye escenarios y palabras VDP propios. Los jefes se ajustan proporcionalmente y sus blancos se sitúan sólo sobre zonas opacas del casco. No se han cargado los enormes atlas globales completos en VRAM.

Las poses no seleccionadas, las direcciones alternativas y los fotogramas completos de daño/destrucción permanecen disponibles en sus carpetas originales. La nave del jugador, las cápsulas, el marcador y los proyectiles siguen siendo los recursos del motor adaptados a esta versión. No se ha inventado una sustitución de la nave del jugador a partir de un enemigo.

Los terrenos de la tabla corresponden al arte original de V0.6.1. Desde V0.7 los terrenos no se obtienen de esas carpetas: los dibuja `proyecto/terrenos.py`. Siguen usándose de ellas los jefes, la nave, el título y el final. Los enemigos normales (`enemigos.py`) y el marcador (`marcador.py`) también se dibujan por código; la música es de `music.py`.
