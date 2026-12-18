import sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reportlab.pdfgen import canvas
mod = importlib.import_module(sys.argv[1])
out = sys.argv[2]
names = sys.argv[3:] or list(mod.DIMS)
os.makedirs(out, exist_ok=True)
for n in names:
    fn = getattr(mod, n)
    w, h = mod.DIMS[n]
    p = os.path.join(out, n + ".pdf")
    c = canvas.Canvas(p, pagesize=(w + 20, h + 20))
    c.translate(10, 10)
    c.setStrokeColorRGB(0.8, 0.2, 0.2); c.setLineWidth(0.3); c.rect(0, 0, w, h)
    c.setStrokeColorRGB(0, 0, 0)
    fn(c, w, h)
    c.save()
    os.system('sips -s format png --resampleWidth %d "%s" --out "%s" >/dev/null 2>&1' % (int((w + 20) * 2), p, os.path.join(out, n + ".png")))
print("ok", len(names))
