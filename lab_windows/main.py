import ctypes as c
from ctypes import wintypes as w
import subprocess
import sys

MEM_RESERVE, MEM_COMMIT, MEM_RELEASE = 0x2000, 0x1000, 0x8000
PAGE_NOACCESS, PAGE_READONLY, PAGE_READWRITE = 1, 2, 4

class SYSTEM_INFO(c.Structure):
    _fields_ = [('architecture', w.WORD), ('reserved', w.WORD),
                ('page_size', w.DWORD), ('minimum', c.c_void_p),
                ('maximum', c.c_void_p), ('mask', c.c_size_t),
                ('processors', w.DWORD), ('processor_type', w.DWORD),
                ('granularity', w.DWORD), ('level', w.WORD), ('revision', w.WORD)]


def main(mode='normal'):
    k = c.WinDLL('kernel32', use_last_error=True)
    k.GetSystemInfo.argtypes = [c.POINTER(SYSTEM_INFO)]
    k.GetSystemInfo.restype = None
    k.VirtualAlloc.argtypes = [c.c_void_p, c.c_size_t, w.DWORD, w.DWORD]
    k.VirtualAlloc.restype = c.c_void_p
    k.VirtualProtect.argtypes = [c.c_void_p, c.c_size_t, w.DWORD, c.POINTER(w.DWORD)]
    k.VirtualProtect.restype = w.BOOL
    k.VirtualFree.argtypes = [c.c_void_p, c.c_size_t, w.DWORD]
    k.VirtualFree.restype = w.BOOL
    info = SYSTEM_INFO()
    k.GetSystemInfo(c.byref(info))
    size = info.page_size
    print(f'Размер страницы: {size} байт', flush=True)
    p = k.VirtualAlloc(None, size * 2, MEM_RESERVE, PAGE_NOACCESS)
    if not p:
        raise c.WinError(c.get_last_error())
    try:
        print(f'MEM_RESERVE: {hex(p)}, {size * 2} байт', flush=True)
        if mode == 'reserve':
            print('Попытка записи в зарезервированную память...', flush=True)
            c.memset(p, 65, 1)
        if not k.VirtualAlloc(p, size * 2, MEM_COMMIT, PAGE_READONLY):
            raise c.WinError(c.get_last_error())
        print('MEM_COMMIT: PAGE_READONLY', flush=True)
        print('Первый байт:', c.c_ubyte.from_address(p).value, flush=True)
        if mode == 'readonly':
            print('Попытка записи в PAGE_READONLY...', flush=True)
            c.memset(p, 66, 1)
        old = w.DWORD()
        if not k.VirtualProtect(p, size * 2, PAGE_READWRITE, c.byref(old)):
            raise c.WinError(c.get_last_error())
        print('Защита изменена на PAGE_READWRITE')
        c.memset(p, ord('X'), 1)
        print('Прочитанное значение:', c.c_char.from_address(p).value.decode())
    finally:
        if not k.VirtualFree(p, 0, MEM_RELEASE):
            raise c.WinError(c.get_last_error())
        print('Память освобождена.')

if __name__ == '__main__':
    if sys.platform != 'win32':
        sys.exit('Требуется Windows.')
    mode = sys.argv[1] if len(sys.argv) > 1 else 'normal'
    if mode == 'test':
        for test in ('reserve', 'readonly'):
            print(f'\n--- Эксперимент: {test} ---', flush=True)
            result = subprocess.run([sys.executable, '-u', __file__, test])
            print(f'Код завершения: {result.returncode} (0x{result.returncode & 0xffffffff:08X})', flush=True)
    else:
        main(mode)
