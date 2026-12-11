"""Shared helpers for the 2026-12 terminology migration (docs/TERMINOLOGY_MIGRATION_PLAN.md).
Every writer goes through save(), which keeps the file's encoding, BOM and line endings, copies the original once into
data/_backup_terminology_2026-12-04/ and deletes a stale .strings.bin next to a text file."""
import os, re, shutil, glob

MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\SS6.3'
DATA = os.path.join(MOD, 'data')
TEXT = os.path.join(DATA, 'text')
CAMP = os.path.join(DATA, 'world', 'maps', 'campaign', 'imperial_campaign')
BASE = os.path.join(DATA, 'world', 'maps', 'base')
SCRIPT = os.path.join(MOD, 'script', 'ss63')
TOOLS = os.path.join(MOD, '_session_tools')
BACKUP = os.path.join(DATA, '_backup_terminology_2026-12-04')


def load(path):
    """-> (text, enc) ; enc is one of utf16, utf8bom, utf8, latin1. Line endings are kept as they are (newline='' semantics)."""
    raw = open(path, 'rb').read()
    if raw[:2] == b'\xff\xfe':
        return raw[2:].decode('utf-16-le'), 'utf16'
    if raw[:3] == b'\xef\xbb\xbf':
        return raw[3:].decode('utf-8'), 'utf8bom'
    try:
        return raw.decode('utf-8'), 'utf8'
    except UnicodeDecodeError:
        return raw.decode('latin-1'), 'latin1'


def encode(text, enc):
    if enc == 'utf16':
        return b'\xff\xfe' + text.encode('utf-16-le')
    if enc == 'utf8bom':
        return b'\xef\xbb\xbf' + text.encode('utf-8')
    if enc == 'utf8':
        return text.encode('utf-8')
    return text.encode('latin-1')


def backup(path):
    rel = os.path.relpath(path, MOD)
    dst = os.path.join(BACKUP, rel)
    if not os.path.exists(dst) and os.path.exists(path):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(path, dst)


def save(path, text, enc):
    """Write only when the content changed. Returns True when written."""
    data = encode(text, enc)
    if os.path.exists(path) and open(path, 'rb').read() == data:
        return False
    backup(path)
    with open(path, 'wb') as f:
        f.write(data)
    sb = path + '.strings.bin'
    if os.path.exists(sb):
        backup(sb)
        os.remove(sb)
    return True


def drop_rwm():
    p = os.path.join(BASE, 'map.rwm')
    if os.path.exists(p):
        os.remove(p)
        return True
    return False


def scope_files(scope):
    j = os.path.join
    if scope == 'text':
        return sorted(glob.glob(j(TEXT, '*.txt')))
    if scope == 'data':
        out = glob.glob(j(DATA, '*.txt')) + glob.glob(j(DATA, '*.xml'))
        return sorted(p for p in out if not re.search(r'(?i)\.(bak|old)$|\.pre|backup', os.path.basename(p)))
    if scope == 'modeldb':
        return sorted(glob.glob(j(DATA, 'unit_models', '*.modeldb')))
    if scope == 'strat':
        return sorted(glob.glob(j(CAMP, '*.txt')) + glob.glob(j(BASE, '*.txt')))
    if scope == 'script':
        return sorted(glob.glob(j(MOD, 'script', '*.nut')) + glob.glob(j(SCRIPT, '*.nut')) + glob.glob(j(MOD, 'script', '*.lua'))
                      + glob.glob(j(SCRIPT, '*.lua')))
    if scope == 'dev':                                  # test hooks kept in script/dev (review fix 2026-12-04)
        return sorted(glob.glob(j(MOD, 'script', 'dev', '*.nut')) + glob.glob(j(MOD, 'script', 'dev', '*.lua')))
    if scope == 'tools':
        out = glob.glob(j(TOOLS, '**', '*.py'), recursive=True)
        return sorted(p for p in out if '_backup' not in p and '__pycache__' not in p and os.sep + 'snap_' not in p
                      and os.sep + 'terminology' + os.sep not in p)
    if scope == 'docs':
        return sorted(glob.glob(j(MOD, 'docs', '**', '*.md'), recursive=True) + glob.glob(j(MOD, '*.md')))
    raise SystemExit('unknown scope ' + scope)


def text_entries(path):
    """UTF-16 text file -> list of (key, value, line_index). Value = rest of the line after the closing brace."""
    t, _ = load(path)
    out = []
    for i, ln in enumerate(t.split('\n')):
        m = re.match(r'\{([^}]+)\}(.*)', ln.rstrip('\r'))
        if m:
            out.append((m.group(1), m.group(2), i))
    return out
