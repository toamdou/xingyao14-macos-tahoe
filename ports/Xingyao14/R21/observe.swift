import AppKit
import Foundation
import IOKit.ps
let log=URL(fileURLWithPath:CommandLine.arguments[1])
func record(_ event:String){
 let proc=Process(), pipe=Pipe()
 proc.executableURL=URL(fileURLWithPath:"/usr/sbin/sysctl")
 proc.arguments="phxs0ix_stat phxs0ix_blockers phxs0ix_gpio_diag phxs0ix_gpio_pin2 phxs0ix_d3hot_count phx_pm_dcn_s0i3_rc phxvcn phxmmvm phxfb_bl_dark phxfb_zerocopy phxfb_zc_faults nvaccel_iop_ok nvaccel_iop_fail phx_hang_kills".split(separator:" ").map{"debug."+$0}
 proc.standardOutput=pipe;proc.standardError=FileHandle.nullDevice
 guard (try? proc.run()) != nil else{return}
 let data=pipe.fileHandleForReading.readDataToEndOfFile();proc.waitUntilExit()
 let source=IOPSGetProvidingPowerSourceType(nil)?.takeUnretainedValue() as String? ?? "unknown"
 var out=(try? Data(contentsOf:log)) ?? Data();if out.count>524288 {out=Data()}
 out.append(Data("\n\(Date()) \(source) \(event)\n".utf8));out.append(data);try? out.write(to:log,options:.atomic)
}
let nc=NSWorkspace.shared.notificationCenter
for n in [NSWorkspace.screensDidSleepNotification,NSWorkspace.screensDidWakeNotification,NSWorkspace.willSleepNotification,NSWorkspace.didWakeNotification] {
 nc.addObserver(forName:n,object:nil,queue:.main){ note in
  record(note.name.rawValue)
  if note.name==NSWorkspace.didWakeNotification {DispatchQueue.main.asyncAfter(deadline:.now()+20){record("wake+20")}}
 }
}
record("start");RunLoop.main.run()
