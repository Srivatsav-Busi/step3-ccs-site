"""Independently re-read uncertain OCR headers with local Tesseract.

Only changes OCR cache records when a question ID can be read in the fixed
header crop. Original Vision results remain intact for audit.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import io
import json
from pathlib import Path
import re
import subprocess
from PIL import Image
from import_qbank import parse_header


def repair(path):
    page = json.loads(path.read_text())
    header = '\n'.join(l['text'] for l in page['lines'] if 90 <= l['x'] < 290 and l['y'] < 50)
    old_qid, old_item = parse_header(header)
    with Image.open(page['source']) as im:
        crop = im.crop((100, 8, 280, 51)).resize((720, 172))
        buffer = io.BytesIO(); crop.save(buffer, format='PNG')
    result = subprocess.run(['tesseract','stdin','stdout','--psm','6'],input=buffer.getvalue(),capture_output=True,check=True)
    text = result.stdout.decode()
    new_qid, new_item = parse_header(text)
    if new_qid:
        page['headerText'] = text
        page['headerAudit'] = {'originalId':old_qid,'originalItem':old_item,'confirmedId':new_qid,'confirmedItem':new_item,'engine':'Tesseract'}
        path.write_text(json.dumps(page))
    return {'file':str(path),'old':old_qid,'new':new_qid,'oldItem':old_item,'newItem':new_item}


def main():
    candidates=set(); by_item=defaultdict(list); by_id=defaultdict(list)
    for path in Path('.qbank-cache/ocr').glob('*.json'):
        page=json.loads(path.read_text())
        header='\n'.join(l['text'] for l in page['lines'] if 90 <= l['x'] < 290 and l['y'] < 50)
        qid,item=parse_header(header)
        folder=Path(page['source']).parent.name
        block=int(re.search(r'BLOCK(\d+)',folder,re.I).group(1))
        if not qid or not item: candidates.add(path)
        by_item[(folder,item)].append((qid,path))
        by_id[(block,qid)].append((item,path))
    for group in list(by_item.values())+list(by_id.values()):
        if len(set(value for value,_ in group)) > 1:
            candidates.update(path for _,path in group)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(repair,sorted(candidates)))
    Path('.qbank-cache/header-audit.json').write_text(json.dumps(results,indent=2))
    print(json.dumps({'checked':len(results),'recovered':sum(not r['old'] and bool(r['new']) for r in results),'changed':sum(bool(r['new']) and (r['old']!=r['new'] or r['oldItem']!=r['newItem']) for r in results)},indent=2))


if __name__=='__main__': main()
