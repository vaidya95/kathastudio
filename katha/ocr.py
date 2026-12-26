from io import BytesIO
from pathlib import Path
import re

import cv2
import numpy as np
from PIL import Image, ImageOps
from tesserocr import PyTessBaseAPI, PSM

DATA = Path(__file__).resolve().parents[1] / "tessdata"
MODES = {"Auto": "mar+hin+eng", "Marathi": "mar", "Hindi": "hin", "English": "eng"}


def detect(text):
    devanagari = len(re.findall(r"[\u0900-\u097f]", text))
    latin = len(re.findall("[a-zA-Z]", text))
    if latin > devanagari and latin >= 3:
        return "English"
    words = set(re.findall(r"[\u0900-\u0963]+", text))
    mar = words.intersection("आहे होते होती होता आणि एकदा त्याने तिने नाही त्या मध्ये तो ती पण एका गावात".split())
    hin = words.intersection("है हैं था थी थे और उसने नहीं में वह भी एकदिन को के की का गया".split())
    if len(mar) == len(hin):
        return None
    return "Marathi" if len(mar) > len(hin) else "Hindi"


def prepare(data):
    with Image.open(BytesIO(data)) as source:
        source.thumbnail((3500, 3500))
        gray = np.asarray(ImageOps.exif_transpose(source).convert("L"))
    if max(gray.shape) < 1400:
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
    return Image.fromarray(gray)


def extract(database, pages, mode, progress, cancelled):
    lang = MODES[mode]
    if any(not (DATA / f"{code}.traineddata").is_file() for code in lang.split("+")):
        raise RuntimeError("Missing OCR language data. Run setup_ocr.py and retry.")
    results = []
    cache_key = "v1:" + lang
    with PyTessBaseAPI(path=str(DATA), lang=lang, psm=PSM.AUTO) as engine:
        for number, page in enumerate(pages, 1):
            if cancelled():
                return []
            with database.connect() as db:
                cached = db.execute("SELECT result FROM ocr_cache WHERE hash=? AND mode=?",
                                    (page.digest, cache_key)).fetchone()
                if cached:
                    results.append(cached[0])
                    progress(number)
                    continue
                data = page.data
                if data is None:
                    record = db.execute("SELECT data FROM images WHERE hash=?", (page.digest,)).fetchone()
                    if not record:
                        raise ValueError(f"Missing original for page {number}. Re-import it.")
                    data = record[0]
            image = prepare(data)
            engine.SetImage(image)
            text = engine.GetUTF8Text().strip()
            if not text:
                engine.SetPageSegMode(PSM.SINGLE_BLOCK)
                text = engine.GetUTF8Text().strip()
                engine.SetPageSegMode(PSM.AUTO)
            if text and page.data is None:
                with database.connect() as db:
                    db.execute("INSERT OR REPLACE INTO ocr_cache VALUES(?,?,?)",
                               (page.digest, cache_key, text))
            results.append(text)
            progress(number)
    return results
