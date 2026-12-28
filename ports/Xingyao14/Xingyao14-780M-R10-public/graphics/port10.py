import struct, hashlib, pathlib, sys
def sha(b): return hashlib.sha256(b).hexdigest()
if not __debug__ or len(sys.argv)!=3: raise SystemExit('python port10.py INPUT OUTPUT (without -O)')
src = pathlib.Path(sys.argv[1])
a = bytearray(src.read_bytes())
orig = sha(a)
print('input sha256:', orig)
assert orig == '7cc2b2e1f948fdfeb0c293d5aea0d31c84fdf359596f8b8124f1c707738b1220', orig
pos=32; reloc=[]; sig=None
for _ in range(struct.unpack_from('<I',a,16)[0]):
    t,n = struct.unpack_from('<II',a,pos)
    if t==29: sig = struct.unpack_from('<I',a,pos+8)[0]
    if t==11:
        ex,ne,lo,nl = struct.unpack_from('<4I',a,pos+64)
        for off,count in [(ex,ne),(lo,nl)]:
            reloc.extend(struct.unpack_from('<I',a,off+i*8)[0] for i in range(count))
    pos+=n
print('reloc entries:', len(reloc), 'codesig dataoff:', hex(sig) if sig else None)
def change(i,b):
    assert not any(i-7<=x<i+len(b) and x+4>i for x in reloc), (hex(i), [hex(x) for x in reloc if i-7<=x<i+len(b)+4])
    a[i:i+len(b)] = b
h = bytes.fromhex
# pristine byte assertions (from disassembly of F4B031B3 start())
assert a[0x13849:0x13851] == h('48c745c800000000'), a[0x13849:0x13851].hex()
assert a[0x13866:0x1386a] == h('85c07414'), a[0x13866:0x1386a].hex()
assert a[0x1389b:0x1389e] == h('4885c0'), a[0x1389b:0x1389e].hex()
change(0x13849, h('4531e44c8965c890'))
change(0x13866, h('eb339090'))
gate = bytearray()
def branch(op,target,w=1):
    gate.extend(h(op))
    gate.extend((target-0x1389b-len(gate)-w).to_bytes(w,'little',signed=True))
gate.extend(h('4585e4751085c0'))
branch('75',0x1386a)
gate.extend(h('41ffc4'))
branch('488d3d',0x255b2,4)
branch('eb',0x13858)
assert len(gate)==21, len(gate)
gate.extend(h('85c0'))
branch('0f85',0x13978,4)
branch('e9',0x139ef,4)
print('gate len:', len(gate), gate.hex())
change(0x1389b, bytes(gate))
for i,old,new in [(0x255b2,b'phxfb-boot',b'-phxfbon'),(0x24e68,b'PhxFB: NVRAM phxfb-boot not set',b'PhxFB: no -phxfbon, keeping firmware framebuffer\n')]:
    assert a[i:].startswith(old), (hex(i), a[i:i+64])
    change(i, new.ljust(a.index(0,i)-i, b'\0'))
# re-sign ad-hoc CodeDirectory page hashes (same scheme as port9)
cd = sig + struct.unpack_from('>I',a,sig+16)[0]
magic,size,ver,flags,ho,ident,sp,count,limit = struct.unpack_from('>9I',a,cd)
print(f'CodeDirectory magic={magic:#x} size={size} ver={ver:#x} flags={flags} hashOff={ho} identOff={ident} nSpecial={sp} nCode={count} limit={limit} sig={sig}')
assert magic==0xfade0c02 and flags==2 and a[cd+36:cd+40]==bytes([32,2,0,12]) and limit==sig
before = src.read_bytes()
for j in range(count):
    k = cd+ho+j*32
    page = slice(4096*j, min(limit,4096*(j+1)))
    assert hashlib.sha256(before[page]).digest() == a[k:k+32], j
    a[k:k+32] = hashlib.sha256(a[page]).digest()
assert len(a)==len(before)
out = pathlib.Path(sys.argv[2])
assert sha(bytes(a))=='7c42688b72181aa34b2180f8175961adf41d0716a51b3da33a042fc3cebecd00'
with out.open('xb') as target: target.write(a)
print('patched sha256:', sha(bytes(a)))
print('written:', out, len(a))
