"""Encrypt saved account data for the current Windows user using DPAPI."""
import ctypes
import json
import os
import tempfile
from ctypes import wintypes
from pathlib import Path


class _Blob(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('data', ctypes.POINTER(ctypes.c_byte))]


def _transform(data, decrypt=False):
    if os.name != 'nt':
        raise OSError('Windows DPAPI is required')
    crypto = ctypes.WinDLL('crypt32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel.LocalFree.restype = wintypes.HLOCAL
    buf = ctypes.create_string_buffer(data, len(data))
    incoming = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte)))
    outgoing = _Blob()
    common = [ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.c_void_p,
              ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob)]
    fn = crypto.CryptUnprotectData if decrypt else crypto.CryptProtectData
    fn.argtypes = common
    fn.restype = wintypes.BOOL
    if not fn(ctypes.byref(incoming), None, None, None, None, 0x1, ctypes.byref(outgoing)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(outgoing.data, outgoing.size)
    finally:
        kernel.LocalFree(outgoing.data)


def default_path():
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'CampusWifiAssistant' / 'credentials.bin'


def save(values, path=None):
    path = Path(path) if path is not None else default_path()
    ciphertext = _transform(json.dumps(values, ensure_ascii=False).encode('utf-8'))
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='credential-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as file:
            file.write(ciphertext)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load(path=None):
    path = Path(path) if path is not None else default_path()
    if not path.exists():
        return None
    result = json.loads(_transform(path.read_bytes(), decrypt=True).decode('utf-8'))
    if not isinstance(result, dict) or not all(isinstance(result.get(k), str) for k in ('account', 'operator', 'password')):
        raise ValueError('Saved credentials are invalid')
    return result


def clear(path=None):
    path = Path(path) if path is not None else default_path()
    path.unlink(missing_ok=True)
