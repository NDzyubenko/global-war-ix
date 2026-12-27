"""Small X-Ray LTX reader for the STCoP port tools.

Understands #include (with wildcards), [sec]:parents, DLTX '![sec]' overrides and '!key'
deletes. Includes are resolved through a virtual file system: a list of config roots,
highest priority first, like the engine's addon layering.
"""
import glob
import os
import re

SEC_RE = re.compile(r'^(!?)\[([^\]]+)\]\s*(?::\s*(.*))?$')
INC_RE = re.compile(r'^#include\s+"([^"]+)"')


def strip_comment(line):
    out, q = [], False
    for ch in line:
        if ch == '"':
            q = not q
        elif ch == ';' and not q:
            break
        out.append(ch)
    return ''.join(out).strip()


class Section:
    __slots__ = ('name', 'parents', 'items', 'origin')

    def __init__(self, name, parents, origin):
        self.name, self.parents, self.items, self.origin = name, list(parents), {}, origin


class Ltx:
    def __init__(self, roots, fallback_from=None):
        """roots: config directories, highest priority first. Roots from index
        `fallback_from` on only serve explicit (non-wildcard) includes."""
        self.roots = [os.path.normpath(r) for r in roots]
        self.fallback_from = fallback_from
        self.sections = {}
        self.order = []
        self.duplicates = []
        self.missing_includes = []
        self._seen = set()

    # --- virtual file system
    def rel(self, path):
        p = os.path.normpath(path)
        for r in self.roots:
            if p.lower().startswith(r.lower() + os.sep):
                return p[len(r) + 1:]
        return None

    def resolve(self, rel_pattern):
        """All files matching a config-relative pattern, each from its highest root.
        Wildcards only look in the roots before the first fallback root."""
        found = {}
        roots = self.roots
        if any(c in rel_pattern for c in '*?') and self.fallback_from is not None:
            roots = self.roots[:self.fallback_from]
        for r in reversed(roots):
            for p in glob.glob(os.path.join(r, rel_pattern)):
                if os.path.isfile(p):
                    found[os.path.relpath(p, r).lower()] = p
        return [found[k] for k in sorted(found)]

    # --- parsing
    def load_rel(self, rel_path):
        files = self.resolve(rel_path)
        if not files:
            self.missing_includes.append(rel_path)
        for f in files:
            self.load(f)

    def load(self, path):
        key = os.path.normpath(path).lower()
        if key in self._seen:
            return
        self._seen.add(key)
        rel = self.rel(path) or os.path.basename(path)
        base = os.path.dirname(rel)
        with open(path, 'rb') as fh:
            text = fh.read().decode('cp1251', errors='replace')
        cur = None
        for raw in text.splitlines():
            line = raw.strip()
            m = INC_RE.match(line)
            if m:
                self.load_rel(os.path.normpath(os.path.join(base, m.group(1))))
                continue
            line = strip_comment(line)
            if not line:
                continue
            m = SEC_RE.match(line)
            if m:
                if cur:
                    self._commit(*cur)
                parents = [x.strip() for x in (m.group(3) or '').split(',') if x.strip()]
                cur = [m.group(2).strip(), parents, [], m.group(1) == '!', rel]
                continue
            if cur is None:
                continue
            if '=' in line:
                k, v = line.split('=', 1)
                cur[2].append((k.strip(), v.strip()))
            else:
                cur[2].append((line, None))
        if cur:
            self._commit(*cur)

    def _commit(self, name, parents, items, override, origin):
        if override:
            sec = self.sections.get(name)
            if sec is None:
                return
            if parents:
                sec.parents = parents
            for k, v in items:
                if k.startswith('!'):
                    sec.items.pop(k[1:], None)
                else:
                    sec.items[k] = v
            return
        if name in self.sections:
            self.duplicates.append((name, self.sections[name].origin, origin))
            self.order.remove(name)
        sec = Section(name, parents, origin)
        for k, v in items:
            sec.items[k] = v
        self.sections[name] = sec
        self.order.append(name)

    # --- queries
    def get(self, name, _depth=0):
        sec = self.sections.get(name)
        if sec is None or _depth > 40:
            return {}
        out = {}
        for p in sec.parents:
            out.update(self.get(p, _depth + 1))
        out.update(sec.items)
        return out

    def value(self, name, key, default=''):
        v = self.get(name).get(key)
        return default if v is None else v


def dump_section(sec, items=None):
    head = '[%s]' % sec.name + (':' + ','.join(sec.parents) if sec.parents else '')
    lines = [head]
    for k, v in (items if items is not None else sec.items).items():
        lines.append(k if v is None else '%s = %s' % (k, v))
    return '\n'.join(lines)
