"""Validate routing policy and local assets before publishing."""
import sys
from pathlib import Path
import yaml

version = sys.argv[1] if len(sys.argv)>1 else Path('VERSION').read_text().strip()
providers = None
for path in ('mihomo.yaml', 'mihomo-chain.yaml'):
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
        for key in ('entry-group','landing-group'):
            assert doc['x-misub-chain-proxy'][key] in groups
    print(path, len(current), len(rules))
