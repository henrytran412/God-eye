"""Restricted, stdlib-only loader for the project's mmdet3d output pickles (no torch or numpy)."""
import pickle, io, zipfile, struct, collections, codecs
FMT = {"FloatStorage": ("f", 4), "DoubleStorage": ("d", 8), "LongStorage": ("q", 8), "IntStorage": ("i", 4)}
class Tag:
    def __init__(s, n): s.n = n
class Obj:
    def __init__(s, *a, **k): pass
    def __setstate__(s, st): s.__dict__.update(st if isinstance(st, dict) else {"state": st})
class Arr:
    def __setstate__(s, st): s.shape, s.dt, s.raw = st[1], st[2], st[4]
    def tolist(s):
        c = {"f4": "f", "f8": "d", "i8": "q", "i4": "i"}[s.dt.code]
        n = 1
        for q in s.shape: n *= q
        return list(struct.unpack("<%d%s" % (n, c), s.raw))
class DT:
    def __init__(s, code, *a): s.code = code
    def __setstate__(s, st): pass
def rebuild(storage, off, size, stride, *a):
    if len(size) == 0: return storage[off]
    if len(size) == 1: return [storage[off + i*stride[0]] for i in range(size[0])]
    return [rebuild(storage, off + i*stride[0], size[1:], stride[1:]) for i in range(size[0])]
class Inner(pickle.Unpickler):
    read = None
    def find_class(s, m, n):
        if m.startswith("torch") and n in FMT: return Tag(n)
        if (m, n) == ("collections", "OrderedDict"): return collections.OrderedDict
        raise pickle.UnpicklingError(f"blocked {m}.{n}")
def storage_from_bytes(b):
    if b[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(b)); root = [n for n in z.namelist() if n.endswith("data.pkl")][0][:-8]
        def pl(p): c, w = FMT[p[1].n]; r = z.read(root + "data/" + p[2]); return list(struct.unpack("<%d%s" % (len(r)//w, c), r))
        u = Inner(io.BytesIO(z.read(root + "data.pkl"))); u.persistent_load = pl; return u.load()
    f = io.BytesIO(b); info = {}
    for _ in range(3): Inner(f).load()                       # magic, protocol, sys_info
    def pl(p): info[p[2]] = p[1].n; return ("ref", p[2])
    u = Inner(f); u.persistent_load = pl; obj = u.load(); keys = Inner(f).load(); data = {}
    for k in keys:
        c, w = FMT[info[k]]; n = struct.unpack("<q", f.read(8))[0]; data[k] = list(struct.unpack("<%d%s" % (n, c), f.read(n*w)))
    return data[obj[1]]
OK = {("mmdet3d.core.bbox.structures.lidar_box3d", "LiDARInstance3DBoxes"): Obj, ("torch._utils", "_rebuild_tensor_v2"): rebuild,
      ("torch.storage", "_load_from_bytes"): storage_from_bytes, ("_codecs", "encode"): codecs.encode,
      ("collections", "OrderedDict"): collections.OrderedDict, ("numpy.core.multiarray", "_reconstruct"): lambda *a: Arr(),
      ("numpy", "ndarray"): Arr, ("numpy", "dtype"): DT}
class Outer(pickle.Unpickler):
    def find_class(s, m, n):
        if (m, n) in OK: return OK[m, n]
        raise pickle.UnpicklingError(f"blocked {m}.{n}")
def load(path, tokens=False):
    out, TOK = [], []
    for r in Outer(open(path, "rb")).load():
        TOK.append((r.get("metas") or {}).get("token"))
        lst = lambda v: v.tolist() if isinstance(v, Arr) else v
        out.append((r["boxes_3d"].__dict__["tensor"], lst(r["scores_3d"]), lst(r["labels_3d"])))
    return (out, TOK) if tokens else out
