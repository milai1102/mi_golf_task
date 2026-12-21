"""把 MIsw（JSON）加進 moov 在檔尾的 MP4：python3 misw.py 檔案 json字串"""
import struct, sys
f, js = sys.argv[1], sys.argv[2].encode()
b = bytearray(open(f, 'rb').read()); i = 0; boxes = []
while i < len(b):
    sz, t = struct.unpack('>I4s', b[i:i+8]); sz = sz if sz != 1 else struct.unpack('>Q', b[i+8:i+16])[0]; sz = sz or len(b) - i
    boxes.append((i, sz, t)); i += sz
mi, msz, mt = boxes[-1]; assert mt == b'moov', boxes
mis = struct.pack('>I4s', 8 + len(js), b'MIsw') + js; ud = struct.pack('>I4s', 8 + len(mis), b'udta') + mis
b[mi:mi+4] = struct.pack('>I', msz + len(ud)); b += ud
open(f, 'wb').write(b); print('ok', len(b))
