"""Cache Riot's Set 19 square icons. No API key, no external runtime dependency."""
import concurrent.futures, json, re, sys, unicodedata
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import quote
ROOT = Path(__file__).resolve().parent
OUT = ROOT/'ui'/'portraits'
OUT.mkdir(exist_ok=True)
BASE = 'https://ddragon.leagueoflegends.com/cdn/'
NAMES = [line.split('|')[0] for line in (ROOT/'data/champions.tsv').read_text(encoding='utf-8').splitlines() if line and not line.startswith('#')]
def norm(s): return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', s).lower())
def filename(n): return norm(n)+'.png'
def fetch(url):
    with urlopen(Request(url, headers={'User-Agent':'TFT-Trait-Lab/0.3'}), timeout=12) as r: return r.read()
def read_manifest(version):
    obj=json.loads(fetch(BASE+version+'/data/en_US/tft-champion.json'))
    if not str(obj.get('version','')).startswith('19.1'):
        # Some manifests use the LoL version or 0.0.0: verify Set 19 identifiers and roster instead.
        if not any('19' in str(k) and str(k).startswith('DA_') for k in obj.get('data',{})): raise ValueError('not Set 19')
    return obj['data']
def match(name, data):
    aliases={'Dr. Mundo':['Mundo','Dr. Mundo'],'Nunu & Willump':['Nunu','Nunu & Willump'], 'Renata Glasc':['Renata','Renata Glasc'],'Baron Nashor':['Baron','Baron Nashor']}
    target=norm(name)
    if name.startswith('Akali ('):
        tag='kda' if 'K/DA' in name else 'truedamage'
        candidates=[v for k,v in data.items() if 'akali' in norm(k+' '+v.get('name','')) and tag in norm(k+' '+v.get('name','')+' '+str(v.get('image',{})))]
    else:
        wanted={norm(x) for x in aliases.get(name,[name])}
        candidates=[v for v in data.values() if norm(v.get('name','')) in wanted]
    candidates=[v for v in candidates if v.get('image',{}).get('icon')]
    return candidates[0] if len(candidates)==1 else None

def cached():
    return {n:'portraits/'+filename(n) for n in NAMES if (OUT/filename(n)).is_file() and (OUT/filename(n)).stat().st_size>8}
def write_manifest():
    assets=cached(); (ROOT/'ui'/'portraits.js').write_text('window.TFT_PORTRAITS = '+json.dumps(assets,ensure_ascii=False)+';\n',encoding='utf-8');return len(assets)
def main():
    if write_manifest()==len(NAMES): print('Portrait cache ready.');return
    versions=['16.23.1','19.1.0','16.24.1']
    if len(sys.argv)>1: versions=[sys.argv[1]]
    chosen=None
    for version in versions:
        try:
            data=read_manifest(version); mapped={n:match(n,data) for n in NAMES}; count=sum(bool(v) for v in mapped.values())
            if count>=len(NAMES)*.8: chosen=(version,mapped);break
            print(f'{version}: only {count} matching icons; skip')
        except Exception as e: print(f'{version}: {e}')
    if chosen:
        version,mapped=chosen
        def save(n):
            if n in existing or not mapped[n]:return
            im=mapped[n]['image']; target=OUT/filename(n)
            try:
                group=im.get('group','tft-champion'); icon=im['icon']
                if group!='tft-champion' or '/' in icon or '\\' in icon: raise ValueError('unexpected image path')
                content=fetch(BASE+version+'/img/'+group+'/'+quote(icon))
                if not content.startswith(b'\x89PNG\r\n\x1a\n'): raise ValueError('not PNG')
                temp=target.with_suffix('.tmp');temp.write_bytes(content);temp.replace(target)
            except Exception as e: print(f'{n}: {e}')
        existing=cached()
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool: list(pool.map(save,NAMES))
    count=write_manifest();print(f'Portraits: {count}/{len(NAMES)} cached. Missing icons use a neutral placeholder. Run sync_portraits.py again to retry.')
if __name__=='__main__': main()
