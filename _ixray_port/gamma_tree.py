"""GAMMA as one folder: which file wins among its mods, and the weapon settings after all their overrides."""
import glob
import os
import re


class Tree:
    """roots are 'gamedata' folders, the strongest first"""

    def __init__(self, roots):
        self.files, self.roots = {}, roots
        for r in roots:
            for d, _, names in os.walk(r):
                for n in names:
                    p = os.path.join(d, n)
                    self.files.setdefault(os.path.relpath(p, r).replace('/', '\\').lower(), p)

    def find(self, name):
        return self.files.get(name.replace('/', '\\').lower())


def read(path):
    """[(mark, section, parents, [(mark, key, value)])] of an ltx"""
    out, cur = [], None
    for line in open(path, encoding='cp1251', errors='replace'):
        line = re.split(r';|//', line)[0].strip()
        m = re.match(r'([!@]*)\[(.+?)\]\s*(?::(.*))?$', line)
        if m:
            cur = (m[1], m[2].strip().lower(), [x.strip().lower() for x in (m[3] or '').split(',') if x.strip()], [])
            out.append(cur)
        elif line and cur and not line.startswith('#'):
            mark = line[0] if line[0] in '!<>' else ''
            k, _, v = line[len(mark):].partition('=')
            cur[3].append((mark, k.strip().lower(), v.strip()))
    return out


class Settings:
    def __init__(self, bases, overrides):
        self.own, self.up, self.file = {}, {}, {}
        for p in bases:
            for mark, s, up, keys in read(p):
                if mark:
                    continue
                self.own[s], self.up[s], self.file[s] = {k: v for m, k, v in keys if not m}, up, p
        for p in sorted(overrides, key=lambda p: os.path.basename(p).lower()):
            for mark, s, up, keys in read(p):
                if s.startswith('wpn') or 'snd' in s or 'sound' in s:
                    if not mark and s not in self.own:
                        self.own[s], self.up[s], self.file[s] = {}, [], p
                    if s not in self.own:
                        self.own[s], self.up[s] = {}, []
                    self.up[s] = self.up[s] + [u for u in up if u[0] not in '!']
                    for m, k, v in keys:
                        if m == '!':
                            self.own[s].pop(k, None)
                        elif not m:
                            self.own[s][k] = v

    def full(self, s, seen=()):
        d = {}
        for p in self.up.get(s, []):
            if p not in seen:
                d.update(self.full(p, seen + (s,)))
        d.update(self.own.get(s, {}))
        return d


def installed(modlist, addons, large=()):
    """gamedata folders of the enabled mods, the strongest first; a mod may also have a part in one of `large`"""
    r = []
    for line in open(modlist, encoding='utf-8', errors='replace'):
        if line.startswith('+'):
            for a in (addons, *large):
                p = os.path.join(a, line[1:].strip(), 'gamedata')
                if os.path.isdir(p):
                    r.append(p)
    return r
