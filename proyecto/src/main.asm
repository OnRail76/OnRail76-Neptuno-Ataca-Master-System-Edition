; NEPTUNO ATACA — Master System. Tony C. Ware, 2026.
; SjASMPlus, cartucho de 256 KiB, vídeo Mode 4 y sprites 8x8.
    INCLUDE "../assets/constants.inc"
vdp_data equ $be
vdp_control equ $bf
joypad equ $dc
psg equ $7f
    DEVICE NOSLOT64K
    ORG 0
    jp boot
    defs $38-$,0
irq:
    push af
    in a,(vdp_control)       ; Reconocer la interrupción de cuadro.
    and $80
    jr z,irq_done
    ld a,(irq_tick)
    inc a
    ld (irq_tick),a
irq_done:
    pop af
    ei
    reti
    defs $66-$,0
    retn                    ; Botón PAUSE reservado.
    defs $100-$,0
boot:
    di
    xor a
    ld ($fffc),a            ; SRAM desactivada, mapper Sega en sus tres páginas.
    ld ($fffd),a
    inc a
    ld ($fffe),a
    inc a
    ld ($ffff),a
    im 1
    ld sp,$dff0
    xor a
    ld hl,$c000
    ld de,$c001
    ld bc,$1fdf
    ld (hl),a
    ldir                    ; Inicialización de RAM de trabajo.
    ld a,$9f
    out (psg),a
    ld a,$bf
    out (psg),a
    ld a,$df
    out (psg),a
    ld a,$ff
    out (psg),a
    ld a,$ff
    out ($3f),a             ; Entradas TH/TR.
    ld hl,registers
    ld b,11
    ld c,$80
set_registers:
    ld a,(hl)
    out (vdp_control),a
    ld a,c
    out (vdp_control),a
    inc hl
    inc c
    djnz set_registers
    ld hl,0
    call vram_address
    ld bc,$4000
clear_vram:
    xor a
    out (vdp_data),a
    dec bc
    ld a,b
    or c
    jr nz,clear_vram
    call stage_bank
    ld hl,bg_patterns
    ld de,$0000
    ld bc,$2800
    call transfer
    call music_bank
    ld hl,sprite_patterns
    ld de,$2800
    ld bc,$1000
    call transfer
    xor a
    out (vdp_control),a
    ld a,$c0
    out (vdp_control),a
    ld hl,palettes
    ld b,32
    ld c,vdp_data
    otir
    call detect_video
    call load_title
    ei
frame_loop:
    ld a,(irq_tick)
wait_frame:
    halt
    ld hl,irq_tick
    cp (hl)
    jr z,wait_frame
    ; Las escrituras al VDP se concentran en VBlank.
    di
    call publish
    ei
    in a,(joypad)
    cpl
    and $3f
    ld (keys),a
    call music_tick
    call reward_sound
    ld a,(state)
    or a
    jp z,title_logic
    cp 2
    jp nc,over_logic
    call game_logic
    call build_sprites
    jp frame_loop

; HL dirección de VRAM, comando de escritura.
vram_address:
    ld a,l
    out (vdp_control),a
    ld a,h
    or $40
    out (vdp_control),a
    ret
; HL fuente ROM, DE destino VRAM, BC longitud de bytes.
transfer:
    push hl
    ex de,hl
    call vram_address
    pop hl
transfer_loop:
    ld a,(hl)
    out (vdp_data),a
    inc hl
    dec bc
    ld a,b
    or c
    jr nz,transfer_loop
    ret
display_off:
    ld a,$80
    out (vdp_control),a
    ld a,$81
    out (vdp_control),a
    ret
display_on:
    ld a,$e0
    out (vdp_control),a
    ld a,$81
    out (vdp_control),a
    ret
load_bg_palette:
    xor a
    out (vdp_control),a
    ld a,$c0
    out (vdp_control),a
    ld b,16
    ld c,vdp_data
    otir
    ret
load_title:
    call display_off
    xor a
    out (vdp_control),a      ; Quita el desplazamiento horizontal de GAME OVER.
    ld a,$88
    out (vdp_control),a
    ld hl,title_palette
    call load_bg_palette
    xor a
    ld (music_mode),a
    ld (music_theme),a
    call music_reset
    ld hl,title_patterns
    ld de,0
    ld bc,TITLE_PATTERN_BYTES
    call transfer
    xor a
    ld (state),a
    ld (cheat_enabled),a
    ld (cheat_step),a
    ld (title_previous_keys),a
    ld (boss_state),a
    ld (warning_dirty),a
    ld (scroll),a
    ld (pending_row),a
    ld (hud_dirty),a
    ld (armed),a
    call clear_sat
    ld hl,title_map
    ld de,$3800
    ld bc,1536
    call transfer
    call display_on
    ret
; Secuencia secreta por pulsaciones nuevas: ABAJO, ABAJO, BOTÓN 2.
; Un botón mantenido cuenta una vez; cualquier otra pulsación rompe la secuencia.
title_cheat:
    ld a,(title_previous_keys)
    cpl
    ld b,a
    ld a,(keys)
    ld (title_previous_keys),a
    and b
    ret z
    ld b,a
    ld a,(cheat_enabled)
    or a
    ret nz
    ld a,(cheat_step)
    cp 2
    jr z,cheat_expect_button2
    ld a,b
    cp $02
    jr nz,cheat_reset
    ld hl,cheat_step
    inc (hl)
    ret
cheat_expect_button2:
    ld a,b
    cp $20
    jr nz,cheat_reset
    ld a,1
    ld (cheat_enabled),a
    ret
cheat_reset:
    xor a
    ld (cheat_step),a
    ret

title_logic:
    call title_cheat
    ld a,(keys)
    and $10
    jr nz,title_pressed
    ld a,1
    ld (armed),a
    jp frame_loop
title_pressed:
    ld a,(armed)
    or a
    jp z,frame_loop
    di
    call start_game
    ei
    jp frame_loop

start_game:
    ld a,1
    ld (stage),a
    jp start_stage
start_stage:
    call display_off
    ld a,(stage)
    dec a
    add a,a
    add a,a
    add a,a
    add a,a
    ld e,a
    ld d,0
    ld hl,phase_palettes
    add hl,de
    call load_bg_palette
    xor a
    ld (music_mode),a
    ld a,(stage)
    ld (music_theme),a
    call music_reset
    ld hl,sprite_patterns
    ld de,$2800
    ld bc,$1000
    call transfer
    call stage_bank
    ld hl,bg_patterns
    ld de,0
    ld bc,$2800
    call transfer
    call music_bank
    ld hl,game_start
    ld de,game_start+1
    ld bc,game_end-game_start-1
    xor a
    ld (hl),a
    ldir
    ld a,1
    ld (state),a
    ld (hud_dirty),a
    ld a,3
    ld (lives),a
    ld a,88
    ld (player_x),a
    ld a,152
    ld (player_y),a
    ld a,12
    ld (wave_timer),a
    ld a,255
    ld (turret_last),a
    ld (turret_y),a
    ld (pickup_y),a
    ld hl,enemies
    ld de,8
    ld b,MAX_ACT
init_enemies:
    ld (hl),255
    add hl,de
    djnz init_enemies
    ld hl,player_shots
    ld de,2
    ld b,12
init_shots:
    ld (hl),255
    add hl,de
    djnz init_shots
    ld hl,enemy_shots
    ld de,10
    ld b,MAX_SHELL
init_shells:
    ld (hl),255
    add hl,de
    djnz init_shells
    ; Cargar las 28 filas iniciales, conservando las columnas HUD.
    call stage_bank
    ld hl,world_map
    ld de,$3800
    ld b,28
initial_row:
    push bc
    push de
    ld bc,48
    call transfer
    pop de
    ld a,e
    add a,64
    ld e,a
    jr nc,initial_no_carry
    inc d
initial_no_carry:
    pop bc
    djnz initial_row
    call music_bank
    ld hl,hud_map
    ld de,$3830
    ld b,24
initial_hud:
    push bc
    push de
    ld bc,16
    call transfer
    pop de
    ld a,e
    add a,64
    ld e,a
    jr nc,hud_no_carry
    inc d
hud_no_carry:
    pop bc
    djnz initial_hud
    call build_sprites
    call publish
    call display_on
    ret

publish:
    ld a,(end_pending)
    or a
    jp nz,show_gameover
    ; Publicar las posiciones preparadas durante el cuadro anterior.
    ld hl,$3f00
    call vram_address
    ld hl,sat_buffer
    ld b,0
    ld c,vdp_data
    otir
    ld a,(scroll)
    out (vdp_control),a
    ld a,$89
    out (vdp_control),a
    ld a,(pending_row)
    or a
    call nz,upload_row
    ld a,(hud_dirty)
    or a
    call nz,update_hud
    ld a,(state)
    cp 1
    call z,publish_turret
    call publish_boss_row
    ret
upload_row:
    call stage_bank
    xor a
    ld (pending_row),a
    ld a,(scroll)
    and $f8
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl               ; Fila física * 64.
    ld de,$3800
    add hl,de
    call vram_address
    ld a,(world_row)
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,de               ; Fila lógica * 48.
    ld de,world_map
    add hl,de
    ld b,48
    ld c,vdp_data
    otir
    jp music_bank

game_logic:
    ld a,(respawn_timer)
    or a
    jp nz,respawn_pause
    ld hl,(game_ticks)
    inc hl
    ld (game_ticks),hl
noise_done:
    ld a,(invulnerable)
    or a
    jr z,invul_done
    dec a
    ld (invulnerable),a
invul_done:
    ld a,(player_explosion)
    or a
    jr z,player_explosion_done
    dec a
    ld (player_explosion),a
player_explosion_done:
    call movement
    ld a,(boss_state)
    or a
    jr nz,game_boss
    call advance_map
    ld a,(boss_respite)
    or a
    jr nz,no_world_turret
    ld a,(stage)
    cp 1
    call nz,turret_logic
no_world_turret:
    call check_boss_start
    jr game_actors
game_boss:
    call boss_logic
game_actors:
    call enemy_logic
    call player_fire
    call move_player_shots
    call move_enemy_shots
    call pickup_logic
    ld a,(explosion_timer)
    or a
    jr z,explosion_done
    dec a
    ld (explosion_timer),a
explosion_done:
    call blast_tick
    ld a,(respawn_timer)
    or a
    ret nz
    ld a,(lives)
    or a
    ret nz
game_over_begin:
    ld a,2
    ld (state),a
    ld hl,180               ; Al menos tres segundos también en NTSC.
    ld (end_timer),hl
    xor a
    ld (armed),a
    ; El rótulo se aplica en VBlank con scroll bloqueado.
    ld a,1
    ld (end_pending),a
    ret

respawn_pause:
    ld hl,respawn_timer
    dec (hl)
    jr z,respawn_now
    ld a,(player_explosion)
    or a
    jr z,respawn_fx
    dec a
    ld (player_explosion),a
respawn_fx:
    ld a,(explosion_timer)
    or a
    ret z
    dec a
    ld (explosion_timer),a
    ret
respawn_now:
    ld a,(lives)
    or a
    jp z,game_over_begin
    xor a
    ld (player_explosion),a
    ld (explosion_timer),a
    ld (fire_cooldown),a
    ld a,84
    ld (player_x),a
    ld a,152
    ld (player_y),a
    ld a,(video_hz)
    add a,a
    ld (invulnerable),a
    jp clear_projectiles
clear_projectiles:
    ld hl,enemy_shots
    ld de,10
    ld b,MAX_SHELL
clear_hostile:
    ld (hl),255
    add hl,de
    djnz clear_hostile
    ld hl,player_shots
    ld de,2
    ld b,12
clear_friendly:
    ld (hl),255
    add hl,de
    djnz clear_friendly
    ret
; Distinguir el salto interno del contador: $DA->$D5 NTSC, $F2->$BA PAL.
detect_video:
    in a,($7e)
    ld e,a
    ld bc,20000
video_sample:
    in a,($7e)
    cp e
    jr nc,video_next
    cp $80
    jr c,video_next          ; Ignorar el retorno $FF->$00.
    cp $d0
    jr c,video_pal
    ld a,60
    jr video_store
video_next:
    ld e,a
    dec bc
    ld a,b
    or c
    jr nz,video_sample
    ld a,60
    jr video_store
video_pal:
    ld a,50
video_store:
    ld (video_hz),a
    ret

movement:
    ld a,(keys)
    ld b,a
    ld a,(player_x)
    bit 2,b
    jr z,move_right
    sub 3
    jr nc,move_right
    xor a
move_right:
    bit 3,b
    jr z,store_x
    add a,3
    cp 169
    jr c,store_x
    ld a,168
store_x:
    ld (player_x),a
    ld a,(player_y)
    bit 0,b
    jr z,move_down
    sub 3
    cp 8
    jr nc,move_down
    ld a,8
move_down:
    bit 1,b
    jr z,store_y
    add a,3
    cp 167
    jr c,store_y
    ld a,166
store_y:
    ld (player_y),a
    ret
advance_map:
    ld a,(scroll)
    and 7
    jr nz,scroll_pixel
    ld a,(world_row)
    or a
    jr nz,row_previous
    ld a,112
row_previous:
    dec a
    ld (world_row),a
    ld a,1
    ld (pending_row),a
scroll_pixel:
    ld a,(scroll)
    or a
    jr nz,scroll_previous
    ld a,224
scroll_previous:
    dec a
    ld (scroll),a
    ld hl,(distance)
    inc hl
    ld a,h
    cp 3
    jr nz,distance_ready
    ld a,l
    cp $80
    jr nz,distance_ready
    ld hl,0
distance_ready:
    ld (distance),hl
    ret

; Cuatro actores de ocho bytes: Y,X,tipo,HP,edad,dx,disparo,reservado.
; El guion intercala entradas; los bombarderos mantienen posición antes de salir.
; ---------------------------------------------------------------------------
; Actores enemigos (hasta MAX_ACT). Registro de 8 bytes:
; 0 Y, 1 X, 2 familia (sprite), 3 resistencia, 4 reloj de vida, 5 ancla/ayuda,
; 6 temporizador de disparo, 7 patrón.
; Familias: 0 interceptor, 1 pesado, 2 soldado, 3 tanque, 4 cuña, 5 insecto.
; Cada patrón tiene una rutina de movimiento (IX = actor) y un periodo de disparo.
; ---------------------------------------------------------------------------
MAX_BLAST equ 10
MAX_ACT equ 6
MAX_SHELL equ 32
PAT_SNAKE equ 0
PAT_BLOCK_A equ 1
PAT_RAIN equ 2
PAT_PINCER equ 3
PAT_KAMIKAZE equ 4
PAT_SNIPER equ 5
PAT_ORBIT0 equ 6
PAT_LEADER equ 10
PAT_AMBUSH equ 11
PAT_DANMAKU equ 12
PAT_FOOT equ 13
PAT_TANK equ 14
PAT_BLOCK_B equ 15
PAT_BONUS equ 16
PAT_EXIT equ 17
PAT_FLANK equ 18
PAT_SNAKE2 equ 19

enemy_logic:
    ld a,(boss_state)
    or a
    jr nz,actors_only
    ld hl,wave_timer
    dec (hl)
    call z,spawn_wave_member
actors_only:
    ld ix,enemies
    ld b,MAX_ACT
actor_loop:
    push bc
    ld a,(ix+0)
    cp 255
    jp z,actor_next
    inc (ix+4)
    call actor_pattern
    jp actor_shoot

actor_pattern:
    ld a,(ix+7)
    add a,a
    add a,a
    ld e,a
    ld d,0
    ld hl,pattern_table
    add hl,de
    ld e,(hl)
    inc hl
    ld d,(hl)
    ex de,hl
    jp (hl)

; Tabla de patrones: rutina, periodo de disparo (0 = no dispara), reservado.
pattern_table:
    dw pat_snake
    db 90,0
    dw pat_block_a
    db 80,0
    dw pat_rain
    db 0,0
    dw pat_pincer
    db 70,0
    dw pat_kamikaze
    db 0,0
    dw pat_sniper
    db 0,0
    dw pat_orbit
    db 0,0
    dw pat_orbit
    db 0,0
    dw pat_orbit
    db 0,0
    dw pat_orbit
    db 0,0
    dw pat_leader
    db 46,0
    dw pat_ambush
    db 0,0
    dw pat_danmaku
    db 0,0
    dw pat_foot
    db 60,0
    dw pat_tank
    db 44,0
    dw pat_block_b
    db 80,0
    dw pat_bonus
    db 0,0
    dw pat_exit
    db 0,0
    dw pat_flank
    db 56,0
    dw pat_snake2
    db 90,0

; Información por familia: tile base, desfase del 2º fotograma, columnas, filas,
; ancho y alto de impacto, puntos, reservado.
kind_info:
    db 91,9,3,3,24,24,25,0
    db 109,9,3,3,24,24,100,0
    db 127,4,2,2,16,16,25,0
    db 135,9,3,3,24,24,100,0
    db 153,0,2,3,16,24,25,0
    db 159,0,2,2,16,16,50,0

; Seno desplazado: A = índice, devuelve A = sine_path[A & 63] (con signo).
sine_get:
    and 63
    ld e,a
    ld d,0
    ld hl,sine_path
    add hl,de
    ld a,(hl)
    ret
; Igual, multiplicado por 1,5.
sine_15:
    call sine_get
    ld e,a
    sra a
    add a,e
    ret

pat_snake:
    ld a,(ix+4)
    cp 3
    jr c,pat_down
    srl a
    call sine_get
    add a,a
    jr snake_x
pat_snake2:
    ld a,(ix+4)
    cp 3
    jr c,pat_down
    call sine_get
    ld b,a
    sra a
    add a,b
snake_x:
    add a,(ix+5)
    ld (ix+1),a
pat_down:
    inc (ix+0)
    ret
pat_exit:
    ld a,(ix+0)
    add a,3
    ld (ix+0),a
    ret

; Formación en bloque: filas que se alinean y barren juntas de lado a lado.
pat_block_a:
    ld c,72
    jr pat_block
pat_block_b:
    ld c,40
pat_block:
    ld a,(ix+4)
    cp 230
    jr c,block_go
    ld (ix+7),PAT_EXIT
    ret
block_go:
    ld a,(ix+0)
    cp c
    jr nc,block_hold
    inc (ix+0)
block_hold:
    ld a,(game_ticks)
    srl a
    call sine_get
    add a,a
    add a,(ix+5)
    ld (ix+1),a
    ret

; Lluvia directa: caída vertical; la velocidad (1-4) sale de la columna aleatoria.
pat_rain:
    ld a,(ix+5)
    rrca
    rrca
    rrca
    and 3
    inc a
    ld b,a
rain_step:
    inc (ix+0)
    djnz rain_step
    ret

; Pinza lateral: entra por un borde a media altura y converge hacia el centro.
pat_pincer:
    ld a,(ix+5)
    cp 84
    ld a,(ix+1)
    jr nc,pincer_from_right
    cp 84
    jr nc,pincer_done
    add a,2
    jr pincer_move
pincer_from_right:
    cp 85
    jr c,pincer_done
    sub 2
pincer_move:
    ld (ix+1),a
    ld a,(ix+4)
    and 1
    ret nz
    inc (ix+0)
    ret
pincer_done:
    inc (ix+0)
    inc (ix+0)
    ret

; Kamikaze: entra, se detiene fijando la última posición del jugador y se lanza.
pat_kamikaze:
    ld a,(ix+4)
    cp 24
    jr nc,kamikaze_wait
    inc (ix+0)
    inc (ix+0)
    ret
kamikaze_wait:
    cp 40
    jr nz,kamikaze_check
    ld a,(player_x)
    ld (ix+5),a              ; Destino fijado: X del jugador en este instante.
    ret
kamikaze_check:
    cp 56
    ret c
    ld a,(ix+5)
    sub (ix+1)               ; destino - X
    jr z,kamikaze_fall
    jr c,kamikaze_left
    cp 3
    jr c,kamikaze_snap
    ld a,(ix+1)
    add a,3
    jr kamikaze_set
kamikaze_left:
    neg
    cp 3
    jr c,kamikaze_snap
    ld a,(ix+1)
    sub 3
    jr kamikaze_set
kamikaze_snap:
    ld a,(ix+5)
kamikaze_set:
    ld (ix+1),a
kamikaze_fall:
    ld a,(ix+0)
    add a,3
    ld (ix+0),a
    ret

; Francotirador: baja al tercio superior, dispara tres veces al jugador y huye.
pat_sniper:
    ld a,(ix+4)
    cp 96
    jr nc,sniper_flee
    ld a,(ix+0)
    cp 56
    jr nc,sniper_hold
    inc (ix+0)
    inc (ix+0)
    ret
sniper_hold:
    ld a,(ix+4)
    cp 44
    jr z,sniper_fire
    cp 62
    jr z,sniper_fire
    cp 80
    ret nz
sniper_fire:
    ld a,(ix+0)
    add a,12
    ld d,a
    ld a,(ix+1)
    add a,8
    ld e,a
    push ix
    call launch_aimed
    pop ix
    ret
sniper_flee:
    dec (ix+0)
    dec (ix+0)
    ret

; Altura del centro de una escolta: baja despacio, aguanta y se retira.
escort_height:
    ld a,(ix+4)
    cp 220
    jr nc,escort_rise
    srl a
    cp 28
    jr c,escort_low
    ld a,28
escort_low:
    add a,28
    ret
escort_rise:
    sub 220
    add a,a
    ld b,a
    ld a,56
    sub b
    ret
pat_leader:
    call escort_height
    ld (ix+0),a
    ret
; Orbitadores: cuatro fases (patrones 6-9) alrededor del centro de la escolta.
pat_orbit:
    ld a,(ix+7)
    sub PAT_ORBIT0
    rlca
    rlca
    rlca
    rlca
    ld b,a
    ld a,(ix+4)
    srl a
    add a,b
    ld c,a
    call sine_15
    push af
    call escort_height
    add a,4
    ld b,a
    pop af
    add a,b
    ld (ix+0),a
    ld a,c
    add a,16
    call sine_15
    add a,(ix+5)
    ld (ix+1),a
    ret

; Emboscada inferior: avisa parpadeando en el borde inferior y sube a gran velocidad.
pat_ambush:
    ld a,(ix+4)
    cp 50
    ret c
    ld a,(ix+0)
    sub 4
    ld (ix+0),a
    ret

; Danmaku: pesado inmóvil arriba al centro; anillos radiales y espiral lenta.
pat_danmaku:
    ld a,(ix+4)
    cp 1
    jr nz,danmaku_run
    ld a,(ix+5)              ; Primer cuadro: el ancla X (>= 4) se cambia por el contador de vueltas.
    cp 4
    jr c,danmaku_first_done
    ld (ix+5),0
danmaku_first_done:
    ld a,1
danmaku_run:
    or a
    jr nz,danmaku_not_wrap
    inc (ix+5)
danmaku_not_wrap:
    ld a,(ix+5)
    cp 3
    jr nc,danmaku_leave
    ld a,(ix+0)
    cp 24
    jr nc,danmaku_fire
    inc (ix+0)
    ret
danmaku_leave:
    dec (ix+0)
    dec (ix+0)
    ret
danmaku_fire:
    ld a,(ix+4)
    and 127
    jr nz,danmaku_spiral
    ld b,16
    ld c,0
danmaku_ring:
    push bc
    ld a,(ix+0)
    add a,12
    ld d,a
    ld a,(ix+1)
    add a,12
    ld e,a
    ld a,c
    push ix
    call launch_dir
    pop ix
    pop bc
    inc c
    djnz danmaku_ring
danmaku_spiral:
    ld a,(ix+4)
    and 3
    ret nz
    ld a,(ix+4)
    srl a
    srl a
    ld b,a
    add a,a
    add a,b
    and 15
    ld c,a
    ld a,(ix+0)
    add a,12
    ld d,a
    ld a,(ix+1)
    add a,12
    ld e,a
    ld a,c
    push ix
    call launch_dir
    pop ix
    ret

; Infantería al ataque: corre hacia abajo por la carretera.
pat_foot:
    inc (ix+0)
    inc (ix+0)
    ret
; Emboscada lateral: sale por un borde, cruza hacia la vía y avanza.
pat_flank:
    ld a,(ix+4)
    cp 22
    jr nc,pat_foot
    ld a,(ix+5)
    cp 84
    ld a,(ix+1)
    jr nc,flank_left
    add a,2
    jr flank_store
flank_left:
    sub 2
flank_store:
    ld (ix+1),a
    inc (ix+0)
    ret
; Tanque: avanza despacio, ligeramente más rápido que el terreno.
pat_tank:
    inc (ix+0)
    ld a,(ix+4)
    and 3
    ret nz
    inc (ix+0)
    ret
; Oleada bonus: cruza en diagonal sin disparar.
pat_bonus:
    ld a,(ix+5)
    cp 84
    ld a,(ix+1)
    jr nc,bonus_left_dir
    add a,3
    jr bonus_x
bonus_left_dir:
    sub 3
bonus_x:
    ld (ix+1),a
    inc (ix+0)
    inc (ix+0)
    cp 172
    ret c
    ld (ix+0),200              ; Fuera de pantalla: lo retira actor_shoot.
    ret

actor_shoot:
    ld a,(ix+0)
    cp 182
    jr nc,actor_remove
    ld a,(ix+7)
    add a,a
    add a,a
    ld e,a
    ld d,0
    ld hl,pattern_table+2
    add hl,de
    ld a,(hl)
    or a
    jr z,actor_collision
    dec (ix+6)
    jr nz,actor_collision
    ld (ix+6),a
    ld a,(ix+0)
    cp 145                   ; Evitar tiros nuevos a quemarropa desde abajo.
    jr nc,actor_collision
    add a,12
    ld d,a
    ld a,(ix+1)
    add a,8
    ld e,a
    push ix
    call launch_aimed
    pop ix
actor_collision:
    ld a,(ix+7)              ; La advertencia de emboscada no hace daño.
    cp PAT_AMBUSH
    jr nz,actor_hit_test
    ld a,(ix+4)
    cp 50
    jr c,actor_next
actor_hit_test:
    ld a,(ix+2)
    add a,a
    add a,a
    add a,a
    ld e,a
    ld d,0
    ld hl,kind_info+4
    add hl,de
    ld c,(hl)                ; Ancho.
    inc hl
    ld b,(hl)                ; Alto.
    ; Punto de impacto del jugador: 3x3 en el centro de la nave (24x24).
    inc c
    inc c
    inc b
    inc b
    ld a,(player_x)
    add a,11
    sub (ix+1)
    cp c
    jr nc,actor_next
    ld a,(player_y)
    add a,11
    sub (ix+0)
    cp b
    jr nc,actor_next
    call damage_player
    jr actor_next
actor_remove:
    ld a,(ix+7)
    cp PAT_BONUS
    jr nz,actor_removed
    ld a,1
    ld (bonus_escaped),a
    ld hl,bonus_left
    dec (hl)
actor_removed:
    ld (ix+0),255
actor_next:
    ld de,8
    add ix,de
    pop bc
    dec b
    jp nz,actor_loop
    ret
spawn_wave_member:
    ld ix,enemies
    ld b,MAX_ACT
find_actor:
    ld a,(ix+0)
    cp 255
    jr z,actor_available
    ld de,8
    add ix,de
    djnz find_actor
    ld a,6
    ld (wave_timer),a
    ret
actor_available:
    ld a,(wave_index)
    cp WAVE_COUNT
    jr c,spawn_script
    ld a,255
    ld (wave_timer),a
    ret
spawn_script:
    ld l,a
    ld h,0
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,de
    push hl
    ld hl,wave_pointers
    call stage_pointer
    ex de,hl
    pop hl
    add hl,de
    ld a,(hl)
    cp 255
    call z,random_x
    ld (ix+1),a
    ld (ix+5),a
    inc hl
    ld a,(hl)
    ld (ix+2),a
    inc hl
    ld a,(hl)
    ld (ix+7),a
    inc hl
    ld a,(hl)
    ld (ix+0),a
    inc hl
    ld a,(hl)
    ld (wave_timer),a
    inc hl
    ld a,(hl)
    ld (ix+3),a
    ld (ix+4),0
    ld (ix+6),48
    ld a,(ix+7)
    cp PAT_BONUS
    jr nz,spawn_counted
    ld hl,bonus_left
    ld a,(hl)
    or a
    jr nz,bonus_more
    ld (bonus_escaped),a
bonus_more:
    inc (hl)
spawn_counted:
    ld hl,wave_index
    inc (hl)
    ret
; Columna pseudoaleatoria 0-159 (congruencial más el reloj de juego).
random_x:
    push bc
    ld a,(rng)
    ld b,a
    add a,a
    add a,a
    add a,b
    add a,17
    ld b,a
    ld a,(game_ticks)
    add a,b
    ld (rng),a
    pop bc
    cp 160
    ret c
    sub 160
    ret

; Disparo radial: A = dirección 0-15 (0 derecha, 4 abajo), DE = origen (D = Y, E = X).
; Destruye IX: el llamador lo guarda.
launch_dir:
    ld c,a
    ld b,0
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,bc
    ld bc,dir_table
    add hl,bc
    ld ix,enemy_shots
    ld b,MAX_SHELL
dir_find:
    ld a,(ix+0)
    cp 255
    jr z,dir_free
    push de
    ld de,10
    add ix,de
    pop de
    djnz dir_find
    ret
dir_free:
    ld (ix+1),e
    ld (ix+0),d
    ld a,(hl)
    ld (ix+2),a
    inc hl
    ld a,(hl)
    ld (ix+3),a
    inc hl
    ld a,(hl)
    ld (ix+5),a
    inc hl
    ld a,(hl)
    ld (ix+6),a
    inc hl
    ld a,(hl)
    ld (ix+8),a
    xor a
    ld (ix+4),a
    ld (ix+7),a
    ret
dir_table:
    db 24,1,0,1,24 ; 0
    db 22,1,9,1,22 ; 1
    db 17,1,17,1,17 ; 2
    db 9,1,22,1,22 ; 3
    db 0,1,24,1,24 ; 4
    db 9,255,22,1,22 ; 5
    db 17,255,17,1,17 ; 6
    db 22,255,9,1,22 ; 7
    db 24,255,0,1,24 ; 8
    db 22,255,9,255,22 ; 9
    db 17,255,17,255,17 ; 10
    db 9,255,22,255,22 ; 11
    db 0,1,24,255,24 ; 12
    db 9,1,22,255,22 ; 13
    db 17,1,17,255,17 ; 14
    db 22,1,9,255,22 ; 15

    INCLUDE "waves.inc"

; Un emplazamiento naval y otro costero, ligados a coordenadas del mapa.
turret_logic:
    ld hl,(distance)
    ld de,56
    add hl,de
    call wrap_world
    ld a,h
    or a
    jr nz,try_coast
    ld a,l
    cp 176
    jr nc,try_coast
    ld (turret_y),a
    ld a,56
    ld (turret_x),a
    xor a
    jr turret_found
try_coast:
    ld hl,(distance)
    ld de,480
    add hl,de
    call wrap_world
    ld a,h
    or a
    jr nz,no_turret
    ld a,l
    cp 176
    jr nc,no_turret
    ld (turret_y),a
    ld a,160
    ld (turret_x),a
    ld a,1
turret_found:
    ld b,a
    ld a,(turret_last)
    cp b
    jr z,turret_existing
    ld a,b
    ld (turret_last),a
    ld a,8
    ld (turret_hp),a
    ld a,38
    ld (turret_cooldown),a
turret_existing:
    ld a,(turret_hp)
    or a
    ret z
    call aim_turret
    ld hl,turret_cooldown
    dec (hl)
    ret nz
    ld (hl),80
    jp launch_shell
no_turret:
    ld a,255
    ld (turret_y),a
    ld (turret_last),a
    ret
wrap_world:
    ld de,896
    or a
    sbc hl,de
    ret nc
    add hl,de
    ret
aim_turret:
    ; Ocho orientaciones gráficas. Las balas usan el vector completo.
    ld a,(player_x)
    ld b,a
    ld a,(turret_x)
    ld c,a
    ld a,b
    sub c
    ld b,0
    jr nc,aim_dx_positive
    neg
    ld b,1
aim_dx_positive:
    ld d,a
    ld a,(player_y)
    ld c,a
    ld a,(turret_y)
    ld e,a
    ld a,c
    sub e
    ld c,0
    jr nc,aim_dy_positive
    neg
    ld c,1
aim_dy_positive:
    ld e,a
    ld a,d
    cp 14
    jr nc,aim_horizontal
    ld a,4
    bit 0,c
    jr z,aim_done
    xor a
    jr aim_done
aim_horizontal:
    ld a,e
    cp 14
    jr nc,aim_diagonal
    ld a,2
    bit 0,b
    jr z,aim_done
    ld a,6
    jr aim_done
aim_diagonal:
    ld a,3
    bit 0,c
    jr z,aim_lower
    ld a,1
aim_lower:
    bit 0,b
    jr z,aim_done
    ld e,a
    ld a,8
    sub e
aim_done:
    add a,a
    add a,a
    add a,SPR_TURRET0
    ld (turret_tile),a
    ret

player_fire:
    ld a,(boss_state)
    cp 4
    ret nc
    cp 1
    ret z
    ld a,(respawn_timer)
    or a
    ret nz
    ld a,(fire_cooldown)
    or a
    jr z,ready_fire
    dec a
    ld (fire_cooldown),a
    ret
ready_fire:
    ld a,(keys)
    and $10
    ret z
    ld ix,player_shots
    ld b,12
free_shot:
    ld a,(ix+0)
    cp 255
    jr z,fire_here
    inc ix
    inc ix
    djnz free_shot
    ret
fire_here:
    ld a,(player_y)
    sub 7
    ld (ix+0),a
    ld a,(player_x)
    add a,8
    ld (ix+1),a
    ld a,(weapon_level)
    ld c,a
    ld a,4
    sub c
    ld (fire_cooldown),a
    ld a,(noise_timer)
    cp 3
    ret nc
    ld a,$e4
    out (psg),a
    ld a,$fa
    out (psg),a
    ld a,2
    ld (noise_timer),a
    ret

move_player_shots:
    ld ix,player_shots
    ld b,12
shot_loop:
    push bc
    ld a,(ix+0)
    cp 255
    jp z,shot_next
    sub 5
    jp c,shot_remove
    ld (ix+0),a
    ld iy,enemies
    ld b,MAX_ACT
shot_actor_loop:
    ld a,(iy+0)
    cp 255
    jp z,shot_actor_next
    ld d,a
    ld e,(iy+1)
    ld a,(iy+7)
    cp PAT_AMBUSH
    jr nz,shot_actor_live
    ld a,(iy+4)
    cp 50
    jp c,shot_actor_next
shot_actor_live:
    push de
    ld a,(iy+2)
    add a,a
    add a,a
    add a,a
    ld e,a
    ld d,0
    ld hl,kind_info+4
    add hl,de
    pop de
    ld c,(hl)
    inc hl
    ld a,(ix+1)
    add a,3
    sub e
    cp c
    jr nc,shot_actor_next
    ld c,(hl)
    ld a,(ix+0)
    add a,3
    sub d
    cp c
    jr nc,shot_actor_next
    ld a,(weapon_level)
    cp 2
    jr nz,shot_actor_damage
    dec (iy+3)
    jr z,shot_actor_killed
shot_actor_damage:
    dec (iy+3)
    jp nz,shot_remove
shot_actor_killed:
    ld a,(iy+1)
    add a,4
    ld (explosion_x),a
    ld a,(iy+0)
    ld (explosion_y),a
    push ix
    call drop_pickup
    pop ix
    ld a,(iy+2)
    add a,a
    add a,a
    add a,a
    ld e,a
    ld d,0
    ld hl,kind_info+6
    add hl,de
    ld a,(hl)
    ld (iy+0),255
    call award
    call explosion
    jr shot_remove
shot_actor_next:
    ld de,8
    add iy,de
    dec b
    jp nz,shot_actor_loop
shot_turret:
    ld a,(boss_state)
    or a
    jp nz,shot_boss
    ld a,(turret_hp)
    or a
    jp z,shot_next
    ld a,(turret_y)
    cp 255
    jp z,shot_next
    ld d,a
    ld a,(turret_x)
    ld e,a
    call shot_hits
    jr nc,shot_next
    ld hl,turret_hp
    dec (hl)
    jr nz,shot_remove
    ld a,(turret_x)
    ld (explosion_x),a
    ld a,(turret_y)
    ld (explosion_y),a
    ld a,50
    call award
    call explosion
shot_remove:
    ld (ix+0),255
shot_next:
    inc ix
    inc ix
    pop bc
    dec b
    jp nz,shot_loop
    ret
shot_hits:
    ; Centro del proyectil frente a un rectángulo de 16x16.
    ld a,(ix+1)
    add a,3
    sub e
    cp 16
    jr nc,no_hit
    ld a,(ix+0)
    add a,3
    sub d
    cp 16
    ret
no_hit:
    or a
    ret
award:
    ld e,a
    ld d,0
    ld hl,(score)
    add hl,de
    ld (score),hl
    ld a,1
    ld (hud_dirty),a
    ret
explosion:
    ld a,18
    ld (explosion_timer),a
    ld a,$e7
    out (psg),a
    ld a,$f3
    out (psg),a
    ld a,12
    ld (noise_timer),a
    ret

; Registro por bala enemiga
; 0 Y,1 X,2 |dx|,3 signo X,4 error X,5 |dy|,6 signo Y,7 error Y,8 mayor,9 libre.
launch_shell:
    ld a,(turret_x)
    add a,4
    ld e,a
    ld a,(turret_y)
    add a,4
    ld d,a
launch_aimed:
    ld a,(player_x)
    add a,8
    ld c,a
    ld a,(player_y)
    add a,8
    ld b,a
launch_target:
    ld a,c
    ld (aim_x),a
    ld a,b
    ld (aim_y),a
    ; Origen DE independiente del tipo de enemigo, ocho proyectiles activos.
    ld ix,enemy_shots
    ld b,MAX_SHELL
find_shell:
    ld a,(ix+0)
    cp 255
    jr z,shell_free
    push de
    ld de,10
    add ix,de
    pop de
    djnz find_shell
    ret
shell_free:
    ld (ix+1),e
    ld (ix+0),d
    ld a,(aim_x)
    sub e
    ld c,1
    jr nc,shell_dx
    neg
    ld c,255
shell_dx:
    ld (ix+2),a
    ld (ix+3),c
    ld b,a
    ld a,(aim_y)
    sub d
    ld c,1
    jr nc,shell_dy
    neg
    ld c,255
shell_dy:
    ld (ix+5),a
    ld (ix+6),c
    cp b
    jr nc,shell_major
    ld a,b
shell_major:
    or a
    jr nz,shell_nonzero
    inc a
shell_nonzero:
    ld (ix+8),a
    ld (ix+4),0
    ld (ix+7),0
    ret
move_enemy_shots:
    ld ix,enemy_shots
    ld b,MAX_SHELL
shell_loop:
    push bc
    ld a,(ix+0)
    cp 255
    jr z,shell_next
    ld b,2                 ; Media de 1,75 píxeles en el eje mayor.
    ld a,(game_ticks)
    and 3
    jr nz,shell_micro
    dec b
shell_micro:
    ld a,(ix+4)
    add a,(ix+2)
    jr c,shell_cross_x
    cp (ix+8)
    jr c,shell_store_x
shell_cross_x:
    sub (ix+8)
    ld c,a
    ld a,(ix+1)
    add a,(ix+3)
    ld (ix+1),a
    ld a,c
shell_store_x:
    ld (ix+4),a
    ld a,(ix+7)
    add a,(ix+5)
    jr c,shell_cross_y
    cp (ix+8)
    jr c,shell_store_y
shell_cross_y:
    sub (ix+8)
    ld c,a
    ld a,(ix+0)
    add a,(ix+6)
    ld (ix+0),a
    ld a,c
shell_store_y:
    ld (ix+7),a
    djnz shell_micro
    ld a,(ix+0)
    cp 185
    jr nc,shell_remove
    ld a,(ix+1)
    cp 185
    jr nc,shell_remove
    ld a,(player_x)
    ld c,a
    ld a,(ix+1)
    sub c
    sub 6
    cp 5                     ; Sólo el centro de la nave (5x5) recibe impactos.
    jr nc,shell_next
    ld a,(player_y)
    ld c,a
    ld a,(ix+0)
    sub c
    sub 6
    cp 5
    jr nc,shell_next
    call damage_player
shell_remove:
    ld (ix+0),255
shell_next:
    ld de,10
    add ix,de
    pop bc
    dec b
    jp nz,shell_loop
    ret
damage_player:
    ld a,(cheat_enabled)
    or a
    ret nz
    ld a,(respawn_timer)
    or a
    ret nz
    ld a,(invulnerable)
    or a
    ret nz
    xor a
    ld (weapon_level),a
    ld a,(video_hz)
    srl a
    ld (respawn_timer),a
    ld (player_explosion),a
    xor a
    ld (invulnerable),a
    ld hl,lives
    dec (hl)
    ld a,(player_x)
    ld (explosion_x),a
    ld a,(player_y)
    ld (explosion_y),a
    call explosion
    ld a,1
    ld (hud_dirty),a
    ret

; Los bombarderos sueltan cápsulas; también cada tercer interceptor.
drop_pickup:
    ld a,(iy+7)
    cp PAT_BONUS
    jr z,drop_bonus
    ld hl,kills
    inc (hl)
    ld a,(iy+2)
    cp 1
    jr z,drop_now            ; Los pesados siempre sueltan premio.
    ld a,(hl)
    and 3
    ret nz
    jr drop_now
drop_bonus:
    ld hl,bonus_left
    dec (hl)
    ret nz
    ld a,(bonus_escaped)
    or a
    ret nz                   ; Se escapó alguno: sin premio.
drop_now:
    ld a,(pickup_y)
    cp 255
    ret nz
    ld a,(iy+0)
    ld (pickup_y),a
    ld a,(iy+1)
    add a,4
    ld (pickup_x),a
    ld hl,pickups_dropped
    inc (hl)
    ld a,(hl)
    and 3
    ld a,0
    jr nz,drop_kind
    inc a
drop_kind:
    ld (pickup_kind),a
    ret
pickup_logic:
    ld a,(pickup_y)
    cp 255
    ret z
    ld b,a
    ld a,(game_ticks)
    and 1
    jr nz,pickup_collision
    inc b
    ld a,b
    cp 180
    jr nc,pickup_remove
    ld (pickup_y),a
pickup_collision:
    ld a,(player_y)
    sub b
    add a,17
    cp 38
    ret nc
    ld a,(pickup_x)
    ld b,a
    ld a,(player_x)
    sub b
    add a,17
    cp 38
    ret nc
    ld a,(pickup_kind)
    or a
    jr nz,collect_repair
    ld hl,weapon_level
    ld a,(hl)
    cp 2
    jr nc,pickup_bonus
    inc (hl)
    jr pickup_bonus
collect_repair:
    ld hl,lives
    ld a,(hl)
    cp 3
    jr nc,pickup_bonus
    inc (hl)
pickup_bonus:
    ld a,200
    call award
    ld a,24
    ld (reward_timer),a
pickup_remove:
    ld a,255
    ld (pickup_y),a
    ret
reward_sound:
    ld a,(reward_timer)
    or a
    ret z
    dec a
    ld (reward_timer),a
    jr z,reward_silence
    srl a
    add a,$80
    out (psg),a
    ld a,5
    out (psg),a
    ld a,$94
    out (psg),a
    ret
reward_silence:
    ld a,$9f
    out (psg),a
    ret

; Creación de la tabla SAT en RAM. Cada metasprite usa tiles consecutivos.
clear_sat:
    ld hl,sat_buffer
    ld b,64
    ld a,208
sat_clear_loop:
    ld (hl),a
    inc hl
    djnz sat_clear_loop
    xor a
    ld (sprite_count),a
    ret
build_sprites:
    call clear_sat
    ; Caza y balas hostiles tienen prioridad sobre efectos y fuego propio.
    ld a,(player_explosion)
    or a
    jr nz,player_hidden
    ld a,(invulnerable)
    and 4
    jr nz,player_hidden
    ld a,(player_y)
    ld d,a
    ld a,(player_x)
    ld e,a
    ld a,(keys)
    bit 2,a
    ld hl,SPR_PLAYER_LEFT0
    jr nz,player_pose
    bit 3,a
    ld hl,SPR_PLAYER_RIGHT0
    jr nz,player_pose
    ld hl,SPR_PLAYER0
player_pose:
    ld a,l
player_flame:
    ld b,3
    ld c,3
    call meta_sprite
player_hidden:
    ld ix,enemy_shots
    ld b,MAX_SHELL
build_shells:
    ld a,(ix+0)
    cp 255                   ; Las ranuras libres no cuestan nada.
    jr z,shell_sprite_next
    ld d,a
    ld e,(ix+1)
    ld a,SPR_SHELL
    call add_sprite          ; Conserva BC.
shell_sprite_next:
    ld de,10
    add ix,de
    djnz build_shells
    ld ix,player_shots
    ld b,12
build_bullets:
    ld a,(ix+0)
    cp 255
    jr z,bullet_sprite_next
    ld d,a
    ld e,(ix+1)
    ld a,(weapon_level)
    add a,SPR_BULLET
    call add_sprite
bullet_sprite_next:
    inc ix
    inc ix
    djnz build_bullets
    ld ix,enemies
    ld b,MAX_ACT
build_actors:
    push bc
    ld d,(ix+0)
    ld e,(ix+1)
    ld a,(ix+7)
    cp PAT_AMBUSH
    jr nz,actor_visible
    ld a,(ix+4)
    cp 50
    jr nc,actor_visible
    and 4                    ; Aviso: parpadea en el borde inferior.
    jr nz,actor_skip
actor_visible:
    ld a,(ix+2)
    add a,a
    add a,a
    add a,a
    ld l,a
    ld h,0
    ld bc,kind_info
    add hl,bc
    ld c,(hl)
    inc hl
    ld a,(ix+4)
    and 8
    ld a,c
    jr z,actor_frame_ready
    add a,(hl)
actor_frame_ready:
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)
    call meta_sprite
actor_skip:
    ld de,8
    add ix,de
    pop bc
    djnz build_actors
    ld a,(pickup_y)
    ld d,a
    ld a,(pickup_x)
    ld e,a
    ld a,(pickup_kind)
    or a
    ld a,SPR_POWER0
    jr z,pickup_sprite
    ld a,SPR_REPAIR0
pickup_sprite:
    ld l,a
    ld a,(game_ticks)
    and 8
    ld a,l
    jr z,pickup_animation
    add a,4
pickup_animation:
    ld b,2
    ld c,2
    call meta_sprite
    ld a,(explosion_timer)
    or a
    jr z,blasts_draw
    cp 7
    ld a,SPR_EXPLOSION2
    jr c,explosion_tile
    ld a,SPR_EXPLOSION0
explosion_tile:
    ld l,a
    ld a,(explosion_y)
    ld d,a
    ld a,(explosion_x)
    ld e,a
    ld a,l
    ld b,2
    ld c,2
    call meta_sprite
; Reserva de explosiones simultáneas (muerte de los jefes): ocho ranuras Y, X, reloj.
blasts_draw:
    ld hl,blasts
    ld b,MAX_BLAST
blasts_draw_loop:
    push bc
    push hl
    ld d,(hl)
    inc hl
    ld e,(hl)
    inc hl
    ld a,(hl)
    or a
    jr z,blast_draw_skip
    cp 7
    ld a,SPR_EXPLOSION2
    jr c,blast_tile
    ld a,SPR_EXPLOSION0
blast_tile:
    ld b,2
    ld c,2
    call meta_sprite
blast_draw_skip:
    pop hl
    pop bc
    inc hl
    inc hl
    inc hl
    djnz blasts_draw_loop
    ret
blast_tick:
    ld hl,blasts+2
    ld b,MAX_BLAST
blast_tick_loop:
    ld a,(hl)
    or a
    jr z,blast_tick_next
    dec (hl)
blast_tick_next:
    inc hl
    inc hl
    inc hl
    djnz blast_tick_loop
    ret
; D = Y, E = X. Usa la primera ranura libre o, si no hay, una según el reloj.
blast_spawn:
    ld hl,blasts
    ld b,MAX_BLAST
blast_find:
    inc hl
    inc hl
    ld a,(hl)
    or a
    jr z,blast_found
    inc hl
    djnz blast_find
    ld a,(game_ticks)
    and 7
    ld c,a
    add a,a
    add a,c
    ld c,a
    ld b,0
    ld hl,blasts+2
    add hl,bc
blast_found:
    ld (hl),18
    dec hl
    ld (hl),e
    dec hl
    ld (hl),d
    ret
blast_sound:
    ld a,$e7
    out (psg),a
    ld a,$f3
    out (psg),a
    ld a,12
    ld (noise_timer),a
    ret
; Una explosión en un punto aleatorio del casco (X 36-135, Y 14-93).
sink_blast:
    call random_x
    ld b,a
    srl a
    ld c,a
    ld a,b
    srl a
    srl a
    srl a
    add a,c
    add a,36
    ld e,a
    call random_x
    srl a
    add a,14
    ld d,a
    jp blast_spawn
; A tile inicial, B filas, C columnas, D/E posición.
meta_sprite:
    ld (meta_tile),a
    ld a,c
    ld (meta_width),a
    ld a,d
    cp 185
    ret nc
meta_row:
    push bc
    push de
    ld a,(meta_width)
    ld c,a
meta_column:
    ld a,(meta_tile)
    call add_sprite
    ld hl,meta_tile
    inc (hl)
    ld a,e
    add a,8
    ld e,a
    dec c
    jr nz,meta_column
    pop de
    pop bc
    ld a,d
    add a,8
    ld d,a
    djnz meta_row
    ret
add_sprite:
    push bc
    push hl
    ld c,a
    ld l,a
    ld h,sprite_visible/256
    ld a,(hl)
    or a
    jr z,sprite_done
    ld a,d
    cp 192
    jr nc,sprite_done
    ld a,e
    cp 192
    jr nc,sprite_done
    ld a,(sprite_count)
    cp 64
    jr nc,sprite_done
    ld l,a
    ld h,sat_buffer/256
    ld a,d
    dec a
    ld (hl),a
    ld a,l
    add a,a
    add a,128
    ld l,a
    ld (hl),e
    inc l
    ld (hl),c
    ld hl,sprite_count
    inc (hl)
sprite_done:
    pop hl
    pop bc
    ret

publish_turret:
    ld a,(boss_state)
    or a
    jp nz,publish_boss_turret
    ; Las torretas forman parte del tilemap y no consumen sprites por línea.
    ld a,(turret_y)
    cp 176
    ret nc
    ld a,(turret_tile)
    sub SPR_TURRET0
    add a,a                 ; Ocho bytes por orientación.
    ld e,a
    ld a,(turret_hp)
    or a
    jr nz,turret_live_tiles
    ld e,64
turret_live_tiles:
    ld d,0
    ld hl,turret_tiles
    add hl,de
    push hl
    ld a,(turret_last)
    or a
    ld hl,$3800+7*64+7*2
    jr z,turret_vram_address
    ld hl,$3800+4*64+20*2
turret_vram_address:
    push hl
    call vram_address
    pop de
    pop hl
    ld b,4
    ld c,vdp_data
    otir
    push hl
    ex de,hl
    ld bc,64
    add hl,bc
    call vram_address
    pop hl
    ld b,4
    ld c,vdp_data
    otir
    ret

update_hud:
    xor a
    ld (hud_dirty),a
    ld hl,(score)
    ld de,10000
    call digit_divide
    ld de,1000
    call digit_divide
    ld de,100
    call digit_divide
    ld de,10
    call digit_divide
    ld a,l
    ld (digits+4),a
    ld hl,$3800+8*64+25*2
    call vram_address
    xor a
    ld (digit_part),a
    call hud_digit_row
    ld hl,$3800+9*64+25*2
    call vram_address
    ld a,2
    ld (digit_part),a
    call hud_digit_row
    ld hl,$3800+13*64+25*2
    call vram_address
    ld hl,life_ids
    call hud_life_row
    ld hl,$3800+14*64+25*2
    call vram_address
    ld hl,life_ids+4
    call hud_life_row
    ld hl,$3800+20*64+27*2
    call vram_address
    xor a
    ld (digit_part),a
    call put_digit
    ld a,(stage)
    call put_digit
    ld hl,$3800+21*64+27*2
    call vram_address
    ld a,2
    ld (digit_part),a
    xor a
    call put_digit
    ld a,(stage)
    jp put_digit
hud_digit_row:
    xor a
    call put_digit
    ld hl,digits
    ld b,5
hud_digits:
    push bc
    ld a,(hl)
    inc hl
    push hl
    call put_digit
    pop hl
    pop bc
    djnz hud_digits
    ret
hud_life_row:
    ld a,(lives)
    ld e,a
    ld d,3
hud_lives:
    ld a,e
    or a
    jr z,empty_life
    dec e
    push hl
    ld b,4
    ld c,vdp_data
    otir
    pop hl
    jr life_written
empty_life:
    ; Vida perdida: silueta apagada, ocho bytes más allá de la nave viva.
    push hl
    ld bc,8
    add hl,bc
    ld b,4
    ld c,vdp_data
    otir
    pop hl
life_written:
    dec d
    jr nz,hud_lives
    ret
digit_divide:
    ld b,0
divide_loop:
    or a
    sbc hl,de
    jr c,divide_end
    inc b
    jr divide_loop
divide_end:
    add hl,de
    push hl
    push de
    ld a,e
    cp 16                   ; 10000 = $2710.
    ld hl,digits
    jr z,digit_save
    inc hl
    cp 232                  ; 1000 = $03e8.
    jr z,digit_save
    inc hl
    cp 100
    jr z,digit_save
    inc hl
digit_save:
    ld (hl),b
    pop de
    pop hl
    ret
put_digit:
    add a,a
    add a,a
    ld e,a
    ld a,(digit_part)
    add a,e
    ld e,a
    ld d,0
    ld hl,score_ids
    add hl,de
    ld a,(hl)
    out (vdp_data),a
    inc hl
    ld a,(hl)
    out (vdp_data),a
    ret
transfer_rle:
    push hl
    ex de,hl
    call vram_address
    pop hl
rle_next:
    ld a,(hl)
    inc hl
    or a
    ret z
    ld b,a
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
rle_run:
    ld a,e
    out (vdp_data),a
    ld a,d
    out (vdp_data),a
    djnz rle_run
    jr rle_next
load_ending:
    xor a
    ld (music_mode),a
    ld a,6
    ld (music_theme),a
    call music_reset
    ld a,13
    ld ($ffff),a
    ld hl,$be00
    call load_bg_palette
    ld hl,$8000
    ld de,0
    ld bc,$3800
    call transfer
    ld hl,$b800
    ld de,$3800
    ld bc,1536
    call transfer
    call music_bank
    jp display_on
show_gameover:
    call display_off
    xor a
    ld (end_pending),a
    ld (scroll),a
    ld (pending_row),a
    ld (hud_dirty),a
    out (vdp_control),a
    ld a,$89
    out (vdp_control),a
    call clear_sat
    ld hl,$3f00
    call vram_address
    ld hl,sat_buffer
    ld b,64
    ld c,vdp_data
    otir
    ld hl,gameover_map
    ld a,(state)
    cp 3
    jr nz,end_map_ready
    jp load_ending
end_map_ready:
    ld de,$3800
    call transfer_rle        ; Mapa vacío.
    ld a,4                   ; Desplazamiento de 4 px: centra las 23 columnas del rótulo.
    out (vdp_control),a
    ld a,$88
    out (vdp_control),a
    ld hl,over_palette
    call load_bg_palette
    ld hl,over_tiles
    ld de,0
    ld bc,9*32
    call transfer
    ld hl,over_layout
    ld b,8
over_letter_loop:
    push bc
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)
    inc hl
    push hl
    ex de,hl                 ; HL = trazado de la letra.
    ld d,b
    ld e,c                   ; DE = dirección VRAM.
    ld b,7
    ld c,5
    ld a,1
    call draw_cells
    pop hl
    pop bc
    djnz over_letter_loop
    ld hl,$3800+17*64+4*2    ; Barra decorativa.
    call vram_address
    ld b,23
over_bar:
    ld a,8
    out (vdp_data),a
    xor a
    out (vdp_data),a
    djnz over_bar
    ld hl,(score)            ; Puntuación final en cifras grandes.
    ld de,10000
    call digit_divide
    ld de,1000
    call digit_divide
    ld de,100
    call digit_divide
    ld de,10
    call digit_divide
    ld a,l
    ld (digits+4),a
    ld hl,digits
    ld de,$3800+19*64+6*2
    ld b,5
over_score_loop:
    push bc
    push de
    push hl
    ld a,(hl)
    ld l,a
    ld h,0
    ld c,l
    ld b,h
    add hl,hl
    add hl,hl
    add hl,bc
    ld bc,over_digits
    add hl,bc
    ld b,5
    ld c,3
    ld a,1
    call draw_cells
    pop hl
    inc hl
    pop de
    ld a,e
    add a,8
    ld e,a
    pop bc
    djnz over_score_loop
    ld a,$9f
    out (psg),a
    ld a,$bf
    out (psg),a
    ld a,$df
    out (psg),a
    ld a,$ff
    out (psg),a
    jp display_on
; Dibuja un trazado de celdas: HL = filas de bits (MSB primero), B = filas, C = ancho,
; DE = dirección VRAM de la primera fila, A = tile de la primera fila (+1 por fila).
draw_cells:
    ld (cell_tile),a
    ld a,c
    ld (cell_width),a
cell_row:
    push bc
    push hl
    push de
    ex de,hl
    call vram_address
    pop de
    pop hl
    ld a,(hl)
    inc hl
    push hl
    ld h,a
    ld a,(cell_width)
    ld b,a
cell_col:
    xor a
    sla h
    jr nc,cell_blank
    ld a,(cell_tile)
cell_blank:
    out (vdp_data),a
    xor a
    out (vdp_data),a
    djnz cell_col
    pop hl
    ld a,e
    add a,64
    ld e,a
    jr nc,cell_next
    inc d
cell_next:
    ld a,(cell_tile)
    inc a
    ld (cell_tile),a
    pop bc
    djnz cell_row
    ret
over_logic:
    ld hl,(end_timer)
    ld a,h
    or l
    jr z,over_wait
    dec hl
    ld (end_timer),hl
    jp frame_loop
over_wait:
    ld a,(keys)
    and $10
    jr nz,over_press
    ld a,1
    ld (armed),a
    jp frame_loop
over_press:
    ld a,(armed)
    or a
    jp z,frame_loop
    di
    call load_title
    ei
    jp frame_loop
; Final de la primera fase, tras dos vueltas del tramo de convoy.
; El casco y cuatro montajes viven en el tilemap. Sólo los proyectiles usan SAT.
check_boss_start:
    ld a,(wave_index)
    cp WAVE_COUNT
    ret c
    ld hl,enemies
    ld de,8
    ld b,MAX_ACT
boss_wait_actors:
    ld a,(hl)
    cp 255
    ret nz
    add hl,de
    djnz boss_wait_actors
    ld hl,boss_respite
    inc (hl)
    ld a,(hl)
    cp 1
    call z,clear_projectiles
    ld a,(boss_respite)
    cp 120
    ret c
    ld a,(stage)
    dec a
    ld e,a
    add a,a
    add a,a
    add a,e
    ld e,a
    ld d,0
    ld hl,boss_target_data
    add hl,de
    ld de,boss_x
    ld bc,5
    ldir
    ld a,4                  ; Preparar aviso y despejar el mar.
    ld (boss_state),a
    xor a
    ld (boss_row),a
    ld (scroll),a
    ld (pending_row),a
    ld (reward_timer),a
    ld (noise_timer),a
    ld (explosion_timer),a
    ld a,20
    ld (boss_fire_timer),a
    ld a,(stage)             ; Resistencia por módulo: 32, 40, 48, 56 y 64.
    add a,a
    add a,a
    add a,a
    add a,24
    ld (boss_hp),a
    ld (boss_hp+1),a
    ld (boss_hp+2),a
    ld (boss_hp+3),a
    ld a,255
    ld (turret_y),a
    ld (pickup_y),a
    ld hl,enemies
    ld de,8
    ld b,MAX_ACT
boss_clear_actors:
    ld (hl),255
    add hl,de
    djnz boss_clear_actors
    jp clear_projectiles
publish_boss_row:
    ld a,(warning_dirty)
    or a
    jp nz,publish_warning
    ld a,(boss_state)
    cp 4
    jr z,transition_patterns
    cp 6
    jp z,load_boss_patterns
    cp 1
    ret nz
    ld a,(boss_row)
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,de
    push hl
    ld hl,boss_scene_pointers
    call stage_pointer
    ex de,hl
    pop hl
    add hl,de
    push hl
    ld a,(boss_row)
    call row_address
    pop hl
    ld b,48
    ld c,vdp_data
    otir
    ld a,(boss_row)
    inc a
    cp 28
    jr c,scene_row_ready
    xor a
scene_row_ready:
    ld (boss_row),a
    or a
    ret nz
    ld a,48
    ld (boss_timer),a
    ld a,7                  ; Casco completo: descenso suave de 48 píxeles.
    ld (boss_state),a
    ret
row_address:
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    ld de,$3800
    add hl,de
    jp vram_address
load_boss_patterns:
    ; 256 bytes por VBlank: los 320 patrones quedan listos en cuarenta cuadros.
    call boss_bank
    ld a,(boss_row)
    ld h,a
    ld l,0
    push hl
    call vram_address
    pop hl
    ld de,$8000
    add hl,de
    ld b,0
    ld c,vdp_data
    otir
    call music_bank
    ld hl,boss_row
    inc (hl)
    ld a,(hl)
    cp 40
    ret nz
    jp transition_scene
transition_patterns:
    ld a,(boss_row)
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl
    push hl
    ld de,$2000
    add hl,de
    call vram_address
    pop hl
    ld a,(boss_state)
    cp 4
    ld de,warning_patterns
    jr z,transition_source
    call stage_bank
    ld de,bg_patterns+8192
transition_source:
    add hl,de
    ld b,64
    ld c,vdp_data
    otir
    call music_bank
    ld a,(boss_state)
    cp 4
    jr nz,transition_increment
    ld a,(boss_row)
    cp 28
    call c,clear_sea_row
transition_increment:
    ld hl,boss_row
    inc (hl)
    ld a,(hl)
    cp 32
    ret nz
    ld a,(boss_state)
    cp 4
    jr nz,transition_scene
    ld a,5
    ld (boss_state),a
    ld a,(video_hz)
    add a,a
    ld (warning_timer),a
    ld a,1
    ld (warning_visible),a
    ld (warning_dirty),a
    ret
transition_scene:
    ld a,1
    ld (boss_state),a
    xor a
    ld (boss_row),a
    ld (scroll),a
    ret
clear_sea_row:
    call row_address
    ld b,24
    xor a
sea_words:
    out (vdp_data),a
    out (vdp_data),a
    djnz sea_words
    ret
publish_warning:
    xor a
    ld (warning_dirty),a
    ld hl,warning_map
    ld de,$3800+10*64+4*2
    ld b,4
warning_row:
    push bc
    push hl
    ex de,hl
    call vram_address
    ex de,hl
    pop hl
    push de
    ld a,(warning_visible)
    or a
    jr z,warning_blank
    ld b,32
    ld c,vdp_data
    otir
    jr warning_row_done
warning_blank:
    ld b,16
    xor a
warning_clear:
    out (vdp_data),a
    out (vdp_data),a
    djnz warning_clear
warning_row_done:
    pop de
    ld a,e
    add a,64
    ld e,a
    jr nc,warning_no_carry
    inc d
warning_no_carry:
    pop bc
    djnz warning_row
    ret
warning_logic:
    ld hl,warning_timer
    dec (hl)
    jr z,warning_finished
    ld a,(hl)
    and 15
    ret nz
    ld a,(warning_visible)
    xor 1
    ld (warning_visible),a
    ld a,1
    ld (warning_dirty),a
    ret
warning_finished:
    xor a
    ld (warning_visible),a
    ld (boss_row),a
    ld a,1
    ld (warning_dirty),a
    ld (music_mode),a
    call music_reset
    ld a,6
    ld (boss_state),a
    ret
boss_approach:
    ld hl,boss_timer
    dec (hl)
    ret nz
    ld a,2
    ld (boss_state),a
    ld a,1                   ; Sin esto se pintaba una marca de «montaje destruido» en la columna 0.
    ld (turret_hp),a
    ret
boss_logic:
    ld a,(boss_state)
    cp 5
    jp z,warning_logic
    cp 7
    jp z,boss_approach
    cp 4
    ret nc
    cp 1
    ret z
    cp 3
    jp z,boss_sinking
    ld a,(game_ticks)
    and 3
    ld (boss_selected),a
    ld e,a
    ld d,0
    ld hl,boss_x
    add hl,de
    ld a,(hl)
    ld (turret_x),a
    ld hl,boss_hp
    add hl,de
    ld a,(hl)
    ld (turret_hp),a
    ld a,(boss_target_y)
    ld (turret_y),a
    call aim_turret
    ; Una boca cada 20 cuadros, repartida entre los cuatro montajes.
    ld hl,boss_fire_timer
    dec (hl)
    ret nz
    ld a,(boss_hp)           ; Suma de mitades: nunca desborda un byte.
    srl a
    ld b,a
    ld a,(boss_hp+1)
    srl a
    add a,b
    ld b,a
    ld a,(boss_hp+2)
    srl a
    add a,b
    ld b,a
    ld a,(boss_hp+3)
    srl a
    add a,b
    cp 48                    ; Con menos de unos 96 puntos de casco restantes, más cadencia.
    ld (hl),20
    jr nc,boss_rate_ready
    ld (hl),12
boss_rate_ready:
    ld a,(boss_fire_index)
    inc a
    and 3
    ld (boss_fire_index),a
    ld e,a
    ld d,0
    ld hl,boss_hp
    add hl,de
    ld a,(hl)
    or a
    ret z
    ld hl,boss_x
    add hl,de
    ld a,(hl)
    add a,4
    ld e,a
    ld a,(boss_target_y)
    add a,8
    ld d,a
    ld a,(game_ticks)
    rrca
    rrca
    rrca
    rrca
    rrca
    and 3
    ld b,a
    push bc
    push de
    call boss_spiral         ; Dos brazos de espiral lenta en cada ráfaga.
    pop de
    pop bc
    ld a,(stage)
    add a,b
    and 3
    jp z,launch_aimed
    cp 3
    jr z,boss_ring           ; Anillo radial en lugar del hueco de antes.
    cp 2
    jr z,boss_sweep
    push de
    ld bc,$b820
    call launch_target
    pop de
    push de
    ld bc,$b860
    call launch_target
    pop de
    ld bc,$b8a0
    jp launch_target
; Danmaku de jefe. DE = origen (D = Y, E = X).
boss_spiral:
    ld a,(boss_spin)
    add a,3
    ld (boss_spin),a
    and 15
    push de
    push ix
    call launch_dir
    pop ix
    pop de
    ld a,(boss_spin)
    add a,8
    and 15
    push ix
    call launch_dir
    pop ix
    ret
boss_ring:
    ld a,(boss_spin)
    and 1
    ld c,a                   ; Dirección inicial alternada: red de 16 rumbos.
    ld b,8
boss_ring_loop:
    push bc
    push de
    push ix
    ld a,c
    call launch_dir
    pop ix
    pop de
    pop bc
    inc c
    inc c
    djnz boss_ring_loop
    ret
boss_sweep:
    ld a,(boss_fire_index)
    add a,a
    add a,a
    add a,a
    add a,a
    add a,a
    add a,32
    ld c,a
    ld b,184
    jp launch_target
boss_sinking:
    ld a,(game_ticks)
    and 3
    ld e,a
    ld d,0
    ld hl,boss_x
    add hl,de
    ld a,(hl)
    ld (turret_x),a
    xor a
    ld (turret_hp),a
    ld hl,boss_timer
    dec (hl)
    jr z,boss_complete
    ld a,(hl)
    and 3
    call z,blast_sound
    ld a,(boss_timer)
    cp 12
    jr nc,sink_normal
    call sink_blast          ; Remate: tres explosiones por cuadro.
    call sink_blast
sink_normal:
    jp sink_blast            ; Una o más explosiones nuevas en cada cuadro.
boss_complete:
    ld a,(stage)
    cp 5
    jr z,final_complete
    ; Cambio de escenario con pantalla apagada: nunca escribir patrones en activo.
    di
    ld a,(lives)
    ld (stage_saved_lives),a
    ld hl,(score)
    ld (stage_saved_score),hl
    ld a,(stage)
    inc a
    ld (stage),a
    call start_stage
    ld a,(stage_saved_lives)
    ld (lives),a
    ld hl,(stage_saved_score)
    ld (score),hl
    ld a,(video_hz)
    add a,a
    ld (invulnerable),a
    ld a,1
    ld (hud_dirty),a
    ei
    ret
final_complete:
    ld a,3
    ld (state),a
    ld a,1
    ld (end_pending),a
    ld hl,180
    ld (end_timer),hl
    xor a
    ld (armed),a
    ret
publish_boss_turret:
    ld a,(boss_state)
    cp 2
    ret nz
    ld a,(turret_hp)
    or a
    ret nz
    ld a,(boss_target_y)
    and $f8
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    ld a,(turret_x)
    and $f8
    srl a
    srl a
    ld e,a
    ld d,0
    add hl,de
    ld de,$3800
    add hl,de
    call vram_address
    ld a,63
    out (vdp_data),a
    ld a,1
    out (vdp_data),a
    ret
shot_boss:
    ld a,(boss_state)
    cp 2
    jp nz,shot_next
    ld iy,boss_hp
    ld hl,boss_x
    ld b,4
boss_hit_loop:
    ld a,(iy+0)
    or a
    jr z,boss_hit_next
    ld e,(hl)
    ld a,(boss_target_y)
    ld d,a
    call shot_hits
    jr nc,boss_hit_next
    dec (iy+0)
    jp nz,shot_remove
    ld a,e
    ld (explosion_x),a
    ld a,(boss_target_y)
    ld (explosion_y),a
    ld a,200
    call award
    call explosion
    ld hl,boss_hp
    ld b,4
    xor a
boss_sum_hp:
    or (hl)
    inc hl
    djnz boss_sum_hp
    jp nz,shot_remove
    ld a,3
    ld (boss_state),a
    ld a,150                 ; Dos segundos y medio de explosiones en cadena.
    ld (boss_timer),a
    call clear_projectiles
    jp shot_remove
boss_hit_next:
    inc hl
    inc iy
    djnz boss_hit_loop
    ; La coraza detiene los proyectiles que no alcanzan un montaje.
    ld a,(boss_target_y)
    ld b,a
    ld a,(ix+0)
    cp b
    jp nc,shot_next
    ld a,(ix+1)
    cp 24
    jp c,shot_next
    cp 168
    jp nc,shot_next
    jp shot_remove



; Marea fría: tres voces PSG, 128 semicorcheas, 6/7 cuadros por paso.
; El ruido de efectos tiene prioridad sobre la percusión.
music_reset:
    push af
    push bc
    push de
    push hl
    xor a
    ld (music_step),a
    ld (music_wait),a
    ld (music_drum),a
    ld a,(music_mode)
    or a
    jr nz,music_reset_boss
    ld a,(music_theme)
    ld c,a
    ld b,0
    ld hl,theme_tempo
    add hl,bc
    ld a,(hl)
    ld (music_base),a
    ld hl,theme_table
    jr music_reset_pick
music_reset_boss:
    ld a,5
    ld (music_base),a
    ld a,(stage)
    dec a
    ld c,a
    ld b,0
    ld hl,boss_table
music_reset_pick:
    add hl,bc
    add hl,bc
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld (music_ptr),de
    pop hl
    pop de
    pop bc
    pop af
    ret
music_tick:
    ld a,(boss_state)
    cp 5
    jp z,alarm_tick
    ld a,(noise_timer)
    or a
    jr z,music_noise_free
    dec a
    ld (noise_timer),a
    jr nz,music_clock
music_noise_free:
    ld a,(music_drum)
    or a
    jr z,music_noise_off
    dec a
    ld (music_drum),a
    jr nz,music_clock
music_noise_off:
    ld a,$ff
    out (psg),a
music_clock:
    ld a,(music_wait)
    or a
    jr z,music_next
    dec a
    ld (music_wait),a
    jp music_envelope
music_next:
    ld a,(music_step)
    ld l,a
    ld h,0
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,hl
    add hl,de               ; Diez bytes por paso.
    ld de,(music_ptr)
    add hl,de
    ld a,(reward_timer)
    or a
    ld b,6
    jr z,music_notes_ready
    inc hl
    inc hl
    ld b,4                  ; La recogida toma prestada sólo la voz del bajo.
music_notes_ready:
    ld c,psg
    otir                    ; Tres frecuencias, latch y parte alta.
    ld de,music_volumes
    ld b,3
music_copy_volumes:
    ld a,(hl)
    ld (de),a
    inc hl
    inc de
    djnz music_copy_volumes
    ld a,(noise_timer)
    or a
    jr nz,music_advance
    ld a,(hl)
    or a
    jr z,music_advance
    cp 2
    ld d,$e6
    ld e,$f9
    jr c,music_drum_write
    ld d,$e4
    ld e,$fc
    jr z,music_drum_write
    ld d,$e5
    ld e,$fa
music_drum_write:
    ld a,d
    out (psg),a
    ld a,e
    out (psg),a
    ld a,2
    ld (music_drum),a
music_advance:
    ld a,(music_step)
    inc a
    ld b,a
    ld a,(music_mode)
    or a
    ld a,b
    jr z,music_normal_mask
    and 63
    jr music_step_ready
music_normal_mask:
    and 127
music_step_ready:
    ld (music_step),a
    and 1
    ld b,a
    ld a,(music_mode)
    or a
    ld a,b
    jr z,music_tempo_swing
    xor a                   ; El jefe va sin balanceo.
music_tempo_swing:
    ld hl,music_base
    add a,(hl)              ; Duración del tema (+1 cuadro en pasos impares).
music_tempo_ready:
    ld (music_wait),a
music_envelope:
    ld a,(music_wait)
    ld b,a
    ld a,(music_base)
    inc a
    sub b
    srl a
    ld b,a
    ld a,(reward_timer)
    or a
    jr nz,music_lead_volume
    ld a,(music_volumes)
    add a,b
    cp 15
    jr c,music_bass_volume
    ld a,15
music_bass_volume:
    or $90
    out (psg),a
music_lead_volume:
    ld a,(music_volumes+1)
    add a,b
    cp 15
    jr c,music_lead_out
    ld a,15
music_lead_out:
    or $b0
    out (psg),a
    ld a,(music_volumes+2)
    or $d0
    out (psg),a
    ret

alarm_tick:
    ld a,(warning_timer)
    and 16
    ld d,$88
    ld e,$0c
    jr z,alarm_pitch
    ld d,$86
    ld e,$09
alarm_pitch:
    ld a,d
    out (psg),a
    ld a,e
    out (psg),a
    ld a,$95
    out (psg),a
    ld a,$bf
    out (psg),a
    ld a,$df
    out (psg),a
    ld a,$ff
    out (psg),a
    ret

; Mapper: el código reside siempre en los bancos 0/1. Audio/título en 2.
; Cada transferencia temporal restaura el banco de música antes de retornar.
stage_bank:
    ld a,(stage)
    or a
    jr nz,stage_bank_valid
    inc a
stage_bank_valid:
    add a,2
    ld ($ffff),a
    ret
boss_bank:
    ld a,(stage)
    add a,7
    ld ($ffff),a
    ret
music_bank:
    ld a,2
    ld ($ffff),a
    ret
stage_pointer:
    ld a,(stage)
    dec a
    add a,a
    ld e,a
    ld d,0
    add hl,de
    ld e,(hl)
    inc hl
    ld d,(hl)
    ex de,hl
    ret

registers:
    db $84,$80,$ff,$ff,$ff,$ff,$04,0,0,0,$ff

; Datos del cartucho.
    ALIGN 256
sprite_visible: incbin "../assets/sprite_visible.bin"
bg_patterns equ $8000
sprite_patterns: incbin "../assets/sprites.bin"
world_map equ $a800
hud_map: incbin "../assets/hud.bin"
title_map: incbin "../assets/title.bin"
gameover_map: incbin "../assets/gameover_rle.bin"
    INCLUDE "gameover.inc"
palettes: incbin "../assets/palette.bin"
turret_tiles: incbin "../assets/turret_tiles.bin"
font_ids: incbin "../assets/font_ids.bin"
score_ids: incbin "../assets/score_ids.bin"
life_ids: incbin "../assets/life_ids.bin"
boss_scene_pointers: dw boss_scene1,boss_scene2,boss_scene3,boss_scene4,boss_scene5
boss_target_data: incbin "../assets/boss_targets.bin"
boss_scene1: incbin "../assets/boss_scene1.bin"
boss_scene2: incbin "../assets/boss_scene2.bin"
boss_scene3: incbin "../assets/boss_scene3.bin"
boss_scene4: incbin "../assets/boss_scene4.bin"
boss_scene5: incbin "../assets/boss_scene5.bin"
phase_palettes:
    incbin "../assets/palette1.bin"
    incbin "../assets/palette2.bin"
    incbin "../assets/palette3.bin"
    incbin "../assets/palette4.bin"
    incbin "../assets/palette5.bin"
victory_map: incbin "../assets/victory_rle.bin"
warning_patterns: incbin "../assets/warning_patterns.bin"
warning_map: incbin "../assets/warning_map.bin"
; Temas musicales (siempre visibles): título, cinco fases y final.
theme_table:
    dw theme0,theme1,theme2,theme3,theme4,theme5,theme6
theme_tempo:
    db 5,5,5,5,6,4,6            ; Cuadros base por paso (fase 4 lenta, fase 5 rápida).
boss_table:
    dw boss1,boss2,boss3,boss4,boss5
theme0: incbin "../assets/theme0.bin"
theme1: incbin "../assets/theme1.bin"
theme2: incbin "../assets/theme2.bin"
theme3: incbin "../assets/theme3.bin"
theme4: incbin "../assets/theme4.bin"
    ASSERT $ <= $7ff0
    defs $7ff0-$,$ff
    db "TMR SEGA",0,0
    dw 0                    ; build.py escribe el checksum del cartucho.
    db $26,$20,0,$40
    ; Banco 2 visible en $8000: gráficos de título independientes.
title_patterns: incbin "../assets/title_patterns.bin"
title_palette: incbin "../assets/title_palette.bin"
theme5: incbin "../assets/theme5.bin"
theme6: incbin "../assets/theme6.bin"
boss1: incbin "../assets/boss1.bin"
boss2: incbin "../assets/boss2.bin"
boss3: incbin "../assets/boss3.bin"
boss4: incbin "../assets/boss4.bin"
boss5: incbin "../assets/boss5.bin"
    ASSERT $ <= $c000
    defs $c000-$,$ff
    incbin "../assets/background.bin"
    incbin "../assets/world.bin"
    defs $10000-$,$ff
    SAVEBIN "../build/base.bin",0,$10000

; RAM de trabajo. Bloque SAT alineado y pila con margen.
    ORG $c000
sat_buffer: defs 256
irq_tick: db 0
keys: db 0
state: db 0
armed: db 0
sprite_count: db 0
digits: defs 5
digit_part: db 0
meta_width: db 0
meta_tile: db 0
stage: db 0
stage_saved_lives: db 0
stage_saved_score: dw 0
video_hz: db 0
music_mode: db 0
music_step: db 0
music_wait: db 0
music_drum: db 0
music_volumes: defs 3
music_theme: db 0
music_base: db 5
music_ptr: dw 0
cell_tile: db 0
cell_width: db 0
rng: db 77
; Fuera del bloque borrado al empezar fase: el truco dura toda la partida.
cheat_enabled: db 0
cheat_step: db 0
title_previous_keys: db 0
game_start:
scroll: db 0
world_row: db 0
pending_row: db 0
hud_dirty: db 0
game_ticks: dw 0
distance: dw 0
player_x: db 0
player_y: db 0
fire_cooldown: db 0
invulnerable: db 0
player_explosion: db 0
respawn_timer: db 0
lives: db 0
score: dw 0
noise_timer: db 0
wave_timer: db 0
wave_index: db 0
weapon_level: db 0
kills: db 0
pickups_dropped: db 0
pickup_y: db 0
pickup_x: db 0
pickup_kind: db 0
reward_timer: db 0
boss_respite: db 0
boss_state: db 0
boss_row: db 0
boss_selected: db 0
boss_x: defs 4
boss_target_y: db 0
boss_hp: defs 4
boss_timer: db 0
boss_fire_timer: db 0
boss_fire_index: db 0
boss_spin: db 0
warning_timer: db 0
warning_visible: db 0
warning_dirty: db 0
bonus_left: db 0
bonus_escaped: db 0
enemies: defs MAX_ACT*8
turret_x: db 0
turret_y: db 0
turret_hp: db 0
turret_last: db 0
turret_tile: db 0
turret_cooldown: db 0
explosion_x: db 0
explosion_y: db 0
explosion_timer: db 0
blasts: defs MAX_BLAST*3
end_pending: db 0
end_timer: dw 0
player_shots: defs 24
aim_x: db 0
aim_y: db 0
enemy_shots: defs MAX_SHELL*10
game_end:
