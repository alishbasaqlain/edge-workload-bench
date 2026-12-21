"""Explicitly enabled local backends. No downloads, credentials or cloud requests."""
from __future__ import annotations

import difflib
import importlib
import json
import math
import re
import shutil
import subprocess
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .core import Record

BASE = "http://127.0.0.1:11434"
MAX_RESPONSE = 2_000_000

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("redirects forbidden")

def local_json(path: str, payload: dict | None = None, timeout: int = 10) -> dict:
    if path not in {"/api/tags", "/api/version", "/api/generate"}:
        raise ValueError("unsupported endpoint")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    body = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(BASE + path, data=body,
                                 headers={"Content-Type":"application/json"})
    with opener.open(req, timeout=timeout) as response:
        raw = response.read(MAX_RESPONSE + 1)
    if len(raw) > MAX_RESPONSE:
        raise ValueError("response too large")
    obj = json.loads(raw)
    if not isinstance(obj, dict):
        raise ValueError("unexpected response")
    return obj

def model_configuration(model: str) -> dict:
    # Exact installed tag is required; never allow pulling a model implicitly.
    if not re.fullmatch(r"[A-Za-z0-9._:/-]{1,100}", model) or model.startswith(("/", "-")):
        raise ValueError("invalid model tag")
    tags = local_json("/api/tags")
    matches = [m for m in tags.get("models",[]) if m.get("name") == model]
    if len(matches) != 1 or not matches[0].get("digest"):
        raise ValueError("model tag not installed with digest; use exact tag from ollama list")
    info = matches[0]
    if "cloud" in model.casefold() or info.get("remote_model") or info.get("remote_host"):
        raise ValueError("remote/cloud models are prohibited")
    return {"model": model, "digest": info["digest"],
            "quantization": info.get("details",{}).get("quantization_level"),
            "runtime_version": local_json("/api/version").get("version"),
            "num_predict": 96, "temperature": 0, "seed": 42,
            "num_ctx": 2048, "parallel_requests": 2,
            "prompt_protocol": "structured-order-v1"}

def score_generation(data: dict, record: Record) -> dict:
    if data.get("done") is not True:
        raise ValueError("generation incomplete")
    n, duration = data.get("eval_count"), data.get("eval_duration")
    if type(n) is not int or type(duration) is not int or n <= 0 or duration <= 0:
        raise ValueError("invalid generation counters")
    try:
        obj = json.loads(data.get("response",""))
        exact = (isinstance(obj,dict) and obj.get("reference")==record.ref
                 and type(obj.get("quantity")) is int and obj["quantity"]==record.quantity
                 and type(obj.get("total_cents")) is int and obj["total_cents"]==record.total)
    except (ValueError, TypeError):
        exact = False
    return {"exact": exact, "tokens": n, "decode_ns": duration,
            "tokens_per_s": n * 1e9 / duration,
            "prompt_tokens": data.get("prompt_eval_count"),
            "load_ns": data.get("load_duration")}

def generate(record: Record, conf: dict) -> dict:
    prompt = ("Extract the reference, quantity, and total_cents from this fictional order. "
              "Return only a JSON object with these three keys, quantity and total_cents as integers.\n"
              + record.render())
    body = {"model": conf["model"], "prompt": prompt, "stream": False, "format": "json",
            "options": {k: conf[k] for k in ("num_predict","num_ctx","temperature","seed")}}
    return score_generation(local_json("/api/generate", body, timeout=120), record)

def model_workload(records: list[Record], conf: dict) -> dict:
    # Independent model workers receive separate synthetic orders concurrently.
    if model_configuration(conf["model"]) != conf:
        raise ValueError("runtime configuration changed")
    with ThreadPoolExecutor(max_workers=conf["parallel_requests"]) as pool:
        results = list(pool.map(lambda row: generate(row, conf), records))
    return {"valid": True, "correct": sum(x["exact"] for x in results),
            "expected": len(records), "mean_per_request_decode_tps": sum(x["tokens_per_s"] for x in results)/len(results),
            "generated_tokens": sum(x["tokens"] for x in results),
            "requests": results}

def ocr_configuration() -> dict:
    exe = shutil.which("tesseract")
    if not exe:
        raise RuntimeError("tesseract unavailable")
    pil = importlib.import_module("PIL")
    version = subprocess.run([exe,"--version"], capture_output=True, text=True,
                             timeout=10, check=True).stdout.splitlines()[0]
    return {"engine":version.strip(), "pillow":pil.__version__, "language":"eng",
            "psm":6, "image_protocol":"pillow-default-24-v1"}

def normalize(text: str) -> str:
    return " ".join(text.split()).casefold()


def read_order(row: Record, conf: dict, path: Path, size: int = 24) -> str:
    """Render fresh synthetic input and return the English OCR transcript."""
    from PIL import Image, ImageDraw, ImageFont
    exe = shutil.which("tesseract")
    if not exe:
        raise RuntimeError("tesseract unavailable")
    image = Image.new("RGB", (900, 320), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=size)
    text = row.render()
    if size != 24:
        # New study sizes must fit the original canvas.
        bounds = draw.multiline_textbbox((24, 20), text, font=font, spacing=8)
        if bounds[2] > image.width or bounds[3] > image.height:
            raise ValueError("order exceeds image bounds")
    draw.multiline_text((24, 20), text, fill="black", font=font, spacing=8)
    image.save(path)
    result = subprocess.run(
        [exe, str(path), "stdout", "-l", conf["language"], "--psm", str(conf["psm"])],
        capture_output=True, text=True, encoding="utf-8", timeout=30, check=True)
    return result.stdout


def similarity(expected: str, actual: str) -> float:
    return difflib.SequenceMatcher(
        None, normalize(expected), normalize(actual), autojunk=False).ratio()


def ocr_workload(records: list[Record], conf: dict) -> dict:
    ratios = []
    with tempfile.TemporaryDirectory(prefix="edgebench-ocr-") as tmp:
        for row in records:
            actual = read_order(row, conf, Path(tmp) / "order.png")
            ratios.append(similarity(row.render(), actual))
    return {"valid": True, "correct": sum(v == 1 for v in ratios), "expected": len(records),
            "mean_normalized_character_similarity": sum(ratios) / len(ratios)}
