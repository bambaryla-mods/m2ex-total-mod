from PIL import Image, ImageDraw
F2 = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/_session_tools'
SS = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/SS6.3/data'
sh = Image.open(SS + '/banners/symbols8.tga').convert('RGBA'); w = sh.width // 2
wolf = sh.crop((0, 0, w, w)).resize((96, 96), Image.LANCZOS)
b = Image.new('RGBA', (128, 128), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
d.ellipse((0, 0, 127, 127), fill=(70, 55, 40, 255)); d.ellipse((6, 6, 121, 121), fill=(25, 20, 18, 255))
b.alpha_composite(wolf, (16, 16)); b.save(F2 + '/prev_menu/rebel_round.png')
