Instalar requirements.txt. Ejecutar preparar_emulador.sh con git, make y compilador C. Después: python validate_v06.py, python respawn_v06.py y python gameover_v06.py. Repetir con SMS_REGION=ntsc-u para NTSC. Los tests no modifican RAM; pilot_v02.py es el piloto por mando reutilizado y actualizado, y check_v02.py contiene sus lectores de estado. Las pruebas exigen que ROM y símbolos coincidan con build_manifest.json.

Revisión 3: `emulador/prueba_humo.py` (ver `emulador/LEEME.md`), que no necesita compilar ni instalar nada más que Pillow.

V0.6.1: ejecutar python cheat_v061.py, también con SMS_REGION=ntsc-u. Los informes de campaña anteriores están en resultados_v0.6.1_historico/base_v06.

Los resultados guardados pertenecen a la ROM V0.6.1; `run_sms.py` espera ahora `NEPTUNO_ATACA_SMS_V1.0.sms` y su manifiesto, de modo que no valida resultados antiguos.
