"""Build a vbaProject.bin from VBA source, per [MS-OVBA] and [MS-CFB].

The project is written with _VBA_PROJECT version 0xFFFF (no compiled performance cache), which tells
Excel to compile the modules from their source text on first open -- the same approach EPPlus uses
to create macro workbooks without Office installed.
"""
import struct, uuid, random

# ------------------------------------------------------------- MS-OVBA compression
def _copy_token_help(diff):
    bit_count = 4
    while (1 << bit_count) < diff:
        bit_count += 1
    bit_count = max(bit_count, 4)
    length_mask = 0xFFFF >> bit_count
    max_len = length_mask + 3
    return bit_count, length_mask, max_len

def _compress_chunk(data, start, end):
    out = bytearray()
    pos = start
    while pos < end:
        flag_pos = len(out); out.append(0); flag = 0
        for bit in range(8):
            if pos >= end:
                break
            diff = pos - start
            best_len, best_off = 0, 0
            if diff > 0:
                bit_count, length_mask, max_len = _copy_token_help(diff)
                max_len = min(max_len, end - pos)
                cand = pos - 1
                while cand >= start:
                    l = 0
                    while l < max_len and data[cand + l] == data[pos + l]:
                        l += 1
                    if l > best_len:
                        best_len, best_off = l, pos - cand
                    cand -= 1
            if best_len >= 3:
                bit_count, length_mask, max_len = _copy_token_help(diff)
                token = ((best_off - 1) << (16 - bit_count)) | (best_len - 3)
                out += struct.pack("<H", token)
                flag |= 1 << bit
                pos += best_len
            else:
                out.append(data[pos]); pos += 1
        out[flag_pos] = flag
    return bytes(out)

def compress(data: bytes) -> bytes:
    out = bytearray(b"\x01")
    if not data:
        return bytes(out)
    for start in range(0, max(len(data), 1), 4096):
        end = min(start + 4096, len(data))
        comp = _compress_chunk(data, start, end)
        if len(comp) <= 4094 or end - start < 4096:
            if len(comp) > 4094:      # cannot happen for a short final chunk of normal text
                raise ValueError("chunk too large")
            out += struct.pack("<H", 0xB000 | (len(comp) + 2 - 3)) + comp
        else:                          # raw chunk: exactly 4096 bytes
            out += struct.pack("<H", 0x3000 | (4096 + 2 - 3)) + data[start:end]
    return bytes(out)

# ------------------------------------------------------------- project encryption (CMG/DPB/GC)
def _encrypt(project_id: str, data: bytes) -> str:
    seed = random.randint(0, 255)
    version = 2
    project_key = sum(project_id.encode("ascii")) & 0xFF
    version_enc = seed ^ version
    key_enc = seed ^ project_key
    out = [seed, version_enc, key_enc]
    unenc1, enc1, enc2 = project_key, key_enc, version_enc
    ignored = (seed & 6) // 2
    for _ in range(ignored):
        temp = 0
        b = temp ^ ((enc2 + unenc1) & 0xFF)
        out.append(b); enc2, enc1, unenc1 = enc1, b, temp
    for byte in struct.pack("<I", len(data)) + data:
        b = byte ^ ((enc2 + unenc1) & 0xFF)
        out.append(b); enc2, enc1, unenc1 = enc1, b, byte
    return "".join(f"{v:02X}" for v in out)

# ------------------------------------------------------------- dir stream
def _rec(rid, payload=b""):
    return struct.pack("<HI", rid, len(payload)) + payload

def _dir_stream(modules, codepage=1252):
    enc = lambda s: s.encode("cp1252")
    u16 = lambda s: s.encode("utf-16-le")
    d = bytearray()
    d += _rec(0x0001, struct.pack("<I", 1))            # SYSKIND win32
    d += _rec(0x0002, struct.pack("<I", 0x409))        # LCID
    d += _rec(0x0014, struct.pack("<I", 0x409))        # LCIDINVOKE
    d += _rec(0x0003, struct.pack("<H", codepage))     # CODEPAGE
    d += _rec(0x0004, enc("VBAProject"))               # NAME
    d += _rec(0x0005) + _rec(0x0040)                   # DOCSTRING (+unicode)
    d += _rec(0x0006) + _rec(0x003D)                   # HELPFILEPATH 1 & 2
    d += _rec(0x0007, struct.pack("<I", 0))            # HELPCONTEXT
    d += _rec(0x0008, struct.pack("<I", 0))            # LIBFLAGS
    d += struct.pack("<HIIH", 0x0009, 4, 1, 0)        # VERSION (reserved=4, major, minor)
    d += _rec(0x000C) + _rec(0x003C)                   # CONSTANTS (+unicode)
    # reference: stdole
    libid = "*\\G{00020430-0000-0000-C000-000000000046}#2.0#0#C:\\Windows\\System32\\stdole2.tlb#OLE Automation"
    d += _rec(0x0016, enc("stdole")) + _rec(0x003E, u16("stdole"))
    lb = enc(libid)
    d += struct.pack("<HI", 0x000D, 4 + len(lb) + 4 + 2) + struct.pack("<I", len(lb)) + lb + struct.pack("<IH", 0, 0)
    # modules
    d += _rec(0x000F, struct.pack("<H", len(modules)))
    d += _rec(0x0013, struct.pack("<H", 0xFFFF))
    for name, kind, _src in modules:
        d += _rec(0x0019, enc(name)) + _rec(0x0047, u16(name))
        d += _rec(0x001A, enc(name)) + _rec(0x0032, u16(name))
        d += _rec(0x001C) + _rec(0x0048)
        d += _rec(0x0031, struct.pack("<I", 0))        # text offset 0 (no performance cache)
        d += _rec(0x001E, struct.pack("<I", 0))
        d += _rec(0x002C, struct.pack("<H", 0xFFFF))
        d += _rec(0x0021 if kind == "std" else 0x0022)
        d += struct.pack("<HI", 0x002B, 0)
    d += struct.pack("<HI", 0x0010, 0)
    return bytes(d)

DOC_ATTR = {
    "workbook": '0{00020819-0000-0000-C000-000000000046}',
    "sheet": '0{00020820-0000-0000-C000-000000000046}',
}

def _module_source(name, kind, body):
    lines = [f'Attribute VB_Name = "{name}"']
    if kind != "std":
        lines += [f'Attribute VB_Base = "{DOC_ATTR[kind]}"', "Attribute VB_GlobalNameSpace = False",
                  "Attribute VB_Creatable = False", "Attribute VB_PredeclaredId = True",
                  "Attribute VB_Exposed = True", "Attribute VB_TemplateDerived = False",
                  "Attribute VB_Customizable = True"]
    text = "\r\n".join(lines) + "\r\n" + body.replace("\r\n", "\n").replace("\n", "\r\n")
    if not text.endswith("\r\n"):
        text += "\r\n"
    return text.encode("cp1252")

def _project_stream(modules, project_id):
    lines = [f'ID="{project_id}"']
    for name, kind, _ in modules:
        if kind != "std":
            lines.append(f"Document={name}/&H00000000")
    for name, kind, _ in modules:
        if kind == "std":
            lines.append(f"Module={name}")
    lines += ['Name="VBAProject"', 'HelpContextID="0"', 'VersionCompatible32="393222000"',
              f'CMG="{_encrypt(project_id, bytes(4))}"', f'DPB="{_encrypt(project_id, bytes(1))}"',
              f'GC="{_encrypt(project_id, bytes([0xFF]))}"', "",
              "[Host Extender Info]", "&H00000001={3832D640-CF90-11CF-8E43-00A0C911005A};VBE;&H00000000", "",
              "[Workspace]"]
    for name, kind, _ in modules:
        lines.append(f"{name}=0, 0, 0, 0, C")
    return ("\r\n".join(lines) + "\r\n").encode("cp1252")

def _projectwm(modules):
    out = bytearray()
    for name, _, _ in modules:
        out += name.encode("cp1252") + b"\x00" + name.encode("utf-16-le") + b"\x00\x00"
    return bytes(out) + b"\x00\x00"

# ------------------------------------------------------------- MS-CFB writer
FREESECT, ENDOFCHAIN, FATSECT, NOSTREAM = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD, 0xFFFFFFFF
SEC, MINI, CUTOFF = 512, 64, 4096

class _Node:
    def __init__(self, name, kind, data=b""):
        self.name, self.kind, self.data, self.children = name, kind, data, []
        self.left = self.right = self.child = NOSTREAM
        self.start, self.size = ENDOFCHAIN, 0

def _key(n):
    return (len(n.name), n.name.upper())

def _build_tree(nodes):
    """Balanced BST over sorted siblings; returns root id."""
    if not nodes:
        return NOSTREAM
    nodes = sorted(nodes, key=_key)
    mid = len(nodes) // 2
    root = nodes[mid]
    root.left = _build_tree(nodes[:mid])
    root.right = _build_tree(nodes[mid + 1:])
    return root.id

def write_cfb(tree):
    """tree: _Node root with children (storages/streams)."""
    flat = []
    def walk(n):
        n.id = len(flat); flat.append(n)
        for c in n.children:
            walk(c)
    walk(tree)
    for n in flat:
        if n.kind in (1, 5):
            n.child = _build_tree(n.children)
    streams = [n for n in flat if n.kind == 2]
    mini = bytearray(); minifat = []
    big = []
    for s in streams:
        s.size = len(s.data)
        if s.size == 0:
            s.start = ENDOFCHAIN
        elif s.size < CUTOFF:
            s.start = len(mini) // MINI
            nsec = (s.size + MINI - 1) // MINI
            for k in range(nsec):
                minifat.append(s.start + k + 1 if k < nsec - 1 else ENDOFCHAIN)
            mini += s.data + b"\x00" * (nsec * MINI - s.size)
        else:
            big.append(s)
    nsec = lambda nbytes: (nbytes + SEC - 1) // SEC
    dir_bytes = 128 * len(flat)
    n_dir = nsec(dir_bytes)
    n_minifat = nsec(4 * len(minifat))
    n_ministream = nsec(len(mini))
    n_big = sum(nsec(len(s.data)) for s in big)
    n_fat = 1
    while True:
        total = n_fat + n_dir + n_minifat + n_ministream + n_big
        if n_fat * (SEC // 4) >= total:
            break
        n_fat += 1
    assert n_fat <= 109
    fat = [FREESECT] * (n_fat * (SEC // 4))
    cur = 0
    def chain(count):
        nonlocal cur
        start = cur
        for k in range(count):
            fat[cur] = cur + 1 if k < count - 1 else ENDOFCHAIN
            cur += 1
        return start if count else ENDOFCHAIN
    fat_secs = list(range(n_fat))
    for k in fat_secs:
        fat[k] = FATSECT
    cur = n_fat
    dir_start = chain(n_dir)
    minifat_start = chain(n_minifat)
    mini_start = chain(n_ministream)
    for s in big:
        s.start = chain(nsec(len(s.data)))
    tree.start = mini_start if len(mini) else ENDOFCHAIN
    tree.size = len(mini)
    # header
    h = bytearray()
    h += bytes.fromhex("D0CF11E0A1B11AE1") + bytes(16)
    h += struct.pack("<HHHHH", 0x003E, 0x0003, 0xFFFE, 9, 6) + bytes(6)
    h += struct.pack("<IIIIIIIII", 0, n_fat, dir_start, 0, CUTOFF,
                     minifat_start if n_minifat else ENDOFCHAIN, n_minifat, ENDOFCHAIN, 0)
    difat = fat_secs + [FREESECT] * (109 - n_fat)
    h += struct.pack("<109I", *difat)
    assert len(h) == 512
    # directory
    d = bytearray()
    for n in flat:
        nm = n.name.encode("utf-16-le") + b"\x00\x00"
        e = nm + bytes(64 - len(nm))
        e += struct.pack("<HBB", len(nm), n.kind, 1)
        e += struct.pack("<III", n.left, n.right, n.child)
        e += bytes(16) + struct.pack("<I", 0) + bytes(16)
        e += struct.pack("<IQ", n.start if (n.kind == 2 or n.kind == 5) else 0,
                         n.size if (n.kind == 2 or n.kind == 5) else 0)
        assert len(e) == 128
        d += e
    while len(d) % SEC:
        d += bytes(64) + struct.pack("<HBB", 0, 0, 0) + struct.pack("<III", NOSTREAM, NOSTREAM, NOSTREAM) + bytes(16 + 4 + 16 + 4 + 8)
    out = bytearray(h)
    out += struct.pack(f"<{len(fat)}I", *fat)
    out += d
    mf = struct.pack(f"<{len(minifat)}I", *minifat) if minifat else b""
    out += mf + b"\xff" * (n_minifat * SEC - len(mf))
    out += mini + bytes(n_ministream * SEC - len(mini))
    for s in big:
        out += s.data + bytes(nsec(len(s.data)) * SEC - len(s.data))
    return bytes(out)

# ------------------------------------------------------------- public API
def build_vba_project(modules):
    """modules: list of (name, kind, body) with kind in {"workbook","sheet","std"}."""
    project_id = "{" + str(uuid.uuid4()).upper() + "}"
    root = _Node("Root Entry", 5)
    vba = _Node("VBA", 1)
    vba.children.append(_Node("_VBA_PROJECT", 2, bytes([0xCC, 0x61, 0xFF, 0xFF, 0x00, 0x00, 0x00])))
    vba.children.append(_Node("dir", 2, compress(_dir_stream(modules))))
    for name, kind, body in modules:
        vba.children.append(_Node(name, 2, compress(_module_source(name, kind, body))))
    root.children += [vba, _Node("PROJECT", 2, _project_stream(modules, project_id)),
                      _Node("PROJECTwm", 2, _projectwm(modules))]
    return write_cfb(root)

if __name__ == "__main__":
    mods = [("ThisWorkbook", "workbook", ""), ("Sheet1", "sheet", ""),
            ("Module1", "std", 'Sub Hello()\n    MsgBox "Hello"\nEnd Sub\n' * 300)]
    open("/home/claude/xl/test_vba.bin", "wb").write(build_vba_project(mods))
