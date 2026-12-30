"""SHA-256 of the package, plus a check of the SHA-1 stored in its last 32 bytes."""
import hashlib, json, os, sys
p = sys.argv[1]; n = os.path.getsize(p); a = hashlib.sha256(); b = hashlib.sha1()
with open(p, "rb") as f:
    left = n
    while left:
        d = f.read(min(1 << 24, left)); a.update(d)
        pos = n - left; b.update(d[:max(0, n - 32 - pos)]); left -= len(d)
    f.seek(n - 32); tail = f.read()
r = {"size": n, "sha256": a.hexdigest(), "sha1_body": b.hexdigest(), "sha1_stored": tail[:20].hex()}
r["intact"] = r["sha1_body"] == r["sha1_stored"]
json.dump(r, open(sys.argv[2], "w"), indent=1); print(r)
