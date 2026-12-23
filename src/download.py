"""Selective public ZIP member download; does not save the signed redirect location."""
import argparse, binascii, concurrent.futures as cf, hashlib, os, shutil, struct, tempfile, time, zlib
from pathlib import Path
from urllib.request import Request, urlopen
ROOT=Path(__file__).resolve().parents[1]
URL='https://data.nasa.gov/docs/legacy/IMS.zip'
SIZE=1061902801; BLOCK=8*1024*1024
SELECT={'IMS/2nd_test.rar','IMS/Readme Document for IMS Bearing Data.pdf'}
SHA={'IMS/2nd_test.rar':'b154d5ba1ae5f7f01cdd4f1bde5b08cfdc2f3134d51ad2f6614b1270a86ab632','IMS/Readme Document for IMS Bearing Data.pdf':'cf46d37c21f7f292c11bbbdd4695d876c417ed1d6425e3d87c962ae2182ae6ed'}
def readrange(url,a,b):
    last=None
    for delay in [0,1,3]:
        try:
            if delay:time.sleep(delay)
            with urlopen(Request(url,headers={'Range':f'bytes={a}-{b}','User-Agent':'CleverStreams-research/1.0'}),timeout=90) as r:
                if r.status!=206 or r.headers.get('Content-Range')!=f'bytes {a}-{b}/{SIZE}': raise RuntimeError('source archive or range response changed')
                data=r.read(b-a+2);next_url=r.geturl()
                if len(data)!=b-a+1:raise RuntimeError('incomplete member range')
                return data,next_url
        except Exception as e: last=e
    raise RuntimeError('NASA range request failed; verify availability and archive revision') from last
def members(tail):
    entries=[];i=0
    while (j:=tail.find(b'PK\x01\x02',i))>=0:
        a=struct.unpack_from('<4s6H3I5H2I',tail,j);n=tail[j+46:j+46+a[10]].decode()
        if n in SELECT: entries.append((n,a[-1],a[8],a[9],a[7],a[4]))
        i=j+46+a[10]+a[11]+a[12]
    if {v[0] for v in entries}!=SELECT:raise ValueError('missing expected members')
    return entries
def download(dest):
    dest.mkdir(parents=True,exist_ok=True)
    tail,url=readrange(URL,SIZE-65536,SIZE-1)
    # Smallest file first, then Set 2; raw RARs are local research cache, not redistribution.
    for name,off,compressed,rawlen,crc,method in sorted(members(tail),key=lambda x:x[2]):
        out=dest/Path(name).name
        if out.exists() and name in SHA and hashlib.file_digest(out.open('rb'),'sha256').hexdigest()==SHA[name]:continue
        head,_=readrange(url,off,off+29)
        if head[:4]!=b'PK\x03\x04' or method!=8:raise ValueError('ZIP local member method changed')
        nlen,elen=struct.unpack_from('<HH',head,26);start=off+30+nlen+elen
        inflater=zlib.decompressobj(-15);h=hashlib.sha256();checksum=0;length=0
        with tempfile.TemporaryDirectory(dir=dest) as td:
            td=Path(td);blocks=[(j,start+k,min(start+k+BLOCK,start+compressed)-1) for j,k in enumerate(range(0,compressed,BLOCK))]
            def one(v):
                j,a,b=v;chunk,_=readrange(url,a,b);(td/str(j)).write_bytes(chunk)
            with cf.ThreadPoolExecutor(max_workers=5) as ex:list(ex.map(one,blocks))
            with (td/'member').open('wb') as f:
                for j,_,_ in blocks:
                    data=inflater.decompress((td/str(j)).read_bytes());f.write(data);checksum=binascii.crc32(data,checksum);h.update(data);length+=len(data)
                data=inflater.flush();f.write(data);checksum=binascii.crc32(data,checksum);h.update(data);length+=len(data)
            if length!=rawlen or checksum!=crc or not inflater.eof:raise ValueError('member failed ZIP verification')
            if name in SHA and h.hexdigest()!=SHA[name]:raise ValueError('selected member checksum mismatch')
            os.replace(td/'member',out)
        print(name,length,h.hexdigest(),flush=True)
if __name__=='__main__': download(ROOT/'data/raw')
