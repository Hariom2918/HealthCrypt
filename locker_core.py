"""
locker_core.py - Cryptographic core of the AES-256 File Encryption Locker (PBA 2).

Locked file layout (all lengths in bytes):

    +--------+--------+--------+---------------------+---------+
    | MAGIC  |  SALT  |   IV   |     CIPHERTEXT      |   TAG   |
    |   8    |   16   |   16   |  multiple of 16     |   32    |
    +--------+--------+--------+---------------------+---------+

    key material = PBKDF2-HMAC-SHA256(password, SALT, 200_000 iterations, 64 bytes)
        enc_key = first 32 bytes  -> AES-256 key
        mac_key = last  32 bytes  -> HMAC-SHA256 key

    plaintext  = len(name) [2 bytes, big-endian] || name (UTF-8) || file bytes
    CIPHERTEXT = AES-256-CBC(enc_key, IV, PKCS7-pad(plaintext))
    TAG        = HMAC-SHA256(mac_key, MAGIC || SALT || IV || CIPHERTEXT)   (encrypt-then-MAC)
"""

import os
import struct

from Crypto.Cipher import AES
from Crypto.Hash import HMAC, SHA256
from Crypto.Protocol.KDF import PBKDF2
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad

MAGIC = b"HCRYPTv1"              # identifies our locked-file format (8 bytes)
SALT_LEN = 16
IV_LEN = AES.block_size          # 16
TAG_LEN = 32                     # SHA-256 output
KDF_ITERATIONS = 200_000
LOCKED_EXT = ".locked"


class LockerError(Exception):
    """Raised for wrong password, tampered file or unknown format."""


# ----------------------------------------------------------------- key derivation
def derive_keys(password: str, salt: bytes):
    """Stretch a human password into an AES-256 key and a separate HMAC key."""
    if not password:
        raise LockerError("Password cannot be empty.")
    material = PBKDF2(password.encode("utf-8"), salt, dkLen=64,
                      count=KDF_ITERATIONS, hmac_hash_module=SHA256)
    return material[:32], material[32:]


def password_strength(password: str) -> str:
    """Very small helper for the GUI: Weak / Medium / Strong."""
    score = 0
    score += len(password) >= 8
    score += len(password) >= 12
    score += any(c.islower() for c in password) and any(c.isupper() for c in password)
    score += any(c.isdigit() for c in password)
    score += any(not c.isalnum() for c in password)
    return "Weak" if score <= 2 else "Medium" if score <= 3 else "Strong"


# ----------------------------------------------------------------- bytes level
def encrypt_bytes(data: bytes, password: str, filename: str = "") -> bytes:
    salt = get_random_bytes(SALT_LEN)
    iv = get_random_bytes(IV_LEN)
    enc_key, mac_key = derive_keys(password, salt)

    name = filename.encode("utf-8")[:65535]
    plaintext = struct.pack(">H", len(name)) + name + data

    ciphertext = AES.new(enc_key, AES.MODE_CBC, iv).encrypt(pad(plaintext, AES.block_size))

    header = MAGIC + salt + iv
    tag = HMAC.new(mac_key, header + ciphertext, digestmod=SHA256).digest()
    return header + ciphertext + tag


def decrypt_bytes(blob: bytes, password: str):
    """Returns (original_filename, original_bytes)."""
    min_len = len(MAGIC) + SALT_LEN + IV_LEN + AES.block_size + TAG_LEN
    if len(blob) < min_len or not blob.startswith(MAGIC):
        raise LockerError("This is not a file locked by this app.")

    p = len(MAGIC)
    salt = blob[p:p + SALT_LEN]; p += SALT_LEN
    iv = blob[p:p + IV_LEN];     p += IV_LEN
    ciphertext = blob[p:-TAG_LEN]
    tag = blob[-TAG_LEN:]

    enc_key, mac_key = derive_keys(password, salt)

    # 1) authenticate BEFORE decrypting (constant-time compare inside verify)
    try:
        HMAC.new(mac_key, blob[:-TAG_LEN], digestmod=SHA256).verify(tag)
    except ValueError:
        raise LockerError("Wrong password, or the file has been tampered with.")

    # 2) decrypt
    plaintext = unpad(AES.new(enc_key, AES.MODE_CBC, iv).decrypt(ciphertext), AES.block_size)
    (name_len,) = struct.unpack(">H", plaintext[:2])
    name = plaintext[2:2 + name_len].decode("utf-8")
    return name, plaintext[2 + name_len:]


# ----------------------------------------------------------------- file level
def lock_file(path: str, password: str, out_dir: str = None) -> str:
    with open(path, "rb") as f:
        data = f.read()
    blob = encrypt_bytes(data, password, os.path.basename(path))
    out_dir = out_dir or os.path.dirname(os.path.abspath(path))
    out_path = os.path.join(out_dir, os.path.basename(path) + LOCKED_EXT)
    with open(out_path, "wb") as f:
        f.write(blob)
    return out_path


def unlock_file(locked_path: str, password: str, out_dir: str = None) -> str:
    with open(locked_path, "rb") as f:
        blob = f.read()
    name, data = decrypt_bytes(blob, password)
    out_dir = out_dir or os.path.dirname(os.path.abspath(locked_path))
    base, ext = os.path.splitext(name or "unlocked_file")
    out_path = os.path.join(out_dir, f"{base}_unlocked{ext}")
    with open(out_path, "wb") as f:
        f.write(data)
    return out_path


# ----------------------------------------------------------------- ECB vs CBC demo
def ecb_vs_cbc_images(image, password: str = "demo-key"):
    """
    Encrypt the raw RGB pixels of a PIL image with AES-256-ECB and AES-256-CBC
    (same key) and rebuild images from the ciphertext bytes.
    Returns (original_rgb, ecb_image, cbc_image, stats_dict).
    """
    from PIL import Image

    img = image.convert("RGB")
    raw = img.tobytes()
    key, _ = derive_keys(password, b"ECBvsCBC-demo-01")   # fixed salt: demo only
    padded = pad(raw, AES.block_size)

    ecb_ct = AES.new(key, AES.MODE_ECB).encrypt(padded)
    cbc_ct = AES.new(key, AES.MODE_CBC, get_random_bytes(16)).encrypt(padded)

    def to_img(ct):
        return Image.frombytes("RGB", img.size, ct[:len(raw)])

    def repeated_block_ratio(ct):
        blocks = [ct[i:i + 16] for i in range(0, len(ct), 16)]
        return 1 - len(set(blocks)) / len(blocks)

    stats = {
        "blocks": len(padded) // 16,
        "ecb_unique": len({ecb_ct[i:i + 16] for i in range(0, len(ecb_ct), 16)}),
        "cbc_unique": len({cbc_ct[i:i + 16] for i in range(0, len(cbc_ct), 16)}),
        "ecb_repeat_pct": 100 * repeated_block_ratio(ecb_ct),
        "cbc_repeat_pct": 100 * repeated_block_ratio(cbc_ct),
    }
    return img, to_img(ecb_ct), to_img(cbc_ct), stats


def make_sample_image(path: str, size=(256, 256)):
    """Draw a two-tone medicine capsule and two tablets in large flat colours: ideal for showing ECB leakage."""
    from PIL import Image, ImageDraw
    W, H = size
    k = W / 256
    img = Image.new("RGB", size, (240, 248, 245))
    d = ImageDraw.Draw(img)
    # capsule, drawn flat on its own layer, then rotated onto a diagonal
    cw, ch = int(200 * k), int(76 * k)
    cap = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cap)
    cd.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=ch // 2, fill=(19, 140, 130, 255))
    cd.rounded_rectangle([cw // 2, 0, cw - 1, ch - 1], radius=ch // 2, fill=(245, 165, 36, 255))
    cd.rectangle([cw // 2, 0, cw // 2 + ch // 2, ch - 1], fill=(245, 165, 36, 255))
    cap = cap.rotate(40, expand=True, resample=Image.NEAREST)
    img.paste(cap, ((W - cap.width) // 2, (H - cap.height) // 2), cap)
    # two round tablets with a score line, in the empty corners
    for cx, cy in ((52, 52), (204, 204)):
        r = int(30 * k)
        cx, cy = int(cx * k), int(cy * k)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255), outline=(30, 60, 90), width=int(5 * k))
        d.line([cx - r + 8, cy, cx + r - 8, cy], fill=(30, 60, 90), width=int(5 * k))
    img.save(path)
    return path
