"""External display profiles. Never flash a ROM or copy BOE panel plans."""
import plistlib, struct, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'payload'))
import base
from base import require,sha,transaction

def check_board(b,fb):
    require(len(b)==16896 and b[:2]==b'\x55\xaa' and sum(b)%256==0,'ROM length/checksum')
    def word(i): return struct.unpack_from('<H',b,i)[0]
    rom=word(72); require(b[rom+4:rom+8]==b'ATOM','ATOM')
    table=word(word(rom+32)+4+2*22)
    require(b[table+2:table+4]==b'\x01\x04' and b[table+6]>=4,'display table')
    for idx,connector in enumerate((0x3114,0x340c,0x3113,0x3213)):
        path=table+8+16*idx; record=table+word(path+2)
        require(word(path)==connector and b[record:record+9]==bytes([1,4,144+idx,0,2,4,idx+1,0,255]),'DDC or HPD mismatch')
    require(fb['phx-fb-mc-base']==0x8000000000 and fb['phx-fb-size']>=0x18400000,'UMA')
    end=0x04ab1000
    for offset,size in [(0x06000000,48),(0x0a000000,48),(0x0d000000,44)]:
        require(offset>=end,'VCN or head collision'); end=offset+(size<<20)
    require(end<=min(0x10000000,fb['phx-fb-aper-len']),'BAR or PSP collision')

def profile(cfg,count):
    require(count in (1,2,3),'number of external heads')
    data=plistlib.loads(cfg)
    nv=data['NVRAM']['Add']['7C436110-AB2A-4BBB-A880-FE41995C9F82']
    args=nv['boot-args'].split()
    for i in range(1,4):
        key=f'phxfb{i+1}='
        require([a for a in args if a.startswith(key)]==[key+'0'],'Restore the panel-only profile first')
        args[args.index(key+'0')]=key+str(int(i<=count))
    nv['boot-args']=' '.join(args)
    return plistlib.dumps(data,sort_keys=False)

def apply(oc,gpu,back,action,tmp):
    cfg=oc/'config.plist'; new=tmp/cfg.name
    if action!='undo-heads':
        require((back/'upgrade/changes.plist').is_file(),'R14 not installed')
        fb,=plistlib.loads(subprocess.check_output(['ioreg','-arc','PhxBringup','-d1']))
        require(fb['phx-build']==78 and not Path('/var/db/phxboot.pending').exists(),'Wait for R14')
        for key,val in [('phx_hang_kills',0),('phxs0ix_ready',1),('phx_pm_state',1)]:
            require(int(subprocess.check_output(['sysctl','-n','debug.'+key]))==val,key)
        d=gpu/'hdmi'; rom=d/'vbios.bin'
        require(sha(rom)=='80ab88d63954d72829222973f864d2cabef746631a2fb528bd3a0ce2942b73ae','P916F VBIOS')
        check_board(rom.read_bytes(),fb)
        require(sha(d/'hdmid.sh')==sha(HERE/'hdmid.sh'),'hdmid')
        for f in (HERE/'payload/hdmi').iterdir(): require(sha(d/f.name)==sha(f),f.name)
        new.write_bytes(profile(cfg.read_bytes(),{'hdmi':1,'dp1':2,'dp2':3}[action]))
        subprocess.run([HERE/'ocvalidate',new],check=True)
    transaction([(cfg,new)],back/'heads',action=='undo-heads')

if __name__=='__main__':
    action=sys.argv[1]; require(action in ('hdmi','dp1','dp2','undo-heads'),action)
    base.HERE=HERE; base.BACK=Path('/var/root/Xingyao-R14'); base.apply=apply
    base.main(action)
