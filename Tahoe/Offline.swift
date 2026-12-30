import Foundation
import CryptoKit
import Darwin

typealias Dict = [String:Any]
let fm=FileManager.default, base=URL(fileURLWithPath:fm.currentDirectoryPath)
let parts=base.appendingPathComponent("parts"), nv="7C436110-AB2A-4BBB-A880-FE41995C9F82"
let args=Array(CommandLine.arguments.dropFirst())
let store=URL(fileURLWithPath:"/private/var/root/Xingyao")
let kc=URL(fileURLWithPath:"/Library/KernelCollections/AuxiliaryKernelExtensions.kc")
var mounted:String?
struct Failure:LocalizedError { let errorDescription:String?; init(_ s:String){errorDescription=s} }
func need(_ ok:Bool,_ msg:String)throws {if !ok {throw Failure(msg)}}
extension URL {
    func at(_ s:String)->URL {appendingPathComponent(s)}
    var exists:Bool {fm.fileExists(atPath:path)}
    var link:Bool {(try? fm.destinationOfSymbolicLink(atPath:path)) != nil}
    func mkdir()throws {try fm.createDirectory(at:self,withIntermediateDirectories:true)}
    func remove()throws {if exists || link {try fm.removeItem(at:self)}}
    func hash()throws ->String {SHA256.hash(data:try Data(contentsOf:self)).map{String(format:"%02x",$0)}.joined()}
}
@discardableResult func run(_ bin:String,_ a:[String],_ extra:[String:String]=[:])throws ->Data {
    let p=Process(),pipe=Pipe();p.executableURL=URL(fileURLWithPath:bin);p.arguments=a
    p.environment=["PATH":"/usr/bin:/bin:/usr/sbin:/sbin","LC_ALL":"C","COPYFILE_DISABLE":"1","HOME":"/var/root"].merging(extra){_,b in b}
    p.standardOutput=pipe;try p.run();let data=pipe.fileHandleForReading.readDataToEndOfFile();p.waitUntilExit()
    try need(p.terminationStatus==0,"\(bin) 操作失败。\(String(decoding:data.prefix(600),as:UTF8.self))");return data
}
func text(_ d:Data)->String {String(decoding:d,as:UTF8.self)}
func plist(_ d:Data)throws ->Dict {
    guard let p=try PropertyListSerialization.propertyList(from:d,format:nil) as? Dict else {throw Failure("无法读取配置")};return p
}
func info(_ d:String)throws ->Dict {try plist(run("/usr/sbin/diskutil",["info","-plist",d]))}
func identifier(_ i:Dict)->String? {i["DiskUUID"] as? String ?? i["VolumeUUID"] as? String}
func option(_ key:String)->String? {guard let i=args.firstIndex(of:key),i+1<args.count else{return nil};return args[i+1]}
func rank(_ e:URL,_ kind:String)->Int {
    let oc=e.at("OC")
    if !oc.exists && !e.at("BOOT").exists && ["CPU","EFI"].contains(kind){return 1}
    guard oc.at("OpenCore.efi").exists,let p=try? plist(Data(contentsOf:oc.at("config.plist"))),let rows=(p["Kernel"] as? Dict)?["Add"] as? [Dict] else{return 0}
    guard let row=rows.first(where:{$0["BundlePath"] as? String=="XY74Bringup.kext"}) else {return ["USB4","Touch","Battery"].contains(kind) ? 2:0}
    let vars=((p["NVRAM"] as? Dict)?["Add"] as? Dict)?[nv] as? Dict
    let flags=(vars?["boot-args"] as? String ?? "").split(separator:" ")
    return row["Enabled"] as? Bool==true && flags.contains("-phxfbon") && !flags.contains("-phxfboff") ? 4:3
}
func volume(_ kind:String,_ restore:String?=nil)throws ->(URL,String) {
    let ids:[String]
    if let d=option("--esp"){ids=[d]}else{ids=try plist(run("/usr/sbin/diskutil",["list","-plist","internal","physical"]))["AllDisks"] as? [String] ?? []}
    var choices:[(Int,String,String)]=[]
    for d in ids where d.range(of:"^disk[0-9]+s[0-9]+$",options:.regularExpression) != nil {
        let i=try info(d);guard i["Content"] as? String=="EFI",let id=identifier(i),restore==nil || id==restore else{continue}
        let temp=(i["MountPoint"] as? String ?? "").isEmpty
        if temp {try run("/usr/sbin/diskutil",["mount","readOnly","nobrowse",d])}
        defer {if temp {_ = try? run("/usr/sbin/diskutil",["unmount",d])}}
        let m=try info(d);guard let path=m["MountPoint"] as? String,!path.isEmpty,m["FilesystemType"] as? String=="msdos" else{continue}
        let r=restore==nil ? rank(URL(fileURLWithPath:path).at("EFI"),kind):5
        if r>0 {choices.append((r,d,id))}
    }
    guard let target=choices.max(by:{$0.0<$1.0}) else {throw Failure("找不到匹配的 EFI。总包需要已有星耀 OpenCore，空盘请先用 EFI 包。")}
    try need(choices.filter{$0.0==target.0}.count==1,"多个匹配的 EFI，未写入。请用 --esp 指定分区。")
    let d=target.1;let before=try info(d)
    if (before["MountPoint"] as? String ?? "").isEmpty {try run("/usr/sbin/diskutil",["mount","nobrowse",d]);mounted=d}
    let final=try info(d);guard let path=final["MountPoint"] as? String,!path.isEmpty,identifier(final)==target.2,final["ReadOnlyVolume"] as? Bool != true else{throw Failure("目标分区变化或只读")}
    let e=URL(fileURLWithPath:path).at("EFI");try need(restore != nil || rank(e,kind)==target.0,"EFI 已变化")
    print("自动定位 EFI",d);return(e,target.2)
}
struct Item:Codable {let dest:String;let source:String;let mode:String}
struct Plan:Decodable {let kind:String;let files:[String:String];let tools:[String:String];let operations:[Item];let release:String}
struct Receipt:Codable {let esp:String?;let paths:[String]}
func config(_ kind:String,_ e:URL?,_ temp:URL,_ skip:Set<String>)throws ->[Item] {
    let template=parts.at("EFI/EFI"),full=template.exists,old=e?.at("OC/config.plist")
    var p=try plist(Data(contentsOf:old?.exists==true ? old! : template.at("OC/config.plist")))
    var ops=[Item]()
    if old?.exists==true {
        let sec=(p["Misc"] as? Dict)?["Security"] as? Dict
        try need(sec?["Vault"] as? String=="Optional" && !e!.at("OC/vault.sig").exists && !e!.at("OC/vault.plist").exists,"保留受 Vault 保护的配置")
    } else {
        try need(full,"缺少已有 OpenCore")
        var platform=p["PlatformInfo"] as! Dict,g=platform["Generic"] as! Dict
        let values=text(try run(base.at("macserial").path,["-m",g["SystemProductName"] as! String,"-n","1"])).split(separator:"|").map{$0.trimmingCharacters(in:.whitespacesAndNewlines)}
        try need(values.count==2 && values[0].count==12 && values[1].count==17,"生成身份失败")
        g["SystemSerialNumber"]=values[0];g["MLB"]=values[1];g["SystemUUID"]=UUID().uuidString;g["ROM"]=Data([2]+(0..<5).map{_ in UInt8.random(in:0...255)})
        platform["Generic"]=g;p["PlatformInfo"]=platform
        try fm.copyItem(at:template,to:temp.at("EFI"))
        ops=["OC","BOOT"].map{Item(dest:"@"+$0,source:"EFI/"+$0,mode:"stage")}
    }
    guard var k=p["Kernel"] as? Dict,var rows=k["Add"] as? [Dict],var ram=p["NVRAM"] as? Dict,var add=ram["Add"] as? Dict,var env=add[nv] as? Dict else{throw Failure("OpenCore 配置结构不兼容")}
    var flags=(env["boot-args"] as? String ?? "").split(separator:" ").map(String.init)
    if full {
        let ref=try plist(Data(contentsOf:template.at("OC/config.plist"))),rk=ref["Kernel"] as! Dict
        let managed=(rk["Add"] as! [Dict]).filter{!skip.contains($0["BundlePath"] as! String)}
        let names=Set(managed.map{$0["BundlePath"] as! String})
        if old?.exists==true {
            let start=rows.firstIndex{names.contains($0["BundlePath"] as? String ?? "")} ?? 0
            rows.removeAll{names.contains($0["BundlePath"] as? String ?? "")};rows.insert(contentsOf:managed,at:start)
            for n in Set(names.map{String($0.split(separator:"/")[0])}).sorted(){ops.append(Item(dest:"@OC/Kexts/"+n,source:"EFI/EFI/OC/Kexts/"+n,mode:"copy"))}
            guard var acpi=p["ACPI"] as? Dict,var list=acpi["Add"] as? [Dict] else{throw Failure("缺少 ACPI 配置")}
            for entry in (ref["ACPI"] as! Dict)["Add"] as! [Dict] {
                let n=entry["Path"] as! String;guard n.hasPrefix("SSDT-XINGYAO-") || n=="SSDT-XYIDLE.aml" else{continue}
                if let i=list.firstIndex(where:{$0["Path"] as? String==n}) {list[i]["Enabled"]=entry["Enabled"]} else {list.append(entry)}
                ops.append(Item(dest:"@OC/ACPI/"+n,source:"EFI/EFI/OC/ACPI/"+n,mode:"copy"))
            }
            acpi["Add"]=list;p["ACPI"]=acpi
        } else {for i in rows.indices where skip.contains(rows[i]["BundlePath"] as! String){rows[i]["Enabled"]=false}}
        let block=(k["Block"] as? [Dict] ?? []).filter{$0["Identifier"] as? String != "com.luuumi.PhxAccel"}
        k["Block"]=block+(rk["Block"] as! [Dict])
        let sample=((ref["NVRAM"] as! Dict)["Add"] as! Dict)[nv] as! Dict
        func controlled(_ s:String)->Bool {
            if s.contains("itl") || s=="-btleadv" {return !skip.contains("XY74WiFi.kext")}
            if s.contains("xyusb4"){return !skip.contains("OpenUSB4.kext")}
            return ["xyphx=","phxdebug=","phxfb","-phx","-xy"].contains{ s.hasPrefix($0) }
        }
        flags.removeAll(where:controlled);flags += (sample["boot-args"] as! String).split(separator:" ").map(String.init).filter(controlled)
    } else {
        let row=try plist(Data(contentsOf:parts.at(kind+"/entry.plist"))),name=row["BundlePath"] as! String
        rows.removeAll{$0["BundlePath"] as? String==name}
        let anchor=kind=="Touch" ? "Lilu.kext":"VirtualSMC.kext"
        let index=rows.firstIndex{$0["BundlePath"] as? String==anchor}.map{$0+1} ?? rows.count
        rows.insert(row,at:kind=="USB4" ? rows.count:index)
        ops.append(Item(dest:"@OC/Kexts/"+name,source:kind+"/Kexts/"+name,mode:"copy"))
        for arg in ["USB4":["-xyusb4cm","xyusb4p1=5","xyusb4p2=5"],"Battery":["-xychargeprobe","-xychargewrite"]][kind] ?? [] {
            if !flags.contains(where:{$0.split(separator:"=").first==arg.split(separator:"=").first}) {flags.append(arg)}
        }
    }
    k["Add"]=rows;p["Kernel"]=k;env["boot-args"]=flags.joined(separator:" ");add[nv]=env;ram["Add"]=add;p["NVRAM"]=ram
    let dest=temp.at("EFI/OC/config.plist");try dest.deletingLastPathComponent().mkdir()
    try PropertyListSerialization.data(fromPropertyList:p,format:.xml,options:0).write(to:dest)
    try run(base.at("ocvalidate").path,[dest.path])
    if old?.exists==true{ops.append(Item(dest:"@OC/config.plist",source:"EFI/OC/config.plist",mode:"stage"))}
    return ops
}
func path(_ s:String,_ e:URL?)throws ->URL {
    if s.hasPrefix("@"),let e=e {return e.at(String(s.dropFirst()))}
    try need(s.hasPrefix("/"),"目标路径错误");return URL(fileURLWithPath:s)
}
func secure(_ dest:URL)throws {
    var p=dest.deletingLastPathComponent()
    while p.path != "/" && !p.path.isEmpty {
        try need(!p.link,"目标目录为符号链接 \(p.path)")
        if p.path.hasPrefix("/Users/Shared/gpu") && p.exists {
            let a=try fm.attributesOfItem(atPath:p.path);try need(a[.ownerAccountID] as? Int==0 && (a[.posixPermissions] as! Int)&0o022==0,"目录权限异常 \(p.path)")
        }
        p=p.deletingLastPathComponent()
    }
}
func replace(_ dest:URL,_ src:URL,_ link:Bool=false)throws {
    try secure(dest);let dir=dest.deletingLastPathComponent();try dir.mkdir()
    let tmp=dir.at(".xy-"+UUID().uuidString);defer {try? tmp.remove()}
    if link {try fm.createSymbolicLink(atPath:tmp.path,withDestinationPath:src.path)}
    else {try run("/bin/cp",["-R","-P",src.path,tmp.path])}
    try dest.remove();try fm.moveItem(at:tmp,to:dest)
}
func undo(_ backup:URL,_ receipt:Receipt,_ e:URL?)throws {
    for (i,s) in receipt.paths.enumerated().reversed(){
        let f=try path(s,e),src=backup.at(String(i));try secure(f)
        if src.exists || src.link {try replace(f,src)} else {try f.remove()}
    }
    try Data().write(to:backup.at("restored"));print("已还原，请手动重启")
}
func main()throws {
    let plan=try JSONDecoder().decode(Plan.self,from:Data(contentsOf:base.at("manifest.json")))
    for (n,h) in plan.files {try need(try parts.at(n).hash()==h,"文件校验失败 "+n)}
    for (n,h) in plan.tools {try need(try base.at(n).hash()==h,"工具校验失败 "+n)}
    print("离线包校验通过",plan.release,plan.kind)
    if args.contains("--check"){return}
    if let output=option("--export") {
        let dest=URL(fileURLWithPath:output);try need(!dest.exists && parts.at("EFI").exists,"需要新目录及 EFI 包")
        let tmp=dest.deletingLastPathComponent().at(UUID().uuidString);try tmp.mkdir();defer{try? tmp.remove()}
        _=try config(plan.kind,nil,tmp,[]);try fm.moveItem(at:tmp.at("EFI"),to:dest);return
    }
    let kind=plan.kind,efiNeeded = !["Audio","App"].contains(kind)
    var skip=Set<String>()
    if !args.contains("--undo") && kind != "App" {
        let pci=text(try run("/usr/sbin/ioreg",["-r","-c","IOPCIDevice","-d1","-w0"]))
        let cpu=text(try run("/usr/sbin/sysctl",["-n","machdep.cpu.brand_string"]))
        if kind != "Touch" {try need(pci.contains("pci1d05,e005") && pci.contains("pci1002,1900") && cpu.contains("H 255"),"此包仅适用于星耀 14 H 255")}
        let usb=try PropertyListSerialization.propertyList(from:run("/usr/sbin/ioreg",["-a","-r","-c","IOUSBHostDevice","-d1"]),format:nil) as? [Dict] ?? []
        if usb.filter({$0["idVendor"] as? Int==10248 && $0["idProduct"] as? Int==5497}).count != 1 {skip.insert("NativeTouchID.kext")}
        if !pci.contains("pci1022,1668") || !pci.contains("pci1022,1669"){skip.insert("OpenUSB4.kext")}
        if !pci.contains("pci8086,2725"){skip.formUnion(["XY74WiFi.kext","XY74BT.kext","IntelBluetoothFirmware.kext","BlueToolFixup.kext"])}
        try need(!(kind=="USB4" && skip.contains("OpenUSB4.kext")) && !(kind=="Touch" && skip.contains("NativeTouchID.kext")),"未检测到匹配设备")
        if !skip.isEmpty {print("跳过未匹配设备",skip.sorted())}
    }
    if args.contains("--probe"){return}
    try need(geteuid()==0,"需要管理员授权");umask(0o022);try store.mkdir()
    let fd=open(store.at("lock").path,O_CREAT|O_RDWR,0o600);try need(fd>=0 && flock(fd,LOCK_EX|LOCK_NB)==0,"已有安装在进行")
    defer {close(fd);if let d=mounted {_ = try? run("/usr/sbin/diskutil",["unmount",d])}}
    if let id=option("--undo") {
        try need(id.range(of:"^[0-9a-f]{12}$",options:.regularExpression) != nil,"无效备份编号")
        let b=store.at(id);try need(!b.at("restored").exists,"已回退")
        let r=try JSONDecoder().decode(Receipt.self,from:Data(contentsOf:b.at("receipt.json")))
        let e=try r.esp.map{try volume(kind,$0).0};try undo(b,r,e);return
    }
    let tmp=store.at(UUID().uuidString);try tmp.mkdir();defer{try? tmp.remove()}
    let target=try efiNeeded ? volume(kind):nil,e=target?.0
    let boot=try efiNeeded ? config(kind,e,tmp,skip):[]
    var ops=plan.operations.filter{!($0.source.hasPrefix("Touch/") && skip.contains("NativeTouchID.kext")) && !($0.mode=="default" && fm.fileExists(atPath:$0.dest))}
    if ["All","Touch"].contains(kind) && !skip.contains("NativeTouchID.kext") {
        let local=URL(fileURLWithPath:"/private/etc/pam.d/sudo_local"),sudo=try String(contentsOfFile:"/private/etc/pam.d/sudo",encoding:.utf8)
        if !local.exists && !local.link && sudo.contains("sudo_local") && sudo.contains("pam_opendirectory.so") {
            try Data("auth sufficient pam_tid.so\n".utf8).write(to:tmp.at("sudo_local"));ops.append(Item(dest:local.path,source:"sudo_local",mode:"stage"))
        }
    }
    if kind=="All" {ops.append(Item(dest:kc.path,source:"",mode:"kc"))};ops+=boot
    let b=store.at(String(UUID().uuidString.replacingOccurrences(of:"-",with:"").lowercased().prefix(12)));try b.mkdir()
    for (i,op) in ops.enumerated(){let f=try path(op.dest,e);try secure(f);if f.exists || f.link{try run("/bin/cp",["-a",f.path,b.at(String(i)).path])}}
    let receipt=Receipt(esp:target?.1,paths:ops.map{$0.dest});try JSONEncoder().encode(receipt).write(to:b.at("receipt.json"))
    print("回退命令 bash Install.command --undo",b.lastPathComponent);fflush(stdout)
    do {
        for op in ops {
            let f=try path(op.dest,e)
            switch op.mode {
            case "kc":try run("/bin/bash",["/Users/Shared/gpu/kinst.sh"],["BK":b.path])
            case "link":try replace(f,URL(fileURLWithPath:op.source),true)
            case "stage":try replace(f,tmp.at(op.source))
            default:try replace(f,parts.at(op.source))
            }
        }
        sync();print("安装完成，请手动重启。打开控制中心查看驱动体检。")
    } catch {try undo(b,receipt,e);throw error}
}
do {try main()} catch {fputs("\(error.localizedDescription)\n",stderr);exit(1)}
