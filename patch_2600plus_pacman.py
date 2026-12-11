#!/usr/bin/env python3
"""
patch_2600plus_pacman.py - add a USB ROM boot menu to the Atari 2600+ Pac-Man Edition firmware.

Usage:
    python patch_2600plus_pacman.py Atari_Firmware.img [output.img]
    (add --any-2600plus to allow a non-Pac-Man 2600+ image)

Works on Windows, macOS and Linux with plain Python 3 (no debugfs, e2fsprogs
or WSL needed - the ext2 partition is edited directly by this script).

What it does
  * Finds the oem partition (ext2) inside the Rockchip RKFW/RKAF update image.
  * Keeps Atari's launcher unchanged, renamed to /vendor/bin/dmenu.bin.orig, and adds:
      /vendor/bin/dmenu.bin    small wrapper that runs dmenu.bin.orig as before
      /vendor/bin/usbmenu.bin  USB ROM menu + RESET / SELECT+RESET watchers
  * Repairs the RKAF RKCRC checksum and the trailing MD5 so the Atari update
    tool's hash check passes.
  No other byte of the image is changed.

On the console
  * Boot with no cartridge, press RESET  -> USB ROM menu.
  * Joystick up/down (left/right = page), FIRE or RESET plays, SELECT returns
    to the normal cartridge screen.
  * In a USB game, hold SELECT + RESET for 2 s to go back to the menu.
  * .a26 / .bin run in Stella, .a78 in ProSystem (the console's own cores).
    ROMs can be in any folder up to 3 levels deep on a FAT32 USB stick.
  * Put an empty file named usbmenu.off on the stick to disable the patch.
  * A log is written to usbmenu.log on the stick.
"""
import base64, hashlib, os, struct, sys, time

USBMENU_B64 = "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U0RMX1BvbGxFdmVudABTRExfR2V0UmVuZGVyZXJPdXRwdXRTaXplAFNETF9TZXRSZW5kZXJEcmF3Q29sb3IAU0RMX0dldEVycm9yAFNETF9SZW5kZXJDb3B5AFNETF9SZW5kZXJQcmVzZW50AF9JVE1fcmVnaXN0ZXJUTUNsb25lVGFibGUAU0RMX1NldEhpbnQAVFRGX09wZW5Gb250AFRURl9RdWl0AFRURl9Jbml0AFRURl9SZW5kZXJVVEY4X0JsZW5kZWQAVFRGX0ZvbnRIZWlnaHQAVFRGX0Nsb3NlRm9udABleGl0AHJlYWRkaXIAZm9wZW4Ac3RycmNocgBjbG9zZWRpcgBzaWduYWwAdW5saW5rAHNlbGVjdABhYm9ydABraWxsAHN0cnRvbABmZ2V0cwBjYWxsb2MAbWVtc2V0AHN0cnN0cgBzdHJjc3BuAF9fZXJybm9fbG9jYXRpb24AcmVhZAB2c25wcmludGYAbWVtY3B5AGZjbG9zZQBzdHJjYXNlY21wAG9wZW5kaXIAZ2V0ZW52AHN0ZGVycgBpb2N0bAB1c2xlZXAAZndyaXRlAGNsb2NrX2dldHRpbWUAZnByaW50ZgBxc29ydABhY2Nlc3MAc3luYwBzdHJjbXAAc3RyZXJyb3IAX19saWJjX3N0YXJ0X21haW4AcmFpc2UAbGliU0RMMi0yLjAuc28uMABsaWJTREwyX3R0Zi0yLjAuc28uMABsaWJjLnNvLjYAX2VkYXRhAF9fYnNzX3N0YXJ0AF9fYnNzX3N0YXJ0X18AX19ic3NfZW5kX18AX19lbmRfXwBfZW5kAEdMSUJDXzIuMTcAR0xJQkNfMi40AAAAAQABAAEAAgACAAEAAQACAAEAAgACAAEAAQABAAEAAgACAAIAAQABAAIAAQACAAIAAQABAAIAAwACAAIAAgACAAEAAQACAAEAAQACAAEAAQABAAIAAgABAAIAAgABAAIAAQACAAIAAgACAAIAAgABAAIAAQACAAIAAgACAAEAAgABAAIAAQACAAEAAQABAAIAAQABAAEAAQACAAEAAQAAAAEAAgB5AwAAEAAAAAAAAACXkZYGAAADAL0DAAAQAAAAFGlpDQAAAgDIAwAAAAAAACBRAQAVAgAAMFEBABQKAAAMUAEAFhUAABBQAQAWSQAAFFABABZAAAAYUAEAFkcAABxQAQAWDgAAIFABABY7AAAkUAEAFk4AAChQAQAWIAAALFABABYwAAAwUAEAFi0AADRQAQAWGwAAOFABABYuAAA8UAEAFkgAAEBQAQAWHAAARFABABYeAABIUAEAFjIAAExQAQAWLAAAUFABABYEAABUUAEAFkUAAFhQAQAWCQAAXFABABY9AABgUAEAFk8AAGRQAQAWPAAAaFABABYTAABsUAEAFhYAAHBQAQAWCwAAdFABABYdAAB4UAEAFicAAHxQAQAWBQAAgFABABYQAACEUAEAFj4AAIhQAQAWIgAAjFABABYXAACQUAEAFiMAAJRQAQAWDAAAmFABABYUAACcUAEAFgIAAKBQAQAWHwAApFABABYrAACoUAEAFjUAAKxQAQAWBgAAsFABABY2AAC0UAEAFhEAALhQAQAWNwAAvFABABYkAADAUAEAFg0AAMRQAQAWQgAAyFABABZGAADMUAEAFkoAANBQAQAWGAAA1FABABYzAADYUAEAFkEAANxQAQAWTAAA4FABABYHAADkUAEAFg8AAOhQAQAWRAAA7FABABYvAADwUAEAFhIAAPRQAQAWOAAA+FABABYaAAD8UAEAFiUAAABRAQAWKQAABFEBABZNAAAIUQEAFioAAAxRAQAWJgAAEFEBABYZAAAUUQEAFggAABhRAQAWOQAAHFEBABY0AAAIQC3p7AEA6wiAvegE4C3lBOCf5Q7gj+AI8L7lyD8AAADGj+IDyoziyP+85QDGj+IDyoziwP+85QDGj+IDyoziuP+85QDGj+IDyozisP+85QDGj+IDyoziqP+85QDGj+IDyozioP+85QDGj+IDyozimP+85QDGj+IDyozikP+85QDGj+IDyoziiP+85QDGj+IDyozigP+85QDGj+IDyozieP+85QDGj+IDyozicP+85QDGj+IDyoziaP+85QDGj+IDyoziYP+85QDGj+IDyoziWP+85QDGj+IDyoziUP+85QDGj+IDyoziSP+85QDGj+IDyoziQP+85QDGj+IDyoziOP+85QDGj+IDyoziMP+85QDGj+IDyoziKP+85QDGj+IDyoziIP+85XhH/ecAxo/iA8qM4hT/vOUAxo/iA8qM4gz/vOUAxo/iA8qM4gT/vOUAxo/iA8qM4vz+vOUAxo/iA8qM4vT+vOUAxo/iA8qM4uz+vOUAxo/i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NzgwMAAAAABwcm9zeXN0ZW1fbGlicmV0cm8uc28AAAAyNjAwAAAAAHN0ZWxsYV9saWJyZXRyby5zbwAAJXMvJXMAAABTeXN0ZW0gVm9sdW1lIEluZm9ybWF0aW9uAAAAcmV0cm9hcmNoAAAAYTI2AGE3OAAvbWVkaWEvdXNiJWQAAAAAZm91bmQgJWQgUk9NcyBvbiBVU0IAAAAASk9ZU1RJQ0s6IE1vdmUgICBGSVJFIC8gUkVTRVQ6IFBsYXkgICBTRUxFQ1Q6IENhcnRyaWRnZQBSRVNFVDogUmVzY2FuIFVTQiAgIFNFTEVDVDogQ2FydHJpZGdlAAAAVVNCIEdBTUVTAAAAJWQgb2YgJWQAAAAATm8gZ2FtZXMgZm91bmQgb24gVVNCAAAAUHV0IC5hMjYgLyAuYmluIC8gLmE3OCBmaWxlcyBvbiBhIEZBVDMyIFVTQiBzdGljawAAAChhbnkgZm9sZGVyLCBlLmcuIC9yb21zKSwgdGhlbiBwcmVzcyBSRVNFVCB0byByZXNjYW4uAAAAVVNCTUVOVV9TSE9UAAAAAHdiAAAvdG1wL3VzYm1lbnUucmVxdWVzdAAAAAAxAAAAU0RMX1JFTkRFUl9TQ0FMRV9RVUFMSVRZAAAAAFNETF9Jbml0OiAlcwAAAAB1c2JtZW51AENyZWF0ZVdpbmRvdzogJXMAAAAAQ3JlYXRlUmVuZGVyZXI6ICVzAABUVEZfSW5pdCBmYWlsZWQAL29lbS92ZW5kb3IvYmluL2RlZmF1bHQudHRmAGZvbnQgJXM6ICVzAG1lbnUgdXA6ICVkeCVkAAAvdG1wL3VzYm1lbnUubGFzdAAAAExvYWRpbmcuLi4AAHcAAAAvdG1wLy5uZXh0AABjYW5ub3Qgd3JpdGUgJXM6ICVzAC9vZW0vdmVuZG9yL2JpbgBjZCAlcwoAAFsgLWYgL3RtcC9yZXRyb2FyY2guY2ZnIF0gfHwgY3AgL29lbS9yZXRyb2FyY2gvcmV0cm9hcmNoLmNmZyAvdG1wLwoAL2Jpbi9zaCAvb2VtL3ZlbmRvci9iaW4vY3B1X3NldHRpbmcuc2ggPi9kZXYvbnVsbCAyPiYxCgAvb2VtL3ZlbmRvci9iaW4vdXNibWVudS5iaW4AJXMgLS1nYW1lLXdhdGNoID4vZGV2L251bGwgMj4mMSAmCgAAL29lbS9yZXRyb2FyY2gvY29yZXMAAAAAL2Jpbi9uaWNlIC1uIC0yMCAuL3JldHJvYXJjaCAtYyAvdG1wL3JldHJvYXJjaC5jZmcgLUwgJXMvJXMgIiVzIgoAAABsYXVuY2g6IGNvcmU9JXMgcm9tPSVzAAAvdG1wL3VzYm1lbnUuYWN0aXZlAGJhY2sgdG8gY2FydHJpZGdlIG1vZGUAAC90bXAvYXRhcmkyNjAwLmJpbgAALS1yZXNldC13YXRjaAAAAGRtZW51Mi5iaW4AAHJlc2V0LXdhdGNoOiBjb25zb2xlIHN3aXRjaCBkZXZpY2Ugbm90IGZvdW5kAAAAAFJFU0VUIHByZXNzZWQ6IHJldHJvYXJjaD0lZCBjYXJ0X2ZpbGVzPSVkIGNhcmRfZGV0PSVkIHQ9JS4xZgAAAAAtLWdhbWUtd2F0Y2gAAAAAU0VMRUNUK1JFU0VUIGhlbGQ6IHF1aXR0aW5nIGdhbWUAAAAAL3RtcC9hdGFyaTc4MDAuYmluAAAvdG1wL2E3ODAwAAAvdG1wL25lcwAAAAAvdG1wL3BsdXMAAAAvdG1wL3BsdXMuYnVuZGxlAAAAAC90bXAvcGx1cy5idW5kbGUub2sAL3RtcC9wbHVzLmJ1bmRsZS5zZWwAAAAAL3RtcC9wbHVzLmJ1bmRsZS5pZAAvdG1wL2NvcmVzAABcNQEAMDYBAEQ2AQBQNgEAXDYBAGg2AQB8NgEAkDYBAKg2AQC8NgEAAAAAAD4AAABBAAAADAAAAEEAAAARAAAAQQAAACcAAABBAAAANgAAAEEAAAADAAAAQQAAAAYAAABBAAAAFQAAAEEAAAAPAAAAQQAAAA4AAABBAAAAJgAAAEEAAAATAAAAQQAAACkAAABBAAAAAgAAAEEAAAAZAAAAQQAAAAoAAABBAAAACwAAAEEAAAAAAAAAAAAAACDg/38BAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAZRgBAE0YAQABAAAAUwMAAAEAAABkAwAAAQAAAHkDAAAMAAAAHBABAA0AAADkLwEAGQAAAABPAQAbAAAABAAAABoAAAAETwEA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"
WRAPPER_B64 = "IyEvYmluL2Jhc2gKIyBBdGFyaSAyNjAwKyBsYXVuY2hlciB3cmFwcGVyIChVU0IgUk9NIG1lbnUgcGF0Y2gpLgojIEF0YXJpJ3Mgb3JpZ2luYWwgbGF1bmNoZXIgaXMga2VwdCB1bmNoYW5nZWQgYXMgZG1lbnUuYmluLm9yaWcgYW5kIHN0aWxsCiMgcnVucyB0aGUgc3RvY2sgY2FydHJpZGdlIG1lbnUuIFRoaXMgd3JhcHBlciBvbmx5IGFkZHM6CiMgICAqIFJFU0VUIHdpdGggbm8gY2FydHJpZGdlIC0+IFVTQiBST00gbWVudSAodXNibWVudS5iaW4pCiMgICAqIGFmdGVyIGEgVVNCIGdhbWUgZW5kcyAgIC0+IGJhY2sgdG8gdGhlIFVTQiBST00gbWVudQojICAgKiBTRUxFQ1QgaW4gdGhlIFVTQiBtZW51ICAtPiBiYWNrIHRvIGNhcnRyaWRnZSBtb2RlCiMgICAqIGEgZmlsZSBuYW1lZCAidXNibWVudS5vZmYiIG9uIHRoZSBVU0Igc3RpY2sgZGlzYWJsZXMgdGhlIHBhdGNoCgpPUklHPS9vZW0vdmVuZG9yL2Jpbi9kbWVudS5iaW4ub3JpZwpVU0JNRU5VPS9vZW0vdmVuZG9yL2Jpbi91c2JtZW51LmJpbgoKIyBTYWZldHkgdmFsdmUgLyBtaXNzaW5nIHBheWxvYWQ6IGJlaGF2ZSBleGFjdGx5IGxpa2Ugc3RvY2suCmlmIFsgISAteCAiJFVTQk1FTlUiIF0gfHwgWyAtZiAvbWVkaWEvdXNiMC91c2JtZW51Lm9mZiBdOyB0aGVuCgkvYmluL2Jhc2ggIiRPUklHIgoJZXhpdCAkPwpmaQoKIyBSZXR1cm5pbmcgZnJvbSBhIFVTQiBnYW1lOiBnbyBzdHJhaWdodCBiYWNrIHRvIHRoZSBVU0IgbWVudS4KaWYgWyAtZiAvdG1wL3VzYm1lbnUuYWN0aXZlIF07IHRoZW4KCXJtIC1mIC90bXAvLm5leHQKCSIkVVNCTUVOVSIKCWV4aXQgMApmaQoKIyBOb3JtYWwgcGF0aDogc3RvY2sgbGF1bmNoZXIgKGNhcnRyaWRnZSBtZW51KSwgd2l0aCBhIFJFU0VUIHdhdGNoZXIgYmVzaWRlIGl0LgpybSAtZiAvdG1wL3VzYm1lbnUucmVxdWVzdAoiJFVTQk1FTlUiIC0tcmVzZXQtd2F0Y2ggPi9kZXYvbnVsbCAyPiYxICYKV0FUQ0g9JCEKL2Jpbi9iYXNoICIkT1JJRyIKUkM9JD8Ka2lsbCAkV0FUQ0ggPi9kZXYvbnVsbCAyPiYxCgppZiBbIC1mIC90bXAvdXNibWVudS5yZXF1ZXN0IF07IHRoZW4KCSMgUkVTRVQgd2FzIHByZXNzZWQgd2l0aCBubyBjYXJ0cmlkZ2U6IG9wZW4gdGhlIFVTQiBtZW51LgoJcm0gLWYgL3RtcC91c2JtZW51LnJlcXVlc3QgL3RtcC8ubmV4dAoJIiRVU0JNRU5VIgoJZXhpdCAwCmZpCgpleGl0ICRSQwo="
PAYLOAD_VERSION = "2600plus-pacman-usbmenu-2"
PACMAN_ONLY = True


def die(msg):
    sys.exit("ERROR: " + msg)


# ---------------------------------------------------------------- RKCRC
def rkcrc(data):
    t = []
    for i in range(256):
        c = i << 24
        for _ in range(8):
            c = ((c << 1) ^ 0x04C10DB7) & 0xFFFFFFFF if c & 0x80000000 else (c << 1) & 0xFFFFFFFF
        t.append(c)
    crc = 0
    for b in data:
        crc = ((crc << 8) & 0xFFFFFFFF) ^ t[((crc >> 24) ^ b) & 0xFF]
    return crc


# ------------------------------------------------------- minimal ext2 editor
class Ext2Error(Exception):
    pass


class Ext2:
    """Just enough ext2 to read files and add/replace small files in a directory.
    Operates in place on a bytearray holding the whole filesystem."""

    S_IFREG, S_IFDIR = 0o100000, 0o040000
    INDEX_FL = 0x1000
    EXTENTS_FL = 0x80000

    def __init__(self, buf, base=0):
        self.b = buf
        self.base = base
        sb = self.sb_off = base + 1024
        (self.inodes_count, self.blocks_count) = struct.unpack_from("<II", buf, sb)
        self.first_data_block, log_bs = struct.unpack_from("<II", buf, sb + 0x14)
        self.blocks_per_group, _, self.inodes_per_group = struct.unpack_from("<III", buf, sb + 0x20)
        magic, = struct.unpack_from("<H", buf, sb + 0x38)
        rev, = struct.unpack_from("<I", buf, sb + 0x4C)
        if magic != 0xEF53:
            raise Ext2Error("bad superblock magic")
        self.bs = 1024 << log_bs
        self.inode_size = struct.unpack_from("<H", buf, sb + 0x58)[0] if rev >= 1 else 128
        self.first_ino = struct.unpack_from("<I", buf, sb + 0x54)[0] if rev >= 1 else 11
        compat, incompat, ro_compat = struct.unpack_from("<III", buf, sb + 0x5C)
        # Only plain ext2 is handled: no extents, journal, 64bit, metadata_csum, ...
        if incompat & ~0x0002:           # anything but FILETYPE
            raise Ext2Error("unsupported ext incompat features 0x%x" % incompat)
        if ro_compat & ~0x0003:          # anything but sparse_super, large_file
            raise Ext2Error("unsupported ext ro_compat features 0x%x" % ro_compat)
        if compat & 0x0004:              # has_journal
            raise Ext2Error("journalled filesystem not supported")
        self.ngroups = (self.blocks_count - self.first_data_block + self.blocks_per_group - 1) // self.blocks_per_group
        self.gdt = self.boff(self.first_data_block + 1)
        self.now = int(time.time())

    # -- raw helpers
    def boff(self, blk):
        return self.base + blk * self.bs

    def block(self, blk):
        o = self.boff(blk)
        return self.b[o:o + self.bs]

    def gd(self, g):
        o = self.gdt + g * 32
        bb, ib, it, fb, fi, ud = struct.unpack_from("<IIIHHH", self.b, o)
        return o, bb, ib, it, fb, fi, ud

    def ioff(self, ino):
        g, idx = divmod(ino - 1, self.inodes_per_group)
        it = self.gd(g)[3]
        return self.boff(it) + idx * self.inode_size

    def inode(self, ino):
        o = self.ioff(ino)
        mode, uid, size = struct.unpack_from("<HHI", self.b, o)
        gid, links, iblocks, flags = struct.unpack_from("<HHII", self.b, o + 24)
        blocks = list(struct.unpack_from("<15I", self.b, o + 40))
        size_hi = struct.unpack_from("<I", self.b, o + 108)[0]
        return dict(mode=mode, uid=uid, gid=gid, size=size | (size_hi << 32), links=links,
                    iblocks=iblocks, flags=flags, blocks=blocks, off=o)

    # -- file block lists
    def _ind(self, blk, depth, out, limit):
        if not blk or len(out) >= limit:
            return
        ptrs = struct.unpack_from("<%dI" % (self.bs // 4), self.b, self.boff(blk))
        for p in ptrs:
            if len(out) >= limit:
                return
            if depth == 1:
                out.append(p)
            else:
                self._ind(p, depth - 1, out, limit)

    def data_blocks(self, ino_d):
        if ino_d["flags"] & self.EXTENTS_FL:
            raise Ext2Error("extent-mapped file not supported")
        n = (ino_d["size"] + self.bs - 1) // self.bs
        out = ino_d["blocks"][:12][:n]
        for depth, idx in ((1, 12), (2, 13), (3, 14)):
            self._ind(ino_d["blocks"][idx], depth, out, n)
        return out

    def meta_blocks(self, ino_d):
        """Indirect blocks used by a file (to free them)."""
        res = []

        def walk(blk, depth):
            if not blk:
                return
            res.append(blk)
            if depth > 1:
                for p in struct.unpack_from("<%dI" % (self.bs // 4), self.b, self.boff(blk)):
                    walk(p, depth - 1)
        for depth, idx in ((1, 12), (2, 13), (3, 14)):
            walk(ino_d["blocks"][idx], depth)
        return res

    def read(self, ino):
        d = self.inode(ino)
        data = b"".join(bytes(self.block(b)) if b else b"\0" * self.bs for b in self.data_blocks(d))
        return data[:d["size"]]

    # -- directories
    def dir_entries(self, ino):
        d = self.inode(ino)
        if not d["mode"] & self.S_IFDIR:
            raise Ext2Error("inode %d is not a directory" % ino)
        for blk in self.data_blocks(d):
            o = self.boff(blk)
            end = o + self.bs
            while o < end:
                e_ino, rec_len, name_len, ftype = struct.unpack_from("<IHBB", self.b, o)
                if rec_len < 8:
                    raise Ext2Error("corrupt directory entry")
                name = bytes(self.b[o + 8:o + 8 + name_len])
                yield o, e_ino, rec_len, name_len, name
                o += rec_len

    def lookup(self, path):
        ino = 2
        for part in [p for p in path.split("/") if p]:
            for _, e_ino, _, _, name in self.dir_entries(ino):
                if e_ino and name == part.encode():
                    ino = e_ino
                    break
            else:
                return 0
        return ino

    def add_entry(self, dir_ino, name, ino, ftype=1):
        d = self.inode(dir_ino)
        if d["flags"] & self.INDEX_FL:
            raise Ext2Error("hashed (htree) directory not supported")
        nm = name.encode()
        need = (8 + len(nm) + 3) & ~3
        for o, e_ino, rec_len, name_len, _ in self.dir_entries(dir_ino):
            used = (8 + name_len + 3) & ~3 if e_ino else 0
            if rec_len - used >= need:
                if e_ino:
                    struct.pack_into("<H", self.b, o + 4, used)
                    o, rec_len = o + used, rec_len - used
                struct.pack_into("<IHBB", self.b, o, ino, rec_len, len(nm), ftype)
                self.b[o + 8:o + 8 + len(nm)] = nm
                return
        raise Ext2Error("no room in directory for %s" % name)

    def set_entry_inode(self, dir_ino, name, new_ino):
        for o, e_ino, _, _, nm in self.dir_entries(dir_ino):
            if e_ino and nm == name.encode():
                struct.pack_into("<I", self.b, o, new_ino)
                return
        raise Ext2Error("%s not found" % name)

    # -- allocation
    def _adjust_counts(self, g, dblocks=0, dinodes=0):
        o = self.gd(g)[0]
        fb, fi = struct.unpack_from("<HH", self.b, o + 12)
        struct.pack_into("<HH", self.b, o + 12, fb + dblocks, fi + dinodes)
        sfb, sfi = struct.unpack_from("<II", self.b, self.sb_off + 12)
        struct.pack_into("<II", self.b, self.sb_off + 12, sfb + dblocks, sfi + dinodes)

    def alloc_block(self, pref_group=0):
        for g in list(range(pref_group, self.ngroups)) + list(range(0, pref_group)):
            _, bb, _, _, fb, _, _ = self.gd(g)
            if not fb:
                continue
            first = self.first_data_block + g * self.blocks_per_group
            count = min(self.blocks_per_group, self.blocks_count - first)
            bm = self.boff(bb)
            for i in range(count):
                if not self.b[bm + i // 8] & (1 << (i % 8)):
                    self.b[bm + i // 8] |= 1 << (i % 8)
                    self._adjust_counts(g, dblocks=-1)
                    blk = first + i
                    o = self.boff(blk)
                    self.b[o:o + self.bs] = b"\0" * self.bs
                    return blk
        raise Ext2Error("filesystem full")

    def free_block(self, blk):
        g, i = divmod(blk - self.first_data_block, self.blocks_per_group)
        bm = self.boff(self.gd(g)[1])
        if self.b[bm + i // 8] & (1 << (i % 8)):
            self.b[bm + i // 8] &= ~(1 << (i % 8)) & 0xFF
            self._adjust_counts(g, dblocks=1)

    def alloc_inode(self, pref_group=0):
        for g in list(range(pref_group, self.ngroups)) + list(range(0, pref_group)):
            _, _, ib, _, _, fi, _ = self.gd(g)
            if not fi:
                continue
            bm = self.boff(ib)
            for i in range(self.inodes_per_group):
                ino = g * self.inodes_per_group + i + 1
                if ino < self.first_ino:
                    continue
                if not self.b[bm + i // 8] & (1 << (i % 8)):
                    self.b[bm + i // 8] |= 1 << (i % 8)
                    self._adjust_counts(g, dinodes=-1)
                    o = self.ioff(ino)
                    self.b[o:o + self.inode_size] = b"\0" * self.inode_size
                    return ino
        raise Ext2Error("no free inodes")

    def free_inode(self, ino):
        d = self.inode(ino)
        for blk in self.data_blocks(d) + self.meta_blocks(d):
            if blk:
                self.free_block(blk)
        o = d["off"]
        struct.pack_into("<HI", self.b, o + 26, 0, 0)          # links=0, i_blocks=0
        struct.pack_into("<I", self.b, o + 20, self.now)       # dtime
        g, i = divmod(ino - 1, self.inodes_per_group)
        bm = self.boff(self.gd(g)[2])
        if self.b[bm + i // 8] & (1 << (i % 8)):
            self.b[bm + i // 8] &= ~(1 << (i % 8)) & 0xFF
            self._adjust_counts(g, dinodes=1)

    def create_file(self, data, mode=0o775, uid=0, gid=0, group=0):
        ino = self.alloc_inode(group)
        nblk = (len(data) + self.bs - 1) // self.bs
        per = self.bs // 4
        if nblk > 12 + per:
            raise Ext2Error("file too large for this simple writer")
        blocks = []
        for i in range(nblk):
            blk = self.alloc_block(group)
            chunk = data[i * self.bs:(i + 1) * self.bs]
            o = self.boff(blk)
            self.b[o:o + len(chunk)] = chunk
            blocks.append(blk)
        iblock = blocks[:12] + [0] * (12 - min(12, len(blocks))) + [0, 0, 0]
        used = len(blocks)
        if len(blocks) > 12:
            ind = self.alloc_block(group)
            rest = blocks[12:]
            struct.pack_into("<%dI" % len(rest), self.b, self.boff(ind), *rest)
            iblock[12] = ind
            used += 1
        o = self.ioff(ino)
        struct.pack_into("<HHIIIII", self.b, o, self.S_IFREG | mode, uid & 0xFFFF, len(data),
                         self.now, self.now, self.now, 0)
        struct.pack_into("<HHII", self.b, o + 24, gid & 0xFFFF, 1, used * (self.bs // 512), 0)
        struct.pack_into("<15I", self.b, o + 40, *iblock)
        struct.pack_into("<I", self.b, o + 100, int.from_bytes(os.urandom(4), "little"))
        struct.pack_into("<HH", self.b, o + 116 + 4, (uid >> 16) & 0xFFFF, (gid >> 16) & 0xFFFF)
        return ino

    def set_links(self, ino, n):
        struct.pack_into("<H", self.b, self.ioff(ino) + 26, n)


def find_oem(data, start, end):
    """Scan for ext2 superblocks; return an Ext2 for the one holding /vendor/bin/dmenu2.bin."""
    pos = start
    while True:
        i = data.find(b"\x53\xef", pos, end)
        if i < 0:
            return None
        pos = i + 1
        base = i - 0x438
        if base < start:
            continue
        try:
            fs = Ext2(data, base)
        except (Ext2Error, struct.error):
            continue
        if fs.bs > 4096 or base + fs.blocks_count * fs.bs > end:
            continue
        try:
            if fs.lookup("/vendor/bin/dmenu2.bin"):
                return fs
        except (Ext2Error, struct.error, IndexError):
            continue


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    allow_any = "--any-2600plus" in sys.argv
    if not args:
        print(__doc__)
        sys.exit(1)
    src = args[0]
    dst = args[1] if len(args) > 1 else os.path.splitext(src)[0] + "_pacman_usbmenu.img"

    data = bytearray(open(src, "rb").read())
    print("Input : %s (%d bytes)" % (src, len(data)))

    if data[:4] != b"RKFW":
        die("not a Rockchip RKFW update image")
    is_pacman = b"GPIO Key pause" in data   # Pac-Man Edition has an extra PAUSE button
    if PACMAN_ONLY:
        if is_pacman:
            print("Found : Atari 2600+ Pac-Man Edition firmware")
        elif allow_any:
            print("Note  : not a Pac-Man Edition image, continuing (--any-2600plus)")
        else:
            die("this does not look like the 2600+ Pac-Man Edition firmware (no PAUSE button "
                "in its device tree). Use patch_2600plus.py for the regular 2600+, or add --any-2600plus.")
    elif is_pacman:
        print("Note  : this is Pac-Man Edition firmware - patch_2600plus_pacman.py is meant for it, "
              "but the patch is the same, so continuing")
    if hashlib.md5(data[:-32]).hexdigest().encode() != bytes(data[-32:]):
        die("input MD5 does not match - file is damaged or already edited by another tool")
    img_off, img_len = struct.unpack_from("<II", data, 0x21)
    if data[img_off:img_off + 4] != b"RKAF":
        die("RKAF image not found at 0x%x" % img_off)
    print("RKAF  : at 0x%x, %d bytes" % (img_off, img_len))
    print("Checking RKAF checksum (takes a little while)...")
    stored = struct.unpack_from("<I", data, img_off + img_len - 4)[0]
    if rkcrc(data[img_off:img_off + img_len - 4]) != stored:
        die("RKAF checksum mismatch in the input image")

    fs = find_oem(data, img_off, img_off + img_len - 4)
    if not fs:
        die("oem partition (with /vendor/bin/dmenu2.bin) not found")
    oem_end = fs.base + fs.blocks_count * fs.bs
    print("OEM   : ext2 at 0x%x, %d bytes" % (fs.base, oem_end - fs.base))
    before_outside = (hashlib.md5(data[:fs.base]).digest(), hashlib.md5(data[oem_end:img_off + img_len - 4]).digest())

    wrapper = base64.b64decode(WRAPPER_B64)
    usbmenu = base64.b64decode(USBMENU_B64)
    try:
        bindir = fs.lookup("/vendor/bin")
        dmenu2 = fs.lookup("/vendor/bin/dmenu2.bin")
        ref = fs.inode(dmenu2)
        uid, gid = ref["uid"], ref["gid"]
        group = (bindir - 1) // fs.inodes_per_group
        cur = fs.lookup("/vendor/bin/dmenu.bin")
        if not cur:
            die("/vendor/bin/dmenu.bin not found")
        orig = fs.lookup("/vendor/bin/dmenu.bin.orig")
        if orig:
            print("Note  : image is already patched - updating the patch files")
            old_um = fs.lookup("/vendor/bin/usbmenu.bin")
            new_w = fs.create_file(wrapper, 0o775, uid, gid, group)
            fs.set_entry_inode(bindir, "dmenu.bin", new_w)
            fs.free_inode(cur)
            new_u = fs.create_file(usbmenu, 0o775, uid, gid, group)
            if old_um:
                fs.set_entry_inode(bindir, "usbmenu.bin", new_u)
                fs.free_inode(old_um)
            else:
                fs.add_entry(bindir, "usbmenu.bin", new_u)
        else:
            if b"dmenu2.bin" not in fs.read(cur):
                die("unexpected stock dmenu.bin - refusing to patch")
            # Keep Atari's launcher untouched under a new name (same inode).
            fs.add_entry(bindir, "dmenu.bin.orig", cur)
            new_w = fs.create_file(wrapper, 0o775, uid, gid, group)
            fs.set_entry_inode(bindir, "dmenu.bin", new_w)
            new_u = fs.create_file(usbmenu, 0o775, uid, gid, group)
            fs.add_entry(bindir, "usbmenu.bin", new_u)

        # Superblock free totals = sum of the group descriptors (Atari's stock
        # image ships with a stale superblock total; this tidies it).
        tb = sum(fs.gd(g)[4] for g in range(fs.ngroups))
        ti = sum(fs.gd(g)[5] for g in range(fs.ngroups))
        struct.pack_into("<II", data, fs.sb_off + 12, tb, ti)

        # Read everything back through the filesystem to make sure it is right.
        chk = Ext2(data, fs.base)
        if chk.read(chk.lookup("/vendor/bin/dmenu.bin")) != wrapper:
            die("verify failed: dmenu.bin")
        if chk.read(chk.lookup("/vendor/bin/usbmenu.bin")) != usbmenu:
            die("verify failed: usbmenu.bin")
        if b"dmenu2.bin" not in chk.read(chk.lookup("/vendor/bin/dmenu.bin.orig")):
            die("verify failed: dmenu.bin.orig")
        if not chk.lookup("/vendor/bin/dmenu2.bin"):
            die("verify failed: dmenu2.bin")
    except Ext2Error as e:
        die("could not edit the oem partition: %s" % e)

    after_outside = (hashlib.md5(data[:fs.base]).digest(), hashlib.md5(data[oem_end:img_off + img_len - 4]).digest())
    if before_outside != after_outside:
        die("internal error: data outside the oem partition changed")

    print("Fixing RKAF checksum...")
    struct.pack_into("<I", data, img_off + img_len - 4, rkcrc(data[img_off:img_off + img_len - 4]))
    data[-32:] = hashlib.md5(data[:-32]).hexdigest().encode()
    with open(dst, "wb") as f:
        f.write(data)
    print("Output: %s  (md5 %s)" % (dst, hashlib.md5(data).hexdigest()))
    print("Done - payload %s. Flash it with the Atari update tool." % PAYLOAD_VERSION)


if __name__ == "__main__":
    main()
