import hashlib, hmac, secrets, re

def password_hash(password):
    if not 14 <= len(password) <= 256:
        raise ValueError("Password must have 14–256 characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=32768, r=8, p=1, maxmem=64*1024*1024)
    return "scrypt$"+salt.hex()+"$"+digest.hex()

def password_ok(password, encoded):
    if len(password)>256:
        return False
    try:
        method,salt,digest=encoded.split('$')
        if method!='scrypt': return False
        actual=hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=32768,r=8,p=1,maxmem=64*1024*1024)
        return hmac.compare_digest(actual,bytes.fromhex(digest))
    except (ValueError, TypeError):
        return False

def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()

def valid_username(value):
    value=value.strip().lower()
    if not re.fullmatch(r'[a-z0-9][a-z0-9_.-]{2,63}',value):
        raise ValueError('Invalid username')
    return value
