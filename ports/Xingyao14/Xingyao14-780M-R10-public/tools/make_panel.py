"""Generate local SDC4203 matching assets from the panel owner's EDID."""
import pathlib,plistlib,sys
if len(sys.argv)!=3: raise SystemExit("python make_panel.py panel-edid.bin NEW_LOCAL_DIRECTORY")
edid=pathlib.Path(sys.argv[1]).read_bytes()
if len(edid)!=384 or edid[:12]!=bytes.fromhex("00ffffffffffff004c830342") or edid[126]!=2 or any(sum(edid[i:i+128])%256 for i in range(0,len(edid),128)):
    raise SystemExit("Expected a 384-byte SDC4203 EDID with valid checksums")
folder=pathlib.Path(sys.argv[2])
template=pathlib.Path(__file__).resolve().parents[1]/"drivers/SDC4203.template.plist"
info=plistlib.loads(template.read_bytes())
next(iter(info["IOKitPersonalities"].values()))["IODisplayEDID"]=edid
folder.mkdir(exist_ok=False)
(folder/"Info.plist").write_bytes(plistlib.dumps(info))
(folder/"panel-edid.hpp").write_text("#pragma once\nstatic const unsigned char panelEDID[] = {\n"+",\n".join("    "+", ".join(f"0x{x:02x}" for x in edid[i:i+12]) for i in range(0,len(edid),12))+"\n};\n",encoding="ascii")
