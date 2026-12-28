DefinitionBlock ("", "SSDT", 2, "XYHPT", "XYIDLE", 1)
{
    External (\_SB.PCI0.LPC0.EC0, DeviceObj)
    External (\_SB.LID._LID, MethodObj)
    Scope (\_SB) {
        Method (LPS0, 0, NotSerialized) {
            If (_OSI ("Darwin") && CondRefOf (\_SB.PCI0.LPC0.EC0) && CondRefOf (\_SB.LID._LID)) {
                Return (One)
            }
            Return (Zero)
        }
    }
    Scope (\_GPE) {
        Method (LXEN, 0, NotSerialized) { Return (\_SB.LPS0 ()) }
    }
}
