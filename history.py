import json
import os
from datetime import datetime
from hashlib import pbkdf2_hmac
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag


class History:
    """小型实验记录。每次写入重新加密整个文件，原子替换。"""
    def __init__(self, path, password, role, create=False):
        self.path = path
        self.aad = b'CHAT1-' + role.encode()
        data = None if create and not path.exists() else path.read_bytes()
        self.salt = os.urandom(16) if data is None else data[:16]
        key = pbkdf2_hmac('sha256', password.encode(), self.salt, 600000, 32)
        self.cipher = AESGCM(key)
        self.rows = []
        if data is None:
            self.save()
        else:
            try:
                raw = self.cipher.decrypt(data[16:28], data[28:], self.aad)
                self.rows = json.loads(raw)
            except (InvalidTag, ValueError):
                raise ValueError('口令错误或记录已损坏') from None

    def save(self):
        nonce = os.urandom(12)
        raw = json.dumps(self.rows, ensure_ascii=False).encode()
        temp = self.path.with_suffix('.tmp')
        temp.write_bytes(self.salt + nonce + self.cipher.encrypt(nonce, raw, self.aad))
        temp.replace(self.path)

    def add(self, who, message):
        self.rows.append([datetime.now().isoformat(timespec='seconds'), who, message])
        self.save()
