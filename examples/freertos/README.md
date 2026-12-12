# FreeRTOS PSP fault demo

This demo runs one task with the FreeRTOS Cortex-M3 port on QEMU's `mps2-an385`
machine. The task logs a message, confirms that it is using PSP, and triggers a
precise bus fault. After the warm reset, lastwords prints the recovered fault.

Run it from the repository root:

```sh
make freertos
```

The build pins the FreeRTOS-Kernel revision in the local Makefile. The checker
verifies both the recovered fault details and that the captured stack pointer is
inside the FreeRTOS heap rather than the main stack.
