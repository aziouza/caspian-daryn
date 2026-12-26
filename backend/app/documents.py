"""Generate QR PNG and vector PDF using trusted fonts; never decode an image.
Only generated QR matrices and bundled TrueType fonts are used. User strings
are encoded as two-byte CIDs, not interpolated into PDF operators.
"""
import io
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import segno
from fontTools.ttLib import TTFont
from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject, ByteStringObject, DecodedStreamObject, DictionaryObject,
    NameObject, NumberObject,
)


def _qr(url):
    return segno.make(url, error="m", micro=False, boost_error=False)


def qr_image(url):
    out = io.BytesIO()
    _qr(url).save(out, kind="png", scale=8, border=4, dark="black", light="white")
    return out.getvalue()


N = NameObject
I = NumberObject
D = DictionaryObject
A = ArrayObject


def _dict(**entries):
    return D({N("/" + key): value for key, value in entries.items()})


def _stream(writer, data, **entries):
    stream = DecodedStreamObject()
    stream.set_data(data)
    stream.update(_dict(**entries))
    return writer._add_object(stream.flate_encode())


@dataclass(frozen=True)
class _Font:
    data: bytes
    cmap: dict
    metrics: dict
    name: str
    bbox: tuple
    ascent: int
    descent: int
    capheight: int


@lru_cache(maxsize=4)
def _load_font(path):
    data = Path(path).read_bytes()
    with TTFont(io.BytesIO(data), lazy=False) as f:
        units = f["head"].unitsPerEm
        scale = lambda x: round(x * 1000 / units)
        cmap = {cp: f.getGlyphID(name) for cp, name in f.getBestCmap().items()}
        metrics = {i: scale(f["hmtx"][name][0]) for i, name in enumerate(f.getGlyphOrder())}
        head, hhea, os2 = f["head"], f["hhea"], f["OS/2"]
        name = f["name"].getDebugName(6)
        if name not in ("IBMPlexSans", "IBMPlexSans-Regular", "IBMPlexSans-Bold"):
            raise ValueError("Unexpected document font")
        return _Font(data, cmap, metrics, name,
                     tuple(scale(v) for v in (head.xMin, head.yMin, head.xMax, head.yMax)),
                     scale(hhea.ascent), scale(hhea.descent), scale(os2.sCapHeight))


class _FontUse:
    def __init__(self, font):
        self.font = font
        self.cids = {}

    def width(self, text, size):
        try:
            return sum(self.font.metrics[self.font.cmap[ord(char)]] for char in text) * size / 1000
        except KeyError as exc:
            raise ValueError("Unsupported character in document font") from exc

    def encode(self, text):
        result = bytearray()
        for char in text:
            cp = ord(char)
            if cp not in self.font.cmap:
                raise ValueError("Unsupported character in document font")
            cid = self.cids.setdefault(cp, len(self.cids) + 1)
            result.extend(cid.to_bytes(2, "big"))
        return result.hex()

    def reference(self, writer):
        f = self.font
        name = N("/" + f.name)
        binary_font = _stream(writer, f.data, Length1=I(len(f.data)))
        descriptor = writer._add_object(_dict(
            Type=N("/FontDescriptor"), FontName=name, Flags=I(32),
            FontBBox=A([I(x) for x in f.bbox]), ItalicAngle=I(0),
            Ascent=I(f.ascent), Descent=I(f.descent), CapHeight=I(f.capheight),
            StemV=I(80), FontFile2=binary_font))
        mapping = bytearray(b"\x00\x00")
        widths, unicode_entries = [], []
        for cp, cid in self.cids.items():
            gid = f.cmap[cp]
            mapping.extend(gid.to_bytes(2, "big"))
            widths.append(I(f.metrics[gid]))
            unicode_entries.append(f"<{cid:04X}> <{chr(cp).encode('utf-16-be').hex().upper()}>")
        descendant = writer._add_object(_dict(
            Type=N("/Font"), Subtype=N("/CIDFontType2"), BaseFont=name,
            CIDSystemInfo=_dict(Registry=ByteStringObject(b"Adobe"),
                                Ordering=ByteStringObject(b"Identity"), Supplement=I(0)),
            FontDescriptor=descriptor, DW=I(1000), W=A([I(1), A(widths)]),
            CIDToGIDMap=_stream(writer, bytes(mapping))))
        cmap = ["/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
                "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
                "/CMapName /Adobe-Identity-UCS def", "/CMapType 2 def",
                "1 begincodespacerange", "<0000> <FFFF>", "endcodespacerange"]
        for start in range(0, len(unicode_entries), 100):
            batch = unicode_entries[start:start + 100]
            cmap.extend([f"{len(batch)} beginbfchar", *batch, "endbfchar"])
        cmap.extend(["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"])
        return writer._add_object(_dict(
            Type=N("/Font"), Subtype=N("/Type0"), BaseFont=name,
            Encoding=N("/Identity-H"), DescendantFonts=A([descendant]),
            ToUnicode=_stream(writer, "\n".join(cmap).encode("ascii"))))


def _wrap(text, font, size, width, max_lines):
    text = str(text)
    for current_size in range(size, 9, -1):
        lines, line = [], ""
        for word in text.split():
            if font.width(word, current_size) > width:
                break
            trial = (line + " " + word).strip()
            if line and font.width(trial, current_size) > width:
                lines.append(line)
                line = word
            else:
                line = trial
        else:
            if line:
                lines.append(line)
            if len(lines) <= max_lines:
                return current_size, lines
    raise ValueError("Document text does not fit PDF layout")


def pdf_document(row, url, font_dir):
    font_dir = Path(font_dir).resolve()
    fonts = {
        "F1": _FontUse(_load_font(str(font_dir / "IBM-Plex-Sans-Regular.ttf"))),
        "F2": _FontUse(_load_font(str(font_dir / "IBM-Plex-Sans-Bold.ttf"))),
    }
    w, h = 841.89, 595.28  # landscape A4 points
    commands = [
        "0.969 0.973 0.988 rg", f"0 0 {w} {h} re f",
        "0.694 0.541 0.271 RG 2 w", f"24 24 {w-48:.2f} {h-48:.2f} re S",
        "0.098 0.208 0.306 rg",
    ]

    def text_at(value, x, y, size, font):
        encoded = fonts[font].encode(value)
        commands.append(f"BT /{font} {size} Tf 1 0 0 1 {x:.3f} {y:.3f} Tm <{encoded}> Tj ET")

    def centered(value, y, size, font="F1", max_lines=2):
        size, lines = _wrap(value, fonts[font], size, 650, max_lines)
        for line in lines:
            text_at(line, (w - fonts[font].width(line, size)) / 2, y, size, font)
            y -= size + 3
        return y

    centered(row["issuer"], h - 75, 24, "F2")
    centered("ДИПЛОМ" if row["kind"] == "diploma" else "СЕРТИФИКАТ", h - 132, 44, "F2")
    centered(row["recipient"], h - 215, 31, "F2")
    y = centered(row["purpose"], h - 276, 19, max_lines=4)
    if row["achievement"]:
        y = centered(row["achievement"], y-12, 17, max_lines=2)
    if y < 155:
        raise ValueError("Document text exceeds available space")
    for value, y in (("№ " + row["number"], 95), (row["issued_on"], 75)):
        size, lines = _wrap(value, fonts["F1"], 12, 590, 1)
        text_at(lines[0], 55, y, size, "F1")

    # Embed the exact same QR matrix as a crisp vector with four-module quiet zone.
    matrix = _qr(url).matrix
    x0, y0, side = w - 160, 42, 110
    unit = side / (len(matrix) + 8)
    commands.extend(["1 1 1 rg", f"{x0:.4f} {y0} {side} {side} re f", "0 0 0 rg"])
    for r, cells in enumerate(matrix):
        for c, dark in enumerate(cells):
            if dark:
                commands.append(f"{x0+(c+4)*unit:.5f} {y0+side-(r+5)*unit:.5f} {unit:.5f} {unit:.5f} re")
    commands.append("f")

    writer = PdfWriter()
    page = writer.add_blank_page(width=w, height=h)
    page[N("/Resources")] = _dict(Font=D({N("/" + key): font.reference(writer)
                                            for key, font in fonts.items()}))
    page[N("/Contents")] = _stream(writer, ("\n".join(commands) + "\n").encode("ascii"))
    writer.add_metadata({"/Title": "Caspian Daryn certificate"})
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()
