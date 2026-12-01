"""From the disk images in original/ to the files every other script reads.

    python3 extract.py

Checks each disk image against checksums.sha256, reads its files (tools/dskfiles.py tolerates the original's
non-standard tracks) into build/files/FR (the protected original, French text) and build/files/EN (the
deprotected English copy), and checks them too. The 64 KB memory image at the game's entry point,
build/entry.bin, is made by tools/entry_image.py, which runs the original disk on the emulated machine.
"""
import hashlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools'))
from dskfiles import Disk

EXPECTED = dict(reversed(l.split()) for l in open(os.path.join(HERE, 'checksums.sha256')) if l.strip())
DISKS = {'original/Sentinel_UK_1987_Original.dsk': 'FR', 'original/Sentinel_UK_1987.dsk': 'EN'}


def sha(b):
    return hashlib.sha256(b).hexdigest()


ok = True
for path, tag in DISKS.items():
    data = open(os.path.join(HERE, path), 'rb').read()
    if sha(data) != EXPECTED[path]:
        sys.exit('%s does not match checksums.sha256' % path)
    disk = Disk(data)
    for name in disk.directory():
        try:
            body, hdr = disk.read(name)
        except KeyError:
            continue                      # the original's fake "0K free" entry points into track 1
        if not body:
            continue
        safe = ''.join(ch if ch.isalnum() or ch == '.' else '_' for ch in name)
        out = 'build/files/%s/%s' % (tag, safe)
        os.makedirs(os.path.join(HERE, os.path.dirname(out)), exist_ok=True)
        open(os.path.join(HERE, out), 'wb').write(body)
        good = EXPECTED.get(out) == sha(body)
        ok &= good
        print('%-32s %6d bytes %s%s' % (out, len(body), 'load &%04X exec &%04X ' % (hdr['load'], hdr['exec']) if hdr else '', 'checked' if good else 'DIFFERS'))
sys.exit(0 if ok else 1)
