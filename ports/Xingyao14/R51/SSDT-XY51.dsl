DefinitionBlock ("", "SSDT", 2, "XYHPT", "XY51PEP", 1)
{
    External (\_SB.PCI0.LPC0.EC0, DeviceObj)
    External (\_SB.PEP._DSM, MethodObj)
    Scope (\_SB.PCI0.LPC0.EC0) {
        Method (X5DS, 1, Serialized) {
            If (CondRefOf (\_SB.PEP._DSM)) {
                Return (\_SB.PEP._DSM (ToUUID ("11e00d56-ce64-47ce-837b-1f898f9aa461"), Zero, Arg0, Package () {}))
            }
            Return (Ones)
        }
        Method (X5C0, 0, Serialized) { Return (X5DS (Zero)) }
        Method (X5E7, 0, Serialized) { Return (X5DS (0x07)) }
        Method (X5E8, 0, Serialized) { Return (X5DS (0x08)) }
    }
}
