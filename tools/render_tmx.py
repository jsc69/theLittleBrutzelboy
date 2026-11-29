import xml.etree.ElementTree as ET
from PIL import Image
import sys, os

FLIP_H=0x80000000; FLIP_V=0x40000000; FLIP_D=0x20000000
TSX_DIR=os.path.dirname(os.path.abspath(sys.argv[1]))

def load_tilesets(root):
    ts_list=[]
    for ts in root.findall('tileset'):
        firstgid=int(ts.get('firstgid'))
        if ts.get('source'):
            tr=ET.parse(os.path.join(TSX_DIR, ts.get('source'))).getroot()
        else:
            tr=ts
        img=tr.find('image')
        img_path=os.path.normpath(os.path.join(TSX_DIR, img.get('source')))
        cols=int(tr.get('columns'))
        im=Image.open(img_path).convert('RGBA')
        ts_list.append((firstgid, cols, im, tr))
    return ts_list

def tile_img(ts_list, gid):
    flip_h = gid & FLIP_H; flip_v = gid & FLIP_V; flip_d = gid & FLIP_D
    raw = gid & 0x1FFFFFFF
    for firstgid, cols, im, tr in ts_list:
        if raw >= firstgid and raw < firstgid + (im.width//8)*(im.height//8):
            idx = raw - firstgid
            tx = (idx % cols)*8; ty = (idx // cols)*8
            t = im.crop((tx, ty, tx+8, ty+8))
            if flip_h: t = t.transpose(Image.FLIP_LEFT_RIGHT)
            if flip_v: t = t.transpose(Image.FLIP_TOP_BOTTOM)
            if flip_d: t = t.transpose(Image.TRANSPOSE)
            if flip_h and flip_v and flip_d: t = t.transpose(Image.FLIP_LEFT_RIGHT)
            return t
    return None

def render(tmx, out, include_layers=None, exclude_layers=None):
    root=ET.parse(tmx).getroot()
    W=int(root.get('width')); H=int(root.get('height'))
    ts_list=load_tilesets(root)
    canvas=Image.new('RGBA',(W*8,H*8),(255,255,255,0))
    for layer in root.findall('layer'):
        name=layer.get('name')
        if include_layers is not None and name not in include_layers: continue
        if exclude_layers is not None and name in exclude_layers: continue
        data=layer.find('data').text.strip().replace('\n','').split(',')
        lw=int(layer.get('width'))
        for i,g in enumerate(data):
            gid=int(g) if g else 0
            if not gid: continue
            t=tile_img(ts_list,gid)
            if t is None:
                print('  MISSING tile gid',gid,'layer',name); continue
            x=(i%lw)*8; y=(i//lw)*8
            canvas.alpha_composite(t,(x,y))
    canvas.save(out)
    print('wrote',out)

if __name__=='__main__':
    render(sys.argv[1], sys.argv[2])
