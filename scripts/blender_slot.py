"""One offline Blender at a time across Atelier workspaces of the same user."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time


def _try_lock(path):
    """Return an owned file descriptor, or None only for lock contention."""
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes as w
        import msvcrt

        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = (w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE)
        create.restype = w.HANDLE
        # GENERIC_WRITE, no sharing, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL.
        handle = create(str(path), 0x40000000, 0, None, 4, 0x80, None)
        if handle == ctypes.c_void_p(-1).value:
            error = ctypes.get_last_error()
            if error == 32:  # ERROR_SHARING_VIOLATION
                return None
            raise ctypes.WinError(error)
        try:
            return msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_NOINHERIT)
        except BaseException:
            kernel.CloseHandle(w.HANDLE(handle))
            raise

    import fcntl
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        return None
    except BaseException:
        os.close(fd)
        raise
    return fd


@contextmanager
def blender_slot():
    # Keep the same file across projects, private temp dirs and releases.
    path = Path.home()/'.cache'/'character-atelier'/'blender.lock'
    path.parent.mkdir(parents=True, exist_ok=True)
    announced = False
    while (fd := _try_lock(path)) is None:
        if not announced:
            print('Atelier: waiting for local Blender slot...', file=sys.stderr, flush=True)
            announced = True
        time.sleep(0.5)
    try:
        # Let Blender retain ownership if its Python launcher is interrupted.
        if os.name == 'nt':
            import msvcrt
            handle = msvcrt.get_osfhandle(fd)
            os.set_handle_inheritable(handle, True)
            info = subprocess.STARTUPINFO()
            info.lpAttributeList = {'handle_list': [handle]}
            yield {'startupinfo': info, 'close_fds': True}
        else:
            yield {'pass_fds': (fd,)}
    finally:
        # Never unlink or explicitly unlock while another process may hold it.
        os.close(fd)


def run_blender(exe, args, **options):
    """Only the worker's runtime counts towards the subprocess timeout."""
    if os.environ.get('ATELIER_BLENDER_ACTIVE') == '1':
        raise RuntimeError('Cannot queue Blender from an active Atelier worker')
    cmd = [exe, '--background', '--offline-mode', '--factory-startup',
           '--disable-autoexec', '--python-exit-code', '1', *args]
    env = dict(os.environ, ATELIER_BLENDER_ACTIVE='1')
    with blender_slot() as inherit:
        return subprocess.run(cmd, env=env, **inherit, **options)


def main():
    parser = argparse.ArgumentParser(description='Queue a trusted local Blender Python script.')
    parser.add_argument('--blender', default=os.getenv('BLENDER_EXE') or shutil.which('blender'))
    parser.add_argument('script', type=Path)
    parser.add_argument('args', nargs=argparse.REMAINDER)
    opts = parser.parse_args()
    if not opts.blender or not Path(opts.blender).expanduser().is_file():
        parser.error('Set BLENDER_EXE, use --blender or put Blender on PATH')
    if not opts.script.is_file() or opts.script.suffix.lower() != '.py':
        parser.error('Expected an existing .py script')
    args = opts.args[1:] if opts.args[:1] == ['--'] else opts.args
    result = run_blender(Path(opts.blender).expanduser().resolve(),
                         ['-t', '8', '-P', opts.script.resolve(), '--', *args])
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
