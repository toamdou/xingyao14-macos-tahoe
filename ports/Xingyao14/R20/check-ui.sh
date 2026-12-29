set -eu
export TMPDIR=$PWD/R20/tmp
p=XingyaoControlCenter/Sources/XingyaoControlCenter
{
sed '/^struct Telemetry/,$d' "$p/Telemetry.swift" | sed '/^func extractIntAfter/,/^}/!b'
} | awk '/^func extractIntAfter/{f=1} {print} f&&/^}/{exit}' > R20/live.swift
sed -n '/^enum ControlBridge {/,/^    func xyz/p' "$p/ControlBridge.swift" | awk '/static func read\(/{f=1}{print}f&&/^    }/{exit}' >> R20/live.swift
echo '}' >> R20/live.swift
sed '/^struct PowerLabCard/,$d' "$p/PowerLab.swift" >> R20/live.swift
sed '/^    static func report/,$d' "$p/Maintenance.swift" >> R20/live.swift
cat >> R20/live.swift <<'SWIFT'
}
let p=PowerLab.collect(),m=MachineAudit.modules()
print(p.scheduler,p.ready,p.sleepState,p.masks,p.expected,p.tier,p.power)
print(MachineAudit.count("OpenUSB4"),MachineAudit.count("IOThunderboltController"),m.count)
for id in ["EB116903","7E490B0E","A5CDB962","E8BF8B59"] {precondition(m.contains{$0.contains(id)})}
SWIFT
swiftc -module-cache-path "$TMPDIR/modules" R20/live.swift -o R20/live
R20/live
