import base64,hashlib,hmac,json,os
from cryptography.fernet import Fernet
from .config import settings
def fernet():
    key=settings.paper_encryption_key or Fernet.generate_key().decode()
    return Fernet(key.encode() if isinstance(key,str) else key)
def encrypt_paper(data:dict)->str: return fernet().encrypt(json.dumps(data).encode()).decode()
def decrypt_paper(blob:str)->dict: return json.loads(fernet().decrypt(blob.encode()))
def offline_token(paper_id:str,centre:str,release_epoch:int,secret:str)->str:
    # Compact centre-bound authorization token. Does not contain the paper itself.
    raw=f"{paper_id}|{centre}|{release_epoch}".encode()
    sig=hmac.new(secret.encode(),raw,hashlib.sha256).digest()[:16]
    token=base64.urlsafe_b64encode(raw+b"|"+sig).decode().rstrip("=")
    if len(token.encode())>200: raise ValueError("Offline token exceeds 200 bytes")
    return token
def verify_offline_token(token:str,secret:str,centre:str,now_epoch:int):
    raw=base64.urlsafe_b64decode(token+"="*((4-len(token)%4)%4))
    body,sig=raw.rsplit(b"|",1)
    expected=hmac.new(secret.encode(),body,hashlib.sha256).digest()[:16]
    if not hmac.compare_digest(sig,expected): return False
    paper,token_centre,release=body.decode().split("|")
    return token_centre==centre and now_epoch>=int(release)
