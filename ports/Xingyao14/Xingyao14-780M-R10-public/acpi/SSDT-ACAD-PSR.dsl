/*
 * Intel ACPI Component Architecture
 * AML/ASL+ Disassembler version 20241212 (32-bit version)
 * Copyright (c) 2000 - 2023 Intel Corporation
 * 
 * Disassembling to symbolic ASL+ operators
 *
 * Disassembly of SSDT-ACAD-PSR.aml
 *
 * Original Table Header:
 *     Signature        "SSDT"
 *     Length           0x0000009E (158)
 *     Revision         0x02
 *     Checksum         0x80
 *     OEM ID           "OCFIX"
 *     OEM Table ID     "ACADPSR"
 *     OEM Revision     0x00000000 (0)
 *     Compiler ID      "INTL"
 *     Compiler Version 0x20241212 (539234834)
 */
DefinitionBlock ("", "SSDT", 2, "OCFIX", "ACADPSR", 0x00000000)
{
    External (_SB_.ACAD, DeviceObj)
    External (_SB_.ACAD.XPSR, MethodObj)    // 0 Arguments
    External (_SB_.PCI0.LPC0.EC0_.ACIN, FieldUnitObj)

    Scope (\_SB.ACAD)
    {
        Method (_PSR, 0, NotSerialized)  // _PSR: Power Source
        {
            If (_OSI ("Darwin"))
            {
                Return (\_SB.PCI0.LPC0.EC0.ACIN) /* External reference */
            }

            Return (XPSR ())
        }
    }
}

