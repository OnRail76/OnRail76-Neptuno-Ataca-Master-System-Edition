"""Añade observación de VRAM al core fijado; no cambia su emulación."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'source/vdp.c';s=p.read_text()
if 'unsigned neptuno_video_stats[4]' not in s:
 old='void vdp_write(int32_t offset, uint8_t data)\n{'
 assert s.count(old)==1
 new='''unsigned neptuno_video_stats[4] = {0,0,0,0};
void vdp_write(int32_t offset, uint8_t data)
{
    if (!(offset & 1)) {
        ++neptuno_video_stats[0];
        if ((vdp.reg[1] & 0x40) && vdp.line < vdp.height)
            ++neptuno_video_stats[1];
        if ((vdp.reg[1] & 0x40)) {
            neptuno_video_stats[2] = vdp.line;
            if (vdp.line > neptuno_video_stats[3])
                neptuno_video_stats[3] = vdp.line;
        }
    }'''
 p.write_text(s.replace(old,new))
p=root/'source/ports/libretro/smsplus_libretro.c';s=p.read_text()
if 'extern unsigned neptuno_video_stats[4]' not in s:
 old='void *retro_get_memory_data(unsigned type)\n{\n   switch (type)\n   {'
 assert s.count(old)==1
 new='''extern unsigned neptuno_video_stats[4];
void *retro_get_memory_data(unsigned type)
{
   switch (type)
   {
      case 99: return neptuno_video_stats;
      case 98: return vdp.vram;
      case 97: return vdp.reg;'''
 p.write_text(s.replace(old,new))
print('Instrumentación aplicada al core de comprobación.')
