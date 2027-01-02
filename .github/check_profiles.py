"""Validate routing policy and local assets before publishing."""
import sys
from pathlib import Path
import yaml

version = sys.argv[1] if len(sys.argv)>1 else Path('VERSION').read_text().strip()
providers = None
for path in ('mihomo.yaml', 'mihomo-chain.yaml', 'mihomo-chain-gen.yaml'):
    doc = yaml.safe_load(Path(path).read_text())
    current = doc['rule-providers']
    assert providers is None or providers == current, path
    providers = current
    rules = doc['rules']
    assert {r.split(',')[1] for r in rules if r.startswith('RULE-SET,')} == set(current)
    for name, item in current.items():
        folder = 'geoip/' if item['behavior']=='ipcidr' else 'site/' if name.endswith('-Site') else ''
        rel = folder + name + '.mrs'
        assert item['url'] == f'https://cdn.jsdelivr.net/gh/CauriumX/mihomo-apply@{version}/{rel}', name
        assert Path(rel).is_file() and Path(rel).stat().st_size, rel
    ad = rules.index('RULE-SET,AD-Site,REJECT')
    ai = rules.index('RULE-SET,AI-Site,🤖AI')
    assert ad < ai < min(rules.index(f'DOMAIN-SUFFIX,googleapis.{tld},🔍Google') for tld in ('com','cn'))
    assert 'DOMAIN,cdn.jsdelivr.net,DIRECT' in rules
    assert not any(r in rules for r in ('DOMAIN-SUFFIX,pages.dev,DIRECT','DOMAIN-SUFFIX,jsdelivr.net,DIRECT'))
    if 'chain' in path:
        groups = {g['name'] for g in doc['proxy-groups']}
        decl = doc['x-misub-chain-proxy']
        for key in ('entry-group','landing-group'):
            targets = decl[key] if isinstance(decl[key], list) else [decl[key]]
            for name in targets:
                assert name in groups, f'{path}: {key}={name!r} 未定义'
    print(path, len(current), len(rules))

# INI template files: every ruleset= URL must point at this version
for ini_path in ('singbox.ini', 'shadowrocket.ini'):
    p = Path(ini_path)
    if not p.is_file():
        print(f'WARNING: {ini_path} not found, skipping INI pin check')
        continue
    bad = []
    for line in p.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line.startswith('ruleset='):
            continue
        # ruleset=<name>,<url> 格式，取最后一段作为 url
        parts = line.split('=', 1)[1].split(',')
        name = parts[0]
        url = parts[-1] if len(parts) > 1 else ''
        # 内置规则集（如 []FINAL、[]DIRECT、[]REJECT 等）不需要版本钉定
        if url.startswith('[]'):
            continue
        if f'mihomo-apply@{version}/' not in url:
            bad.append((line, url))
    if bad:
        for line, url in bad:
            print(f'  {ini_path}: {line}', file=sys.stderr)
        sys.exit(f'{ini_path}: {len(bad)} 条 ruleset URL 未指向 @{version}')
    print(f'{ini_path}: INI ruleset URLs 全部指向 @{version}')
