DefinitionBlock ("", "SSDT", 2, "XNGYAO", "XNPMREAD", 0)
{
    External (\DPTC, FieldUnitObj)
    External (\_SB.PCI0.LPC0.ECOK, MethodObj)
    External (\_SB.PCI0.LPC0.EC0, DeviceObj)
    External (\_SB.PCI0.LPC0.EC0.FTVL, FieldUnitObj)
    External (\_SB.PCI0.LPC0.EC0.FNS0, FieldUnitObj)
    External (\_SB.PCI0.LPC0.EC0.FNS1, FieldUnitObj)
    External (\_SB.PCI0.LPC0.EC0.TEMP, FieldUnitObj)

    Scope (\_SB)
    {
        Device (XYPM)
        {
            Name (_HID, "XNG0001")
            Method (_STA, 0, NotSerialized)
            {
                If (_OSI ("Darwin")) { Return (0x0F) }
                Return (Zero)
            }

            Method (XYTS, 0, Serialized)
            {
                Local0 = Package (0x06) { Zero, Zero, Zero, Zero, Zero, Zero }
                If (\_SB.PCI0.LPC0.ECOK ())
                {
                    Local0 [0] = One
                    Local0 [1] = \_SB.PCI0.LPC0.EC0.FTVL
                    Local0 [2] = \_SB.PCI0.LPC0.EC0.FNS0
                    Local0 [3] = \_SB.PCI0.LPC0.EC0.FNS1
                    Local0 [4] = \_SB.PCI0.LPC0.EC0.TEMP
                    Local0 [5] = \DPTC
                }
                Return (Local0)
            }
        }
    }
}
