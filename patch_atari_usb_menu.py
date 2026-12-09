#!/usr/bin/env python3
"""Atari 7800+ USB game menu patcher (for firmware 2.0.1.7).  Pure Python 3 - works on Windows, macOS and Linux.

Usage:   python patch_atari_usb_menu.py Atari_Firmware_2.img [output.img]

You supply Atari's own firmware file; nothing of Atari's is included here.
It adds a USB game menu (with box art and paddle support), a Select+Reset hotkey back to
the menu, and patches a few bytes in the Stella/ProSystem cores so games start from the
menu.  The kernel, bootloader and root filesystem are not touched.
"""
import sys, os, struct, hashlib, zlib, base64

EXPECT_SIZE = 96520664
EXPECT_MD5 = "b577ee858b998e392a00b70b9eca4d79"   # Atari 7800+ firmware 2.0.1.7 (Atari_Firmware_2.img)
OFF, LEN, OEM, OEMLEN = 192948, 96327684, 0x2000, 32 * 1024 * 1024
FILES = {'dmenu.bin': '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', 'romenu.bin': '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', 'romenu_hotkey.sh': 'eNq9VF1z2jgUffevOHE9YG9qMNB8DA6dTbqZpmnadEMz+5BhMsIW4OJIri1DGcJ/3ysZEjzb5+UFS/feo3OPztWbg/Y4Ee0xK2bWG5wrlic4OQ2CQ9wPL/DERdnHTKYx1FIikqKQKce4VIo+4Q55yiOFQ9zxgisPE5mjhwJKIuVswaFmHHkpRCKmmLIn3qJD7jiLCxPZ4jULyKV4Rf1RBF4LF2aJQjHFwZT+yJVfZkiqYqLM00TwtygkimWiohnXEaboDJZTTZrTSSsQM7hxMpkkUZmq1VtctP/xEEsIqYhCKVQIKdKVaXFHQuPgw9X514+Xf4GJWB+/QjRjYspjKm5Z18OBs767/XL59f7x6vPj9bDvt2O+aCciK1WbethYw8sP9SS90fd7G+vm9mMtQGsqV09ZO5da9MeZVHO+aqVyurGubr/XkmldS25R8sb6+/5TPU1v1PN+lgklxjxKtT7+udEQUZlb/BeP0DuD7VwPbTw/Yw0ezSTsiAktk8y4gIm9pxxia4fgvxKFIMSmqn53hjN3OUvIH/1Qy5sOHDeOMS4Gp5XMgw7OGj103xudRJmmeIaMiYiAv4Cvyg785akX4gG+oHNSGyNNZkwXOQ8rRk6qwQX3rG8D58BSOcvQnCeE5Xzbh97xa+L75d0Xq+qmUhVLps2S063Xe7I0jrap62FtgX59E9NK2ma9D9NHlMpi52xCeYHRmamMWIrMfOuxIN/Saa6ZtqyAzyfUvFlNc54h5yqXLI9mtV1SxfzTXlnkZp8t52iuszwRCk530/SM1kYAX3cKJ6vLoMUyLIqUE1T3f2X0+dPNze8ZbSwl5wOyD8ufeDwIrMo6emTh52AYI0KMRQeLLhTEmLzzTtca/mpF5nIVGuh0TzzjGEetqIef6FSeobdFJaKsWl8wbUaXwA7RPTrGHwS6raIQ/KlCr3tyfEKljcZLto7g+Oiod+x5BmaXLjiC19SOiSUTw4GwOHE6xSjUr5QwI/bgiPFooGtDPW37y8pQZg7HSlDA7O+ZKXzpJMQkMUfVIPZs+XsAkyBI4N29z/W92876QOP8OdrY5r4e9JZBntMWDgZ6XZGfj/p+sLGrjoWWRhx2PG/PWlXzwjTf3bVuIq9Rc8/mhoL/ZOhf5YMORcgX+nLlvDqlGntamlmkx8+u1blbYzv6cQ1NH25Ej3eVuu88z4buipC2vezGHR4aL5hbkXlacKvOLdhyCepEqMAI8S85FSCR', 'romenu_font.txt': 'eNqFV222qyAM/O8qugQgEOhyFOP+l/DCZ4LV+8w59V47TggZBurMx/zn2pztGJsk2n+CcR2DvsUTD8xc1lmMl/MuX4TJKx5fMZYDckyRPy0xlvjOzxomdJ5oTo7obPJkDg4SHuwYSOjBgIlHvjIhwSWYeKvracypYHJHmMJkO97kgfkyRj3nEPzA7DNX2CFDDvs93+YOmZ/6/kUXrSPbXH7sV0NBx5w3TMl3z0WvPIK5BgaN52qz6TW5+qBiYOgHMiLy/EaMWC7JuMHQT0x2iSj9Ajd5uJfIncylHjQaA4JBUzIUJItN5/JjzNly1Zh9ZoZcY2KmfjKWDC0jetI8KHVVDPZLY4Z+Ynk/l4ytCyDzDEnPD8Ijz1cwVL8kYEafQXoB++epS0u/4HjFTG3Aoh9nKSYqfSFu6uRZ9VNUOD4Fo/XjeSUyAzKb8QpzLf1qq+g2Zq/04wKd7qhx8t/Io2sY8Z+iZJfRR54njxmEx0lP6yV3wQz9sDJcGVALcFZhvPAQykWaZ+qHGoPcBYMvGJT58dN/cmzjqRkBQfEM/YyBxDkqwXxnrtf15fc5z0YFrw5V1yG5+Dm7b0JeQSWpYIZ+8BY619AP2wEW3Zz7uXPbOARDqq7iGYF8C1XXtawdudTaCebW99r5dZ6DfeehJtgtuCeetfYASqtcsWkOtPhP8C+9UJoP4dbTp7qGfuZwfNE+aE8IQz/l8Xmce9gjNQ0JJs1eFH7IbQ1xgxVm6CfH6j2c43fMu/Y6Kk4HvDsvfQ9FP7bu0z8x9sow9OP5Xdd3TZOqGn1r2haKfiDZhxjVb4GUJ2AW1SiPCtefZ5uLTwIbNv1AP1s8nn/QfvReWrysrUJVOxb9zLWgdKbWF4L25+lBi/9g1U8nApoeRMoTMCzj6a5g0Cn9YNUPDR941CFGzbPm6qreML3UpTSGRT+DOT77D+4K89vbmArmULmqBzUHWnIV/cR6DtNhk1W59P7V3GeEYPT+9VbX9TPPP+s0mhcecaEt2j/muYG26BYMJKlNcsE6Ht8caPGfOPynnnnpcX6i1o/e45TGIv5gXG7+IRitn+pB04EEkxae4UClq4L5Kgz1GW7I5jIFo88/rKvmQKwEpbF4KM1XVcnJngYmf9bfMb8evcWzakw9JWEcPPfzM39DN9/4B9oxx3A=', 'romenu.awk': 'eNqNVW1vm1YU/u5f8YyuEjQ4AZzabh1nqrfEq7Q1VdJNndxs4uVikAlY3OvF1pT/vnPuxRhn3TSimMt5P895uS9QVw+i3JyGjyv0UYsyEbWEEluFKCwTiVCiDh+R1uGDiDZpKmpEOyWki8c6V0qULLGu81KlEDIO10LCLitstwlKIRKROKe9F3hfrjcKRV4K+RbYXXx6N7uUalcIfdL+9HOzUf8UNHaTvnZMQnaog0OVYrOGqjAIsM63oqBsHqVD7j5lAjITRYF0U8Yqr0pERa5sB3mJRGcc0Ult6lJChHGG6uCYZMimcfaYq2yfHrtMEs5mXuzWGWFTC4y3/hBRrh7CtURCUBEgCsEWtj/cUlwxBSEdF2MPcVVsHsgfBeMH9L3euiZsiZk7d2/dz6e9NlzK2Y5dSrZ2sXQROfgLnecFrLpeLqPIQv+yAd6ULa1q8iDw+XY+G9NjXPRYqcYUP/66kJtIqpqs+67v3L+i+E+OyAGTJ1g+kx58Xfqcydp89Ezh9dcVhq1CLbgAsCnSm9sfrm4xnVJay8hy8B2kQd22vnx56Q2q49/BaGS5B2je/h/pSEvXTu/pgDK19dKWyqXaJEIbBFZi5yLT8isX1OhVSf9pShXQUROfEpUKd7/M7q4+atX9udYSeQqbpajDrp19ltcLIpm8M9KfL1iPYD5GjfwGr+oT3wWBhFd4hl7DDjRb26IkprieL6S6b14TDpaIM0OcNURJJMvSOtwi9oq+RxOscDmFR+9+39EyNL42QWlHOMPHYLG6d/ASAVeEXL3VQGgjJh9WmOxTlATt7Gr+/kOD1PUd+/yirBaVz7dXd7rKVGJz1qMw0czfOkxzxijwWt3rmw+f9mxzhnVWiYezP2lrVfUZDfSZ2WZ/pFWpTtW2ccwIyTWPv+XBR4ABzvEaQ4wwxhvQMkGMBAIpdUm2pYpbsJyJgSnnECk+XExR0vvkxOF6kNgiv+f0c9qb/jGsDCcuMKYXi2sUiRzgd6wOkmx5EGjTBMKosU2DsGib+WVMEeWORrmlecFWU7WlxywvBFVsKZReXUVJ1hgdB5fweGmYzAvq4XCf2HwRLnwdfLgI7vGkLcVFJYUGuanvfGGVFgvxKrLEmP9Ye3bM8D1/HHjWQSk78Dz97JU6jNee8MZdJXXgpfrZK3UYfnwevhl2lJIDbxyGXnS+V0r+I7zlgRePEy9pc+owguEgGIiOkuiGJ7xRm5P4F0/f3/zE/cuDpPv8jCaZVG6vfiaqpvSNDI84jY0ZGF4s3/o08dRBtGDog/qD+phPg3YQvqGNpXfL3HGMGNWj5RaiXKrMJi1uAfbhNCaaHUIftD5cw+o2UVfz4kiTf6l1mqX9oDdJZz4808SUXNPERoZ/zfYxinQ38zANzbTvKE26Hy/1qDt7LgNmFkEfO4dgC5w2My1CY0htXdJNZ+4cvpSPF1ttIqopItagE4dkAOanswhbndhMeczmOXE6HivpCcmegRjzGp6YC2BKRjKuCg0wL0ue4zi7p41pDVLryI7Zss+vHqeVeeodSxKOLaXJV78kLdyDvN4P1EG8bzW/99T7G6pqoHQ='}
MODES = {'dmenu.bin': 33277, 'romenu.bin': 33277, 'romenu_hotkey.sh': 33277, 'romenu_font.txt': 33204, 'romenu.awk': 33204}
CORES = {'stella_libretro.so': (4453996, '8c9d853a5d77204870ee36a4237ebb5e', [(1483624, 7, 128), (1483625, 192, 176), (1483626, 143, 139), (1483627, 224, 227), (1483628, 12, 7), (1483630, 140, 143), (1483631, 229, 231), (1484476, 136, 144), (1938984, 11, 128), (1938985, 192, 48), (1938986, 143, 131), (1938987, 224, 227), (1938988, 0, 11), (1938990, 140, 143), (1938991, 229, 231), (1942836, 212, 208)]), 'prosystem_libretro.so': (683060, '3d92133125c655603b276a64516198ff', [(22360, 211, 1), (22361, 51, 48), (22362, 224, 160), (22363, 231, 227)])}
STAMP = 1765300000   # fixed file time (Dec 2025) so results are reproducible


def die(m):
    print("ERROR:", m); sys.exit(1)


class Ext2:
    """Just enough ext2 (1 KB blocks) to replace and add a few files."""
    def __init__(s, buf):
        s.b = buf
        if struct.unpack_from("<H", buf, 1024 + 56)[0] != 0xEF53: die("not an ext2 partition")
        sb = lambda o, f="<I": struct.unpack_from(f, buf, 1024 + o)[0]
        s.ninodes, s.nblocks, s.first_data = sb(0), sb(4), sb(20)
        s.bs = 1024 << sb(24); s.bpg, s.ipg = sb(32), sb(40)
        s.isize = sb(88, "<H") if sb(76) >= 1 else 128
        if s.bs != 1024 or s.isize != 128: die("unexpected filesystem layout")
        s.ngroups = (s.nblocks - s.first_data + s.bpg - 1) // s.bpg
        s.gd = 2 * s.bs

    # --- low level
    def blk(s, n): return memoryview(s.b)[n * s.bs:(n + 1) * s.bs]
    def gdo(s, g): return s.gd + g * 32
    def gget(s, g, o, f="<I"): return struct.unpack_from(f, s.b, s.gdo(g) + o)[0]
    def gadd(s, g, o, d):
        v = s.gget(g, o, "<H") + d; struct.pack_into("<H", s.b, s.gdo(g) + o, v)
    def sadd(s, o, d):
        v = struct.unpack_from("<I", s.b, 1024 + o)[0] + d; struct.pack_into("<I", s.b, 1024 + o, v)
    def ioff(s, ino):
        g, i = divmod(ino - 1, s.ipg)
        return s.gget(g, 8) * s.bs + i * s.isize
    def iget(s, ino, o, f="<I"): return struct.unpack_from(f, s.b, s.ioff(ino) + o)[0]
    def iput(s, ino, o, v, f="<I"): struct.pack_into(f, s.b, s.ioff(ino) + o, v)

    # --- block lists
    def blocks_of(s, ino):
        size = s.iget(ino, 4); n = (size + s.bs - 1) // s.bs
        ptr = [s.iget(ino, 40 + 4 * i) for i in range(15)]
        out = []
        def ind(b, level):
            if b == 0:
                return [0] * (256 ** level)
            v = struct.unpack_from("<256I", s.b, b * s.bs)
            if level == 1: return list(v)
            r = []
            for x in v: r += ind(x, level - 1)
            return r
        out += ptr[:12]
        if n > 12: out += ind(ptr[12], 1)
        if n > 12 + 256: out += ind(ptr[13], 2)
        if n > 12 + 256 + 65536: die("file too large")
        return out[:n]

    def meta_blocks(s, ino):
        ptr = [s.iget(ino, 40 + 4 * i) for i in range(15)]; r = []
        if ptr[12]: r.append(ptr[12])
        if ptr[13]:
            r.append(ptr[13]); r += [x for x in struct.unpack_from("<256I", s.b, ptr[13] * s.bs) if x]
        return r

    # --- allocation
    def alloc_block(s, near=0):
        order = list(range(s.ngroups)); g0 = near
        order = order[g0:] + order[:g0]
        for g in order:
            bm = s.gget(g, 0) * s.bs
            first = s.first_data + g * s.bpg
            cnt = min(s.bpg, s.nblocks - first)
            for i in range(cnt):
                if not (s.b[bm + i // 8] >> (i % 8)) & 1:
                    s.b[bm + i // 8] |= 1 << (i % 8)
                    s.gadd(g, 12, -1); s.sadd(12, -1)
                    n = first + i; s.b[n * s.bs:(n + 1) * s.bs] = bytes(s.bs); return n
        die("partition is full")

    def free_block(s, n):
        g, i = divmod(n - s.first_data, s.bpg)
        bm = s.gget(g, 0) * s.bs
        s.b[bm + i // 8] &= ~(1 << (i % 8)) & 255
        s.gadd(g, 12, 1); s.sadd(12, 1)

    def alloc_inode(s, near=0):
        for g in list(range(near, s.ngroups)) + list(range(near)):
            bm = s.gget(g, 4) * s.bs
            for i in range(s.ipg):
                ino = g * s.ipg + i + 1
                if ino < 11: continue
                if not (s.b[bm + i // 8] >> (i % 8)) & 1:
                    s.b[bm + i // 8] |= 1 << (i % 8)
                    s.gadd(g, 14, -1); s.sadd(16, -1)
                    o = s.ioff(ino); s.b[o:o + s.isize] = bytes(s.isize); return ino
        die("no free inodes")

    # --- files
    def lookup(s, path):
        ino = 2
        for part in [p for p in path.split("/") if p]:
            found = 0
            for blk in s.blocks_of(ino):
                o = blk * s.bs; p = 0
                while p < s.bs:
                    i, rl, nl = struct.unpack_from("<IHB", s.b, o + p)
                    if rl < 8: break
                    if i and s.b[o + p + 8:o + p + 8 + nl].decode("latin1") == part: found = i; break
                    p += rl
                if found: break
            if not found: return 0
            ino = found
        return ino

    def read(s, ino):
        size = s.iget(ino, 4)
        return b"".join(bytes(s.blk(b)) for b in s.blocks_of(ino))[:size]

    def patch(s, ino, edits):
        bl = s.blocks_of(ino)
        for off, old, new in edits:
            pos = bl[off // s.bs] * s.bs + off % s.bs
            if s.b[pos] != old: die("core file does not match what the patcher expects")
            s.b[pos] = new

    def set_data(s, ino, data):
        for b in s.blocks_of(ino) + s.meta_blocks(ino):
            if b: s.free_block(b)
        for k in range(15): s.iput(ino, 40 + 4 * k, 0)
        g = (ino - 1) // s.ipg
        n = (len(data) + s.bs - 1) // s.bs
        used = 0; datablks = []
        for k in range(n):
            b = s.alloc_block(g); used += 1
            s.b[b * s.bs:b * s.bs + min(s.bs, len(data) - k * s.bs)] = data[k * s.bs:(k + 1) * s.bs]
            datablks.append(b)
        def mkind(lst):
            nonlocal used
            b = s.alloc_block(g); used += 1
            struct.pack_into("<%dI" % len(lst), s.b, b * s.bs, *lst); return b
        for k, b in enumerate(datablks[:12]): s.iput(ino, 40 + 4 * k, b)
        rest = datablks[12:]
        if rest: s.iput(ino, 40 + 48, mkind(rest[:256]))
        rest = rest[256:]
        if rest:
            subs = [mkind(rest[i:i + 256]) for i in range(0, len(rest), 256)]
            s.iput(ino, 40 + 52, mkind(subs))
        s.iput(ino, 4, len(data)); s.iput(ino, 28, used * 2)

    def setmeta(s, ino, mode):
        s.iput(ino, 0, mode, "<H"); s.iput(ino, 2, 1000, "<H"); s.iput(ino, 24, 1000, "<H")
        for o in (8, 12, 16): s.iput(ino, o, STAMP)

    def create(s, dirpath, name, data, mode):
        d = s.lookup(dirpath)
        if not d: die("missing folder " + dirpath)
        ino = s.alloc_inode((d - 1) // s.ipg)
        s.iput(ino, 26, 1, "<H"); s.set_data(ino, data); s.setmeta(ino, mode)
        nb = name.encode(); need = 8 + (len(nb) + 3) // 4 * 4
        def put(o, i, rl):
            struct.pack_into("<IHBB", s.b, o, i, rl, len(nb), 1); s.b[o + 8:o + 8 + len(nb)] = nb
        for blk in s.blocks_of(d):
            o = blk * s.bs; p = 0
            while p < s.bs:
                i, rl, nl = struct.unpack_from("<IHB", s.b, o + p)
                if rl < 8: break
                real = 8 + (nl + 3) // 4 * 4 if i else 0
                if rl - real >= need:
                    if i: struct.pack_into("<H", s.b, o + p + 4, real)
                    put(o + p + real, ino, rl - real); return ino
                p += rl
        nbk = s.alloc_block((d - 1) // s.ipg)          # directory is full: add a block
        k = s.iget(d, 4) // s.bs
        if k >= 12: die("directory too large")
        s.iput(d, 40 + 4 * k, nbk); s.iput(d, 4, (k + 1) * s.bs); s.iput(d, 28, s.iget(d, 28) + 2)
        put(nbk * s.bs, ino, s.bs); return ino


def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else "Atari_Firmware_7800plus_2.0.1.7_USB_Menu.img"
    orig = open(src, "rb").read()
    if len(orig) != EXPECT_SIZE or hashlib.md5(orig).hexdigest() != EXPECT_MD5:
        die("this is not the Atari 7800+ 2.0.1.7 firmware (Atari_Firmware_2.img) this patcher was made for")
    if hashlib.md5(orig[:-32]).hexdigest().encode() != orig[-32:]: die("firmware's own checksum is wrong")
    img = bytearray(orig[OFF:OFF + LEN])
    fs = Ext2(bytearray(img[OEM:OEM + OEMLEN]))
    # 1. patch the emulator cores in place
    for name, (size, md5, edits) in CORES.items():
        ino = fs.lookup("/retroarch/cores/" + name)
        data = fs.read(ino)
        if not ino or len(data) != size or hashlib.md5(data).hexdigest() != md5: die("core %s is not the expected one" % name)
        fs.patch(ino, edits)
    # 2. keep Atari's dmenu.bin as dmenu.bin.stock, then put our files in /vendor/bin
    dm = fs.lookup("/vendor/bin/dmenu.bin")
    if not dm: die("dmenu.bin not found")
    stock = fs.read(dm)
    if fs.lookup("/vendor/bin/dmenu.bin.stock") == 0: fs.create("/vendor/bin", "dmenu.bin.stock", stock, 0o100775)
    for name, blob in FILES.items():
        data = zlib.decompress(base64.b64decode(blob))
        ino = fs.lookup("/vendor/bin/" + name)
        if ino:
            fs.set_data(ino, data); fs.setmeta(ino, MODES[name])
        else:
            fs.create("/vendor/bin", name, data, MODES[name])
    # mark the filesystem as having been modified (e2fsck may want a check, which is harmless)
    img[OEM:OEM + OEMLEN] = fs.b
    # 3. fix Rockchip image checksum and the file's trailing MD5
    T = []
    for i in range(256):
        c = i << 24
        for _ in range(8): c = ((c << 1) ^ 0x04c10db7) & 0xffffffff if c & 0x80000000 else (c << 1) & 0xffffffff
        T.append(c)
    c = 0
    for x in img[:-4]: c = ((c << 8) & 0xffffffff) ^ T[((c >> 24) ^ x) & 0xff]
    img[-4:] = struct.pack("<I", c)
    out = orig[:OFF] + bytes(img)
    open(dst, "wb").write(out + hashlib.md5(out).hexdigest().encode())
    print("Wrote", dst)


main()
