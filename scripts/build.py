#!/usr/bin/env python3
"""Build minified ESM and UMD bundles for liquid-glass-gl and print gzip/brotli weights."""
import gzip
import re
import subprocess
from pathlib import Path

try:
    import brotli
except ImportError:
    brotli = None

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src/liquid-glass.js"
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)
ESM_OUT = DIST / "liquid-glass.esm.min.js"
UMD_OUT = DIST / "liquid-glass.umd.min.js"
TMP_ESM = DIST / ".tmp-esm.js"
UMD_TMP = DIST / ".tmp-umd.js"


def compact_glsl(source: str) -> str:
    """Strip redundant indentation/newlines inside GLSL template literals while keeping #version line."""
    def shrink(match: re.Match[str]) -> str:
        name, body = match.group(1), match.group(2)
        lines = [line.strip() for line in body.splitlines() if line.strip()]
        if lines and lines[0].startswith("#version"):
            packed = lines[0] + "\n" + "".join(lines[1:])
        else:
            packed = "".join(lines)
        return f"const {name} = `{packed}`;"

    return re.sub(r"const (VS|COMMON|BASE_FS|LENS_FS) = `([\s\S]*?)`;", shrink, source)


def minify(src_path: Path, out_path: Path, *extra: str) -> None:
    subprocess.run(
        [
            "npx", "--yes", "uglify-js@3.19.3", str(src_path), *extra,
            "--comments", "/^!/", "-c", "passes=3,pure_getters=true", "-m",
            "-o", str(out_path),
        ],
        check=True,
    )


clean_src = compact_glsl(SRC.read_text())
TMP_ESM.write_text(clean_src)
try:
    minify(TMP_ESM, ESM_OUT, "--module")
finally:
    TMP_ESM.unlink(missing_ok=True)

umd_body = (
    clean_src
    .replace("export function createLiquidGlass", "function createLiquidGlass")
    .replace("export default createLiquidGlass;", "return createLiquidGlass;")
)
umd_header = (
    "/*! liquid-glass-gl | MIT License */\n"
    "(function(r,f){\n"
    "  if(typeof define==='function'&&define.amd){define([],f);}\n"
    "  else if(typeof module==='object'&&module.exports){\n"
    "    var g=f();module.exports=g;module.exports.createLiquidGlass=g;module.exports.default=g;\n"
    "  }else{var g=f();r.createLiquidGlass=r.liquidGlassGL=g;}\n"
    "})(typeof globalThis!=='undefined'?globalThis:this,function(){\n"
)
UMD_TMP.write_text(umd_header + umd_body + "\n});\n")
try:
    minify(UMD_TMP, UMD_OUT)
finally:
    UMD_TMP.unlink(missing_ok=True)

print("Bundle weights:")
for path in (SRC, ESM_OUT, UMD_OUT):
    data = path.read_bytes()
    gz = len(gzip.compress(data, compresslevel=9))
    br = f"{len(brotli.compress(data, quality=11)):,} B" if brotli else "n/a"
    print(f"  {str(path.relative_to(ROOT)):30s} raw={len(data):7,d} B | gzip={gz:6,d} B | brotli={br}")
