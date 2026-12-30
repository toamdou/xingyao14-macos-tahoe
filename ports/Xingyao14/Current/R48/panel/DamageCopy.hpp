#pragma once

// The BGRA SSE loop in PhxAccel saves XMM0..9 for us. Enter with r12
// (source), r15 (destination), and rax (bytes). Return to its FPU restore
// with the same advances and ZF as the original loop.
extern "C" {
[[gnu::used]] uintptr_t xingyaoDamageCopyResume;
[[gnu::used]] uint32_t xingyaoDamageCopyEnabled;
[[gnu::used]] SInt64 xingyaoDamageBytesSkipped;
void xingyaoDamageCopyRow();
}

asm(
    ".text\n"
    ".p2align 4\n"
    ".globl _xingyaoDamageCopyRow\n"
    "_xingyaoDamageCopyRow:\n"
    "cmpl $0, _xingyaoDamageCopyEnabled(%rip)\n"
    "je 5f\n"
    "testq $63, %r12\n"
    "jnz 5f\n"
    "testq $63, %r15\n"
    "jnz 5f\n"
    "pushq %r10\n"
    "pushq %r11\n"
    "xorl %r10d, %r10d\n"
    "movl $4, %r11d\n"
    // Compare the actual scanout, including pixels modified by another
    // software writer. Each block is copied unless all 64 bytes match.
    "1:\n"
    "movntdqa 0(%r12), %xmm0\n"
    "movntdqa 16(%r12), %xmm1\n"
    "movntdqa 32(%r12), %xmm2\n"
    "movntdqa 48(%r12), %xmm3\n"
    "movntdqa 0(%r15), %xmm4\n"
    "movntdqa 16(%r15), %xmm5\n"
    "movntdqa 32(%r15), %xmm6\n"
    "movntdqa 48(%r15), %xmm7\n"
    "pxor %xmm0, %xmm4\n"
    "pxor %xmm1, %xmm5\n"
    "pxor %xmm2, %xmm6\n"
    "pxor %xmm3, %xmm7\n"
    "por %xmm5, %xmm4\n"
    "por %xmm7, %xmm6\n"
    "por %xmm6, %xmm4\n"
    "ptest %xmm4, %xmm4\n"
    "jnz 2f\n"
    "addq $64, %r10\n"
    "jmp 3f\n"
    "2:\n"
    "movntdq %xmm0, 0(%r15)\n"
    "movntdq %xmm1, 16(%r15)\n"
    "movntdq %xmm2, 32(%r15)\n"
    "movntdq %xmm3, 48(%r15)\n"
    "decl %r11d\n"
    "3:\n"
    "addq $64, %r12\n"
    "addq $64, %r15\n"
    "subq $64, %rax\n"
    "jz 4f\n"
    "testl %r11d, %r11d\n"
    "jnz 1b\n"
    // After four changed blocks, stream the rest of this row as before.
    "4:\n"
    "testq %r10, %r10\n"
    "jz 6f\n"
    "lock addq %r10, _xingyaoDamageBytesSkipped(%rip)\n"
    "6:\n"
    "popq %r11\n"
    "popq %r10\n"
    "testq %rax, %rax\n"
    "jz 7f\n"
    "5:\n"
    "movntdqa 0(%r12), %xmm0\n"
    "movntdqa 16(%r12), %xmm1\n"
    "movntdqa 32(%r12), %xmm2\n"
    "movntdqa 48(%r12), %xmm3\n"
    "movntdq %xmm0, 0(%r15)\n"
    "movntdq %xmm1, 16(%r15)\n"
    "movntdq %xmm2, 32(%r15)\n"
    "movntdq %xmm3, 48(%r15)\n"
    "addq $64, %r12\n"
    "addq $64, %r15\n"
    "subq $64, %rax\n"
    "jnz 5b\n"
    "7:\n"
    "jmpq *_xingyaoDamageCopyResume(%rip)\n"
);
