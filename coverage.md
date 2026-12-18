# Decompilation coverage

Ghidra 11.4.2 produced 1,024 function listings for this image. The combined
file includes 1,002, including compiler and runtime routines. The selection
omits 22 listings flagged by process manipulation, dynamic API lookup,
launcher update, networking and authentication references. These totals
measure exported listings only. They do not measure original source coverage.

Search pseudocode.c for FUN_14000a950 to inspect the RKA2 reader.
Its magic comparison uses 0x32414b52 and its variable-length metadata
uses a stride of 0x40. The independent Python reader verifies record
boundaries by consuming exactly 61,966,686 bytes across all 149 entries.
