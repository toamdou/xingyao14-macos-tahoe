from pathlib import Path as P
s=P('baseline/hdmid.sh').read_text();i=s.index('    say "no plans');j=s.index('\n  fi\n}',i);s=s[:i]+'''    say "EDID plan unavailable, keeping HDMI offline"
    return 1'''+s[j:];s=s.replace('case " $(sysctl -n kern.bootargs) " in *" phxfb2=0 "*) exit 0;; esac','''args=" $(sysctl -n kern.bootargs) "
[[ $args == *' phxfb2=1 '* && $args == *' -phxfbon '* && $args != *' -phxfboff '* ]] || exit 0
[[ -z ${1:-} && $args == *' phxfb3=0 '* && $args == *' phxfb4=0 '* ]] || exit 0
[[ -f $D/xy-hdmi-verified && ! -L $D/xy-hdmi-verified && $(stat -f %u $D/xy-hdmi-verified) = 0 ]] || exit 0''');s=s.replace('  if [ -e $D/off ];','  [[ -f $D/xy-hdmi-verified ]] || exit 0\n  if [ -e $D/off ];');p=P('payload/hdmid.sh');p.write_text(s);p.chmod(0o755)
s=P('baseline/hdmimode.py').read_text();i=s.index('        if want[:2]');j=s.index('    if dtd_ms',i);s=s[:i]+s[j:];i=s.index('    if has_qhd_panel');j=s.index('    return max(ok',i);s=s[:i]+'''    if not ok: raise ValueError('no advertised safe mode')
'''+s[j:];i=s.index('    e = open(sys.argv[1]');i=s.index('\n',i);s=s[:i]+'''
    if len(e)<128 or e[:8]!=bytes.fromhex('00ffffffffffff00') or len(e)!=128*(1+e[126]) or any(sum(e[i:i+128])%256 for i in range(0,len(e),128)):
        raise ValueError('incomplete or invalid EDID')
    for i in range(128,len(e),128):
        x=e[i:i+128]
        if x[0]!=2 or not x[2]: continue
        if not 4<=x[2]<=127: raise ValueError('CTA boundary')
        j=4
        while j<x[2]:
            j+=1+(x[j]&31)
            if j>x[2]: raise ValueError('CTA block length')'''+s[i:];s=s.replace('MAXCLK = maxclk_override','MAXCLK = min(340000,maxclk_override)');s=s.replace('    m = pick(e, want)','''    m = pick(e, want)
    if not (0<m['ha']<m['hss']<m['hse']<=m['ht'] and 0<m['va']<m['vss']<m['vse']<=m['vt'] and 25000<=m['pclk']<=MAXCLK and 20<=hz(m)<=240):
        raise ValueError('invalid timing')''');P('payload/hdmimode.py').write_text(s)
