from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
P=Path(__file__).resolve().parent
keys=['sieve','paddle','broom','rope','trough','rack']
names=['W5-SIEVE  /  Bamboo draining sieve','W5-PADDLE  /  Wooden paddle','W5-BROOM  /  Fiber broom','W5-ROPE  /  Coiled binding rope','W5-TROUGH  /  Hollowed wooden trough','W5-RACK  /  Draining rack']
out=Image.new('RGB',(1280,808),'#181615')
d=ImageDraw.Draw(out)
def font(size):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
d.text((24,16),'WORKSHOP  /  PHASE 5',font=font(26),fill='#f3d6a4')
d.text((26,51),'Actual Blender renders of editable reference models. Not documented Yamanaka artifacts.',font=font(14),fill='#d8c6ac')
for i,key in enumerate(keys):
 x=24+i%3*414;y=83+i//3*349
 d.rounded_rectangle((x,y,x+405,y+333),8,fill='#2b201b',outline='#685446')
 im=Image.open(P/'renders'/f'{key}.png').convert('RGB')
 im.thumbnail((385,290))
 out.paste(im,(x+(405-im.width)//2,y+10))
 d.text((x+11,y+303),names[i],font=font(15),fill='#f5e2bf')
d.text((25,786),'Geometric bottom reference is not evidence of loads or field support.',font=font(14),fill='#c6aa8e')
out.save(P/'contact-sheet.png',optimize=True)
