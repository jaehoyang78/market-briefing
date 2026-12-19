"""icon-512.png 생성(팟캐스트 앱·PWA용). 한 번만 실행."""
from PIL import Image, ImageDraw

S = 512
im = Image.new("RGB", (S, S), "#0f172a")
d = ImageDraw.Draw(im)
d.line([(96, 340), (190, 250), (260, 300), (410, 150)], fill="#60a5fa", width=36, joint="curve")
d.ellipse([384, 124, 436, 176], fill="#f87171")
d.rounded_rectangle([96, 380, 416, 408], radius=14, fill="#334155")
im.save("site/icon-512.png")
