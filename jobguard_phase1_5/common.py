

from pathlib import Path
from html import unescape
from html.parser import HTMLParser
import re, json, hashlib
from datetime import datetime, timezone

class HTMLText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.hidden += 1
        if tag in ('p','div','br','li','tr','h1','h2','h3'): self.parts.append(' ')
    def handle_endtag(self, tag):
        if tag in ('script','style'): self.hidden = max(0,self.hidden-1)
        if tag in ('p','div','li','tr','h1','h2','h3'): self.parts.append(' ')
    def handle_data(self, data):
        if not self.hidden: self.parts.append(data)

def clean_text(value):
    if not isinstance(value,str): return ''
    parser=HTMLText(); parser.feed(unescape(value)); parser.close()
    text=''.join(parser.parts).lower()
    text=re.sub(r'https?://\S+|www\.\S+', ' ', text)
    return ' '.join(text.split())

def now(): return datetime.now(timezone.utc).isoformat()
def digest(text): return hashlib.sha256(text.encode('utf-8')).hexdigest()
def write_json(path, value):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp'); tmp.write_text(json.dumps(value,indent=2,default=str,allow_nan=False),encoding='utf-8'); tmp.replace(path)
def read_json(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def file_sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()
