"""Compone las poses de Cal (la mascota de ScanCal) a partir de las capas de su rig, sin redibujarlo.

Uso: python generators/cal_poses.py <scancal-app>/assets/mascot generators/hd/cal/poses

Lee source/classic/v2/{cal-base,cal-left-arm,cal-right-arm}.png y la geometría de manifest.v2.json
(pivotes de los brazos, ojos y luz de estado); gira los brazos y pinta ojos y luz como hace la app.
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter

LIGHT = {"cyan": (86, 226, 221), "green": (70, 220, 120), "amber": (255, 186, 60), "red": (240, 64, 56)}
EYE = (254, 254, 254)

# pose: (giro brazo izq., giro brazo der., ojos, luz). Grados antihorarios: izq. < 0 y der. > 0 levantan el brazo.
# Con los dos brazos abiertos entre ~35° y ~145° la pose pasa de ~975 px de ancho y build_hd.py la encoge.
POSES = {
    "idle":    (0, 0, "open", "cyan"),
    "working": (10, -10, "focus", "cyan"),
    "review":  (0, 0, "happy", "green"),
    "wave":    (0, 120, "happy", "cyan"),
    "failed":  (-28, 28, "x", "red"),
    "waiting": (0, 0, "up", "amber"),
    "jump":    (-150, 150, "happy", "cyan"),
    "walk":    (-14, 8, "right", "cyan"),
}


def eyes(size, g, kind):
    L = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    w, h = g["width"], g["height"]
    for c in (g["leftCenter"], g["rightCenter"]):
        x, y = c["x"], c["y"]
        if kind == "open":
            d.ellipse((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=EYE)
        elif kind == "up":
            x, y = x + 14, y - 16
            d.ellipse((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=EYE)
        elif kind == "right":
            x += 18
            d.ellipse((x - w / 2, y - h / 2, x + w / 2, y + h / 2), fill=EYE)
        elif kind == "focus":  # entornados, mirando abajo
            d.ellipse((x - w / 2, y - 4, x + w / 2, y + h / 2 + 6), fill=EYE)
        elif kind == "happy":  # ^ ^
            d.arc((x - w * 0.7, y - h * 0.35, x + w * 0.7, y + h * 0.75), 200, 340, fill=EYE, width=16)
        elif kind == "x":
            r = w * 0.55
            d.line((x - r, y - r, x + r, y + r), fill=EYE, width=16)
            d.line((x - r, y + r, x + r, y - r), fill=EYE, width=16)
    return L


def glow(layer, radius):
    out = layer.filter(ImageFilter.GaussianBlur(radius))
    out.alpha_composite(layer)
    return out


def compose(src, geo, left_rot, right_rot, eye_kind, light):
    base = Image.open(os.path.join(src, "cal-base.png")).convert("RGBA")
    im = Image.new("RGBA", base.size, (0, 0, 0, 0))
    for side, rot in (("left", left_rot), ("right", right_rot)):  # los brazos van detrás del cuerpo
        arm = Image.open(os.path.join(src, f"cal-{side}-arm.png")).convert("RGBA")
        p = geo["armPivots"][side]
        im.alpha_composite(arm.rotate(rot, resample=Image.BICUBIC, center=(p["x"], p["y"])))
    im.alpha_composite(base)
    s = geo["statusLight"]
    L = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(L).rounded_rectangle((s["x"], s["y"], s["x"] + s["width"], s["y"] + s["height"]),
                                        s["height"] // 2, fill=LIGHT[light] + (255,))
    im.alpha_composite(glow(L, 6))
    im.alpha_composite(glow(eyes(base.size, geo["eyes"], eye_kind), 10))
    return im.crop(im.getbbox())


def main(mascot_dir, out_dir):
    geo = json.load(open(os.path.join(mascot_dir, "manifest.v2.json")))["rig"]["geometry"]
    src = os.path.join(mascot_dir, "source", "classic", "v2")
    os.makedirs(out_dir, exist_ok=True)
    for name, spec in POSES.items():
        im = compose(src, geo, *spec)
        assert im.width <= 975, f"{name}: {im.width} px de ancho, build_hd.py la encogería"
        im.save(os.path.join(out_dir, name + ".png"))
        print(name)


if __name__ == "__main__":
    main(*sys.argv[1:3])
