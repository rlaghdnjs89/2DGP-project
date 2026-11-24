import sys
from PIL import Image
src, dst, prev = sys.argv[1:4]
im = Image.open(src).convert('RGBA')
p = im.load()
RIM = (33, 32, 55, 255)
GLINT = (240, 244, 255, 255)
EYE = (52, 48, 79, 255)
SKIN = (247, 215, 201, 255)
for xy in [(45,38),(46,38),(44,39),(44,40),(47,39),(47,40),(45,41),(46,41),(48,39),(49,39)]:
    p[xy] = RIM
p[45,39] = GLINT
p[46,39] = SKIN
p[45,40] = SKIN
p[46,40] = EYE
im.save(dst)
# previews: head 10x, full 4x, full 2x (game scale)
bgc = (58,52,72,255)
def on_bg(i):
    b = Image.new('RGBA', i.size, bgc); b.alpha_composite(i); return b
head = on_bg(im.crop((32,22,64,52))).resize((320,300), Image.NEAREST)
full4 = on_bg(im).resize((512,512), Image.NEAREST)
full2 = on_bg(im).resize((256,256), Image.NEAREST)
sheet = Image.new('RGBA', (320+512+256+40, 512), bgc)
sheet.alpha_composite(head, (0,0)); sheet.alpha_composite(full4, (340,0)); sheet.alpha_composite(full2, (872,0))
sheet.save(prev)
