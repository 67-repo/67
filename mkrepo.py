#!/usr/bin/env python3
# 生成 Cydia 源索引：读 debs/*.deb 的 control，套用中文简介，输出 Packages / Packages.gz / Release
import os, sys, hashlib, gzip, subprocess, tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
DEBS = os.path.join(ROOT, 'debs')

from cn import CN

def read_control(deb):
    ct = subprocess.run(['ar', 'p', deb, 'control.tar.gz'], capture_output=True, check=True).stdout
    tar = subprocess.run(['tar', '-xzO', './control'], input=ct, capture_output=True, check=True)
    raw = tar.stdout.decode('utf-8', 'replace')
    fields = []
    cur = None
    for line in raw.splitlines():
        if line.startswith(' ') or line.startswith('\t'):
            if cur:
                fields[-1][1] += '\n' + line
            continue
        if ':' in line:
            k, v = line.split(':', 1)
            cur = k.strip()
            fields.append([cur, v.strip()])
    return fields

def main():
    entries = []
    for name in sorted(os.listdir(DEBS)):
        if not name.endswith('.deb'):
            continue
        path = os.path.join(DEBS, name)
        fields = read_control(path)
        d = dict(fields)
        pkg = d.get('Package', '')
        desc = CN.get(pkg)
        out = []
        has_desc = False
        for k, v in fields:
            if k == 'Description':
                has_desc = True
                out.append('Description: ' + (desc if desc else v))
            else:
                out.append('%s: %s' % (k, v))
        if not has_desc and desc:
            for i in range(len(out) - 1, -1, -1):
                if out[i].startswith('Name: '):
                    out.insert(i + 1, 'Description: ' + desc)
                    break
            else:
                out.append('Description: ' + desc)
        out.append('Filename: ./debs/' + name)
        out.append('Size: %d' % os.path.getsize(path))
        data = open(path, 'rb').read()
        out.append('MD5sum: ' + hashlib.md5(data).hexdigest())
        out.append('SHA1: ' + hashlib.sha1(data).hexdigest())
        out.append('SHA256: ' + hashlib.sha256(data).hexdigest())
        entries.append('\n'.join(out))

    packages = ('\n\n'.join(entries) + '\n') if entries else ''
    with open(os.path.join(ROOT, 'Packages'), 'w') as f:
        f.write(packages)
    with open(os.path.join(ROOT, 'Packages'), 'rb') as f:
        raw = f.read()
    with gzip.open(os.path.join(ROOT, 'Packages.gz'), 'wb', 9) as f:
        f.write(raw)

    rel = [
        'Origin: 67', 'Label: 67源', 'Suite: stable', 'Version: 1.0',
        'Codename: ios', 'Architectures: iphoneos-arm', 'Components: main',
        'Description: 67源 · 4S / iOS 6.1.3 自用', 'MD5Sum:',
    ]
    for n in ('Packages', 'Packages.gz'):
        p = os.path.join(ROOT, n)
        rel.append(' %s %d %s' % (hashlib.md5(open(p, 'rb').read()).hexdigest(),
                                  os.path.getsize(p), n))
    with open(os.path.join(ROOT, 'Release'), 'w') as f:
        f.write('\n'.join(rel) + '\n')
    print('包数: %d' % len(entries))

if __name__ == '__main__':
    main()
