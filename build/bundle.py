#!/usr/bin/env python3
"""Pack the emulator and Linux image into plain .js files in ../lab/.

Browsers block fetch() on pages opened from disk (file://), but they do run
<script src> files. So each binary is stored base64-encoded in a script that
sets LAB_DATA[name] = [gzipped, "base64..."].

Usage: bundle.py <v86 package dir> <bios dir> <image dir>
"""
import base64, gzip, hashlib, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.join(HERE, "..", "lab")


def pack(name, path, compress):
    data = open(path, "rb").read()
    if compress:
        data = gzip.compress(data, 9)
    out = os.path.join(LAB, f"data-{name}.js")
    with open(out, "w") as f:
        f.write(f'(self.LAB_DATA=self.LAB_DATA||{{}})["{name}"]=[{str(compress).lower()},"')
        f.write(base64.b64encode(data).decode())
        f.write('"];\n')
    print(f"{out}: {os.path.getsize(out) / 1e6:.1f} MB")


def main():
    v86, bios, img = sys.argv[1:4]
    os.makedirs(LAB, exist_ok=True)
    shutil.copy(os.path.join(v86, "build", "libv86.js"), LAB)
    shutil.copy(os.path.join(v86, "LICENSE"), os.path.join(LAB, "LICENSE-v86.txt"))
    pack("wasm", os.path.join(v86, "build", "v86.wasm"), True)
    pack("bios", os.path.join(bios, "seabios.bin"), True)
    pack("vgabios", os.path.join(bios, "vgabios.bin"), True)
    pack("kernel", os.path.join(img, "vmlinuz"), False)  # already compressed
    pack("initrd", os.path.join(img, "initrd.gz"), False)  # already compressed
    # Saved machines only restore on the image they were saved from
    h = hashlib.sha256()
    for f in ("vmlinuz", "initrd.gz"):
        h.update(open(os.path.join(img, f), "rb").read())
    with open(os.path.join(LAB, "version.js"), "w") as f:
        f.write(f'self.LAB_VERSION="{h.hexdigest()[:12]}";\n')


if __name__ == "__main__":
    main()
