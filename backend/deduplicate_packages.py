"""Share storage for identical, read-only-at-runtime files in the Python image."""
import hashlib
import errno
import os
import stat
import sysconfig
from collections import defaultdict
from pathlib import Path


def deduplicate(root):
    candidates = defaultdict(list)
    for directory, _, files in os.walk(root):
        for name in files:
            path = Path(directory, name)
            if path.suffix in {'.py', '.pyc'}:
                continue
            info = path.lstat()
            if stat.S_ISREG(info.st_mode) and info.st_size >= 65536:
                candidates[info.st_size, info.st_mode, info.st_uid, info.st_gid].append(path)

    saved = 0
    for (size, *_), paths in candidates.items():
        if len(paths) < 2:
            continue
        identical = {}
        for path in paths:
            with path.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').digest()
            original = identical.setdefault(digest, path)
            if original == path or path.samefile(original):
                continue
            # Preserve file capabilities and other extended attributes.
            if os.listxattr(path) or os.listxattr(original):
                continue
            temporary = path.with_name(path.name + '.marg-hardlink')
            try:
                os.link(original, temporary)
            except OSError as error:
                if error.errno in (errno.EPERM, errno.EACCES, errno.EXDEV, errno.ENOTSUP):
                    continue
                raise
            os.replace(temporary, path)
            saved += size
    return saved


if __name__ == '__main__':
    print(f'Duplicate package bytes linked: {deduplicate(sysconfig.get_path("platlib"))}')
