/*
 * Intel ACPI Component Architecture
 * AML/ASL+ Disassembler version 20241212 (32-bit version)
 * Copyright (c) 2000 - 2023 Intel Corporation
 * 
 * Disassembling to symbolic ASL+ operators
 *
 * Disassembly of SSDT-XINGYAO-ALIB.aml
 *
 * Original Table Header:
 *     Signature        "SSDT"
 *     Length           0x00000093 (147)
 *     Revision         0x02
 *     Checksum         0x32
 *     OEM ID           "OCFIX"
 *     OEM Table ID     "XNALIB"
 *     OEM Revision     0x00000000 (0)
 *     Compiler ID      "INTL"
 *     Compiler Version 0x20241212 (539234834)
 */
DefinitionBlock ("", "SSDT", 2, "OCFIX", "XNALIB", 0x00000000)
{
    External (_SB_.A032, MethodObj)    // 1 Arguments

    Scope (\_SB)
    {
        Method (XHFX, 1, NotSerialized)
        {
            If ((_OSI ("Darwin") && (ObjectType (Arg0) == 0x03)))
            {
                If ((((SizeOf (Arg0) == 0x07) && (DerefOf (Arg0 [Zero]
                    ) == 0x07)) && (DerefOf (Arg0 [One]) == Zero)))
                {
                    Local0 = DerefOf (Arg0 [0x02])
                    If (((Local0 >= 0x05) && (Local0 <= 0x07)))
                    {
                        A032 (Arg0)
                        Return (Zero)
                    }
                }
            }

            Return (A032 (Arg0))
        }
    }
}

