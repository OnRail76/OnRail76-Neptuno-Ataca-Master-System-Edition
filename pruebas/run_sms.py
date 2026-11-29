"""Pruebas de ROM en SMS Plus GX mediante la interfaz libretro."""
import ctypes as C
import os, sys, json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]/"proyecto"
TOOLS=Path(__file__).resolve().parent
lib=C.CDLL(str(TOOLS/"smsplus/smsplus_libretro.so"))
class Game(C.Structure):
    _fields_=[("path",C.c_char_p),("data",C.c_void_p),("size",C.c_size_t),("meta",C.c_char_p)]
class Variable(C.Structure):
    _fields_=[("key",C.c_char_p),("value",C.c_char_p)]
ENV=C.CFUNCTYPE(C.c_bool,C.c_uint,C.c_void_p)
VIDEO=C.CFUNCTYPE(None,C.c_void_p,C.c_uint,C.c_uint,C.c_size_t)
AUDIO=C.CFUNCTYPE(C.c_size_t,C.c_void_p,C.c_size_t)
POLL=C.CFUNCTYPE(None)
INPUT=C.CFUNCTYPE(C.c_int16,C.c_uint,C.c_uint,C.c_uint,C.c_uint)
LOG=C.CFUNCTYPE(None,C.c_int,C.c_char_p)
region=os.environ.get("SMS_REGION","pal").encode()
options={b"smsplus_region":region,b"smsplus_hardware":os.environ.get("SMS_MODEL","master system").encode(),
         b"smsplus_sms_bios":b"disabled",b"smsplus_hide_left_border":b"disabled"}
frame_image=None
buttons=set()
fmt=0
record_sound=False
sound=[]
@LOG
def logger(level,fmt):pass
@ENV
def environment(cmd,data):
    global fmt
    if cmd==27:
        C.cast(data,C.POINTER(C.c_void_p))[0]=C.cast(logger,C.c_void_p);return True
    if cmd==15:
        v=C.cast(data,C.POINTER(Variable)).contents
        if v.key in options:
            v.value=options[v.key];return True
        return False
    if cmd==10:
        fmt=C.cast(data,C.POINTER(C.c_int)).contents.value;return True
    if cmd in (9,31):
        C.cast(data,C.POINTER(C.c_char_p))[0]=str(TOOLS).encode();return True
    if cmd==17:
        C.cast(data,C.POINTER(C.c_bool))[0]=False;return True
    if cmd in (16,11,18,32,37,42):return True
    return False
@VIDEO
def video(data,w,h,pitch):
    global frame_image
    if not data:return
    a=np.frombuffer(C.string_at(data,pitch*h),dtype=np.uint16).reshape(h,pitch//2)[:,:w]
    if fmt==2:
        r=(a>>11)*255//31;g=((a>>5)&63)*255//63;b=(a&31)*255//31
    else:
        r=((a>>10)&31)*255//31;g=((a>>5)&31)*255//31;b=(a&31)*255//31
    frame_image=Image.fromarray(np.stack((r,g,b),axis=-1).astype('uint8'))
@AUDIO
def audio(data,size):
    if record_sound:sound.append(C.string_at(data,size*4))
    return size
@POLL
def poll():pass
@INPUT
def inp(port,device,index,button):
    return int(port==0 and button in buttons)
lib.retro_set_environment(environment)
lib.retro_set_video_refresh(video)
lib.retro_set_audio_sample_batch(audio)
lib.retro_set_input_poll(poll)
lib.retro_set_input_state(inp)
lib.retro_init()
rom=(ROOT/"build/NEPTUNO_ATACA_SMS_V1.0.sms").read_bytes()
assert len(rom)==262144,('ROM incompleta',len(rom))
assert int.from_bytes(rom[0x7ffa:0x7ffc],'little')==((sum(rom[:0x7ff0])+sum(rom[0x8000:]))&65535),'Checksum Sega incorrecto'
manifest=json.loads((ROOT/'build/build_manifest.json').read_text())
assert hashlib.sha256(rom).hexdigest()==manifest['rom_sha256']
assert hashlib.sha256((ROOT/'build/symbols.sym').read_bytes()).hexdigest()==manifest['symbols_sha256']
buf=C.create_string_buffer(rom)
lib.retro_load_game.argtypes=[C.POINTER(Game)]
lib.retro_load_game.restype=C.c_bool
assert lib.retro_load_game(C.byref(Game(b"neptuno.sms",C.cast(buf,C.c_void_p),len(rom),None)))
lib.retro_get_memory_data.argtypes=[C.c_uint]
lib.retro_get_memory_data.restype=C.c_void_p
ram=(C.c_ubyte*8192).from_address(lib.retro_get_memory_data(2))
vram=(C.c_ubyte*16384).from_address(lib.retro_get_memory_data(98))
regs=(C.c_ubyte*16).from_address(lib.retro_get_memory_data(97))
stats=(C.c_uint*4).from_address(lib.retro_get_memory_data(99))
symbols={}
for line in (ROOT/"build/symbols.sym").read_text().splitlines():
    n,v=line.split(": EQU ")
    symbols[n]=int(v,16)
def val(name):return ram[symbols[name]-0xc000]
def word(name):
    i=symbols[name]-0xc000
    return ram[i]+ram[i+1]*256
def setval(name,value):ram[symbols[name]-0xc000]=value
def setword(name,value):
    i=symbols[name]-0xc000
    ram[i]=value&255
    ram[i+1]=value>>8
def step(n=1):
    for _ in range(n):lib.retro_run()
def snap(name):
    frame_image.resize((768,576),Image.Resampling.NEAREST).save(ROOT/"build"/name)
if __name__=="__main__":
    print("Ejecuta validate_v02.py o mechanics_v02.py para verificar esta versión.")
