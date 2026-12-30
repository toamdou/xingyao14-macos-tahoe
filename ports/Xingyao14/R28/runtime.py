from pathlib import Path as P
import subprocess as sp,struct,hashlib
p=P('payload');b=P('baseline')
def uuid(k):return sp.check_output(['dwarfdump','--uuid',p/(k+'.kext')/'Contents/MacOS'/k],text=True).split()[1]
a,i,g=[uuid(k) for k in ['PhxAccel','PhxS0ix','PhxBringup']]
assert g=='C23E3623-64D4-355A-9F49-501E7452E314'
t=struct.pack('<32I',*map(int,P('topology.txt').read_text().split()));assert (p/'PhxBringup.kext/Contents/MacOS/PhxBringup').read_bytes().count(t)==1
s=(b/'bringup5.sh').read_text();s=s.replace('if (( BUILD == 82 )); then',f'''if (( BUILD == 85 )); then
    (( FB_SIZE == 0x80000000 && FB_APER == 0x10000000 )) || exit 1
    [[ $(fb_number phx-topology-cu) == 12 && $(fb_number phx-topology-rb) == 4 ]] || exit 1
    kmutil showloaded 2>/dev/null | grep -i 'org.drip.PhxBringup .*{g}' >/dev/null || exit 1
elif (( BUILD == 82 )); then''').replace('BUILD != 82)','BUILD != 82 && BUILD != 85)');(p/'bringup5.sh').write_text(s)
s=(b/'r18-power.sh').read_text().replace('CCB7A340-F1FC-3FDE-ABEC-4F8C0CAB3F36',i).replace('7E490B0E-4D6C-35C9-9A13-DA950F0022E4|','').replace('EB116903-E304-346F-A370-02EAB941E03B',a).replace('A5CDB962-978A-3C2E-AE39-0F8E741369BF',g);(p/'r18-power.sh').write_text(s)
s=(b/'phxcppcd.sh').read_text().replace('apply_clpc(){',P('policy.sh').read_text()+'\napply_clpc(){').replace('    fi\n    if [[ $dynamic = 0', '        xy_apply || echo "H255 policy readback failed"\n    fi\n    if [[ $dynamic = 0');assert s.count('xy_apply ||')==1
s=s[:s.index('race_policy(){')]+P('gpu.sh').read_text()+s[s.index('watch_vcn(){'):]
s=s.replace('if [[ $healthy = 1 ]]; then\n        gate_and_media','if [[ $healthy = 1 && ! -d $G/.run/hdmid.lock ]]; then\n        gate_and_media')
s=s.replace('224 32 64 168 216 248 -1 1','224 16 48 136 184 192 -1 1').replace('hold=3500','hold=4000').replace('debug.phxs0ix_clpc_rt_cstate=1 "${args[@]}"','debug.phxs0ix_clpc_rt_cstate=1 debug.phxs0ix_choose_pack=1 debug.phxs0ix_choose_bg_smt=1 "${args[@]}"')
assert '224 16 48 136 184 192 -1 1' in s and 'hold=4000' in s
s=s.replace('[[ $cap = race &&','[[ ( $cap = race || $cap = race-max ) &&').replace('race) mhz=0; policy=3;', 'race|race-max) mhz=0; policy=3;')
assert s.count('$cap = race-max') == 3 and 'race|race-max)' in s
(p/'phxcppcd.sh').write_text(s)
s=(b/'recover_vcn.sh').read_text().replace('  ioreg -rc PhxBringup',f"  kmutil showloaded 2>/dev/null | grep -i 'org.drip.PhxBringup .*{g}' >/dev/null || return 1\n  ioreg -rc PhxBringup").replace('(78|82)','85');(p/'recover_vcn.sh').write_text(s)
for f in p.glob('*.sh'):sp.run(['bash','-n',f],check=True);f.chmod(0o755)
print(i,g,a)
