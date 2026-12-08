"""Generate the title mark for Windows and the installation wizard from the bundled art."""

from PIL import Image, ImageDraw, ImageFont
from fetch_content import CACHE, ROOT


def create():
    game = ROOT / "game"
    logo = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    draw = ImageDraw.Draw(logo)
    draw.rounded_rectangle(
        (8, 8, 248, 248), radius=36, fill="#19211b", outline="#5c6455", width=4
    )
    draw.polygon(
        [
            (77, 48),
            (209, 48),
            (200, 77),
            (103, 77),
            (96, 104),
            (178, 104),
            (171, 131),
            (89, 131),
            (70, 206),
            (35, 206),
        ],
        fill="#f1bf70",
    )
    draw.polygon([(98, 166), (158, 140), (151, 166), (90, 195)], fill="#a8b29b")
    logo.save(
        game / "icon.ico",
        sizes=[
            (16, 16),
            (24, 24),
            (32, 32),
            (48, 48),
            (64, 64),
            (128, 128),
            (256, 256),
        ],
    )
    wizard = Image.new("RGBA", (328, 628))
    draw = ImageDraw.Draw(wizard)
    for y in range(wizard.height):
        light = round(13 * (1 - y / wizard.height))
        draw.line((0, y, 328, y), fill=(12 + light, 17 + light, 15 + light))
    for offset in range(-510, 470, 36):
        draw.line((offset, 470, offset + 470, 0), fill="#242c26")
    with Image.open(game / "logo.png") as source:
        mark = source.convert("RGBA")
        mark.thumbnail((270, 200), Image.Resampling.LANCZOS)
        wizard.alpha_composite(
            mark, ((328 - mark.width) // 2, (500 - mark.height) // 2)
        )
    draw.line((20, 516, 307, 516), fill="#76684e", width=2)
    latin = ImageFont.truetype(str(game / "fonts/BarlowCondensed-SemiBold.ttf"), 40)
    draw.text((19, 526), "GFSTORY", font=latin, fill="#f1bf70")
    draw.text(
        (20, 575),
        "FRONTLINE ECHOES",
        font=ImageFont.truetype(str(game / "fonts/BarlowCondensed-SemiBold.ttf"), 21),
        fill="#efefe3",
    )
    wizard.resize((164, 314), Image.Resampling.LANCZOS).convert("RGB").save(
        CACHE / "wizard.bmp"
    )


if __name__ == "__main__":
    create()
