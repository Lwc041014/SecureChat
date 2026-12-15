"""为实验生成独立身份。CA 私钥只在初始化过程中存在。"""
import ssl
from datetime import datetime, timedelta, timezone
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID as EKU, NameOID

ROOT = Path(__file__).resolve().parent


def initialize(root=ROOT):
    folder = root / 'certs'
    folder.mkdir(mode=0o700)
    now = datetime.now(timezone.utc)
    ca = ec.generate_private_key(ec.SECP256R1())

    def name(label):
        return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, label)])

    for role in ('ca', 'server', 'client'):
        is_ca = role == 'ca'
        key = ca if is_ca else ec.generate_private_key(ec.SECP256R1())
        builder = (x509.CertificateBuilder()
                   .subject_name(name(role)).issuer_name(name('ca'))
                   .public_key(key.public_key())
                   .serial_number(x509.random_serial_number())
                   .not_valid_before(now - timedelta(minutes=5))
                   .not_valid_after(now + timedelta(days=365))
                   .add_extension(x509.BasicConstraints(is_ca, None), True)
                   .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), False)
                   .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca.public_key()), False)
                   .add_extension(x509.KeyUsage(True, False, False, False, False,
                                                is_ca, is_ca, False, False), True))
        if not is_ca:
            purpose = EKU.SERVER_AUTH if role == 'server' else EKU.CLIENT_AUTH
            builder = builder.add_extension(x509.ExtendedKeyUsage([purpose]), False)
            builder = builder.add_extension(x509.SubjectAlternativeName(
                [x509.DNSName(role + '.chat.test')]), False)
            path = folder / (role + '.key')
            path.touch(mode=0o600)
            path.write_bytes(key.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8,
                                               ser.NoEncryption()))
        (folder / (role + '.pem')).write_bytes(builder.sign(ca, hashes.SHA256()).public_bytes(ser.Encoding.PEM))


def context(role, root=ROOT):
    folder = root / 'certs'
    protocol = ssl.PROTOCOL_TLS_SERVER if role == 'server' else ssl.PROTOCOL_TLS_CLIENT
    ctx = ssl.SSLContext(protocol)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_verify_locations(str(folder / 'ca.pem'))
    ctx.load_cert_chain(str(folder / (role + '.pem')), str(folder / (role + '.key')))
    return ctx
