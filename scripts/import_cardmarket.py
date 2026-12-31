import json, os, requests
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE='https://downloads.s3.cardmarket.com/productCatalog'
HEAD={'User-Agent':'PokeMarketTracker/1.0 (daily public price feed importer)'}
def get(url):
    r=requests.get(url,headers=HEAD,timeout=240); r.raise_for_status(); return r.json()
def main():
    products_doc=get(f'{BASE}/productList/products_singles_6.json')
    prices_doc=get(f'{BASE}/priceGuide/price_guide_6.json')
    products=products_doc.get('products',[]); prices=prices_doc.get('priceGuides',[])
    byid={int(x['idProduct']):x for x in prices if x.get('idProduct') is not None}
    cards=[]
    for p in products:
        pid=int(p['idProduct']); z=byid.get(pid,{})
        def number(k):
            try: return float(z[k]) if z.get(k) not in (None,'') else None
            except (TypeError,ValueError): return None
        cards.append({'id':pid,'name':p.get('name') or 'Produit sans nom','expansion':p.get('expansionName'),'number':str(p.get('number') or ''),'rarity':p.get('rarity'),'low':number('low'),'trend':number('trend'),'avg':number('avg'),'avg1':number('avg1'),'avg7':number('avg7'),'avg30':number('avg30'),'imageUrl':None})
    date=datetime.now(timezone.utc).date().isoformat()
    payload={'date':date,'source':'Cardmarket public price guide','cards':cards}
    out=ROOT/'public'/'data'; (out/'history').mkdir(parents=True,exist_ok=True)
    (out/'latest.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    (out/'history'/f'{date}.json').write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    print(f'{len(cards)} products exported for {date}')
if __name__=='__main__': main()
