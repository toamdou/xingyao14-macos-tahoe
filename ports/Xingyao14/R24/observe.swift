import AppKit
import Foundation
import IOKit.ps
let log=URL(fileURLWithPath:CommandLine.arguments[1])
func record(_ event:String){
 let proc=Process(), pipe=Pipe()
 proc.executableURL=URL(fileURLWithPath:"/usr/sbin/sysctl")
 proc.arguments="phxs0ix_stat phxs0ix_sleeps phxs0ix_last_ms phxs0ix_s0i3_last_ms phxs0ix_s0i3_last_us phxs0ix_swdrips_last_us phxs0ix_pci_d0 phxs0ix_blockers phxs0ix_gpe0_sts_wake phxs0ix_pm1_sts_wake phx_pm_race_idle_cap phx_pm_gfxoff_delay_ms phx_pm_socket_mw_avg phxs0ix_d3hot phx_pm_dcn_s0i3 phx_pm_vcn_s0i3 phxfb_zc_flips phxs0ix_gpio_diag phxs0ix_gpio_pin2 phxs0ix_d3hot_count phx_pm_dcn_s0i3_rc phxvcn phxmmvm phxfb_bl_dark phxfb_zerocopy phxfb_zc_faults nvaccel_iop_ok nvaccel_iop_fail phx_hang_kills xy24_pep xy24_entered xy24_exited xy24_usb xy24_kb_boot xy24_kb_sleep xy24_kb_wake xy24_kb".split(separator:" ").map{"debug."+$0}
 proc.standardOutput=pipe;proc.standardError=FileHandle.nullDevice
 guard (try? proc.run()) != nil else{return}
 let data=pipe.fileHandleForReading.readDataToEndOfFile();proc.waitUntilExit()
 let source=IOPSGetProvidingPowerSourceType(nil)?.takeUnretainedValue() as String? ?? "unknown"
 let info=IOPSCopyPowerSourcesInfo().takeRetainedValue()
 let sources=IOPSCopyPowerSourcesList(info).takeRetainedValue() as NSArray
 var pct = -1
 for item in sources {
  if let desc=IOPSGetPowerSourceDescription(info,item as CFTypeRef)?.takeUnretainedValue() as? [String:Any], (desc["Type"] as? String)=="InternalBattery" {pct=desc["Current Capacity"] as? Int ?? -1}
 }
 var out=(try? Data(contentsOf:log)) ?? Data();if out.count>524288 {out=Data()}
 out.append(Data("\n\(Date()) \(source) pct=\(pct) \(event)\n".utf8));out.append(data);try? out.write(to:log,options:.atomic)
}
let nc=NSWorkspace.shared.notificationCenter
for n in [NSWorkspace.screensDidSleepNotification,NSWorkspace.screensDidWakeNotification,NSWorkspace.willSleepNotification,NSWorkspace.didWakeNotification] {
 nc.addObserver(forName:n,object:nil,queue:.main){ note in
  record(note.name.rawValue)
  if note.name==NSWorkspace.didWakeNotification {DispatchQueue.main.asyncAfter(deadline:.now()+20){record("wake+20")}}
 }
}
var lastSource=""
func changed(_ ctx:UnsafeMutableRawPointer?){
 let current=IOPSGetProvidingPowerSourceType(nil)?.takeUnretainedValue() as String? ?? "unknown"
 if current != lastSource {lastSource=current;record("source");DispatchQueue.main.asyncAfter(deadline:.now()+15){record("source+15")}}
}
if let source=IOPSNotificationCreateRunLoopSource(changed,nil)?.takeRetainedValue(){CFRunLoopAddSource(CFRunLoopGetMain(),source,.defaultMode)}
changed(nil);RunLoop.main.run()
