"""Safe update: keep user photos, back up code files, roll back on failure.

Used by both the panel (/api/update) and install.sh.
"""
import filecmp
import os
import py_compile
import shutil
import sys

ITEMS = ['panel', 'src', 'images', 'presets', 'build.py', 'install.sh', 'README.md']


def _copy(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    elif os.path.exists(dst):
        os.remove(dst)
    if os.path.isdir(src):
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__'))
    else:
        shutil.copy2(src, dst)


def _collect_user_images(new_root, app):
    """First run only: treat local photos that differ from the new release as the user's."""
    keep = os.path.join(app, 'user_images')
    cur = os.path.join(app, 'images')
    if os.path.isdir(keep):
        return
    tmp = keep + '.tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    if os.path.isdir(cur):
        for name in os.listdir(cur):
            old = os.path.join(cur, name)
            new = os.path.join(new_root, 'images', name)
            if name.endswith('.webp') and not (os.path.isfile(new) and filecmp.cmp(old, new, shallow=False)):
                shutil.copy2(old, os.path.join(tmp, name))
    os.rename(tmp, keep)


def _restore_user_images(app):
    keep = os.path.join(app, 'user_images')
    dst = os.path.join(app, 'images')
    if os.path.isdir(keep):
        os.makedirs(dst, exist_ok=True)
        for name in os.listdir(keep):
            shutil.copy2(os.path.join(keep, name), os.path.join(dst, name))


def rollback(app):
    back = os.path.join(app, '.rollback')
    for item in ITEMS:
        src = os.path.join(back, item)
        if os.path.exists(src):
            _copy(src, os.path.join(app, item))


def apply_update(new_root, app, verify=None):
    panel_dir = os.path.join(new_root, 'panel')
    if not os.path.isfile(os.path.join(panel_dir, 'panel.py')):
        raise ValueError('بسته آپدیت ناقص است')
    # compile every module before touching the installed copy
    for name in os.listdir(panel_dir):
        if name.endswith('.py'):
            py_compile.compile(os.path.join(panel_dir, name), doraise=True)

    os.makedirs(app, exist_ok=True)
    _collect_user_images(new_root, app)

    back = os.path.join(app, '.rollback')
    shutil.rmtree(back, ignore_errors=True)
    os.makedirs(back)
    for item in ITEMS:
        cur = os.path.join(app, item)
        if os.path.exists(cur):
            _copy(cur, os.path.join(back, item))

    try:
        for item in ITEMS:
            src = os.path.join(new_root, item)
            if os.path.exists(src):
                _copy(src, os.path.join(app, item))
        _restore_user_images(app)
        if verify:
            verify()
    except Exception:
        rollback(app)
        raise


if __name__ == '__main__':
    apply_update(sys.argv[1], sys.argv[2])
