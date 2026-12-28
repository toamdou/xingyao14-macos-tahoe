DefinitionBlock ("", "SSDT", 2, "XNGYAO", "XNHOTKEY", 0)
{
    External (\_SB.PCI0.LPC0.EC0, DeviceObj)
    External (\_SB.PCI0.LPC0.KBC0, DeviceObj)
    External (\_SB.PCI0.LPC0.EC0.XQ0A, MethodObj)
    External (\_SB.PCI0.LPC0.EC0.XQ0B, MethodObj)

    Scope (\_SB.PCI0.LPC0.EC0)
    {
        Method (_Q0A, 0, NotSerialized)
        {
            If (_OSI ("Darwin"))
            {
                // Extended PS/2 05, make and break (VoodooPS2 brightness down).
                Notify (\_SB.PCI0.LPC0.KBC0, 0x0405)
            }
            Else
            {
                XQ0A ()
            }
        }

        Method (_Q0B, 0, NotSerialized)
        {
            If (_OSI ("Darwin"))
            {
                // Extended PS/2 06, make and break (VoodooPS2 brightness up).
                Notify (\_SB.PCI0.LPC0.KBC0, 0x0406)
            }
            Else
            {
                XQ0B ()
            }
        }
    }
}
