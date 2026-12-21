"""RFC 6238 TOTP, 6 digits, 30 seconds; encrypt stored seeds with Fernet."""
import base64, hashlib, hmac, secrets, struct, time
from cryptography.fernet import Fernet, InvalidToken

def new_seed():
    return base64.b32encode(secrets.token_bytes(20)).decode('ascii')

def code_at(seed, step):
    key=base64.b32decode(seed,casefold=True)
    digest=hmac.new(key,struct.pack('>Q',step),hashlib.sha1).digest()
    off=digest[-1]&15
    return str((struct.unpack('>I',digest[off:off+4])[0]&0x7fffffff)%1000000).zfill(6)

def matching_step(seed, code, now=None, last=-1):
    if len(code)!=6 or not code.isascii() or not code.isdigit():return None
    step=int(time.time() if now is None else now)//30
    for candidate in (step,step-1,step+1):
        if candidate>=0 and candidate>last and hmac.compare_digest(code_at(seed,candidate),code):
            return candidate
    return None

def cipher(key):
    return Fernet(key.encode('ascii'))

def encrypt_seed(box,seed):
    return box.encrypt(seed.encode('ascii')).decode('ascii')

def decrypt_seed(box,encrypted):
    try:return box.decrypt(encrypted.encode('ascii')).decode('ascii')
    except (InvalidToken,ValueError,TypeError):return None
