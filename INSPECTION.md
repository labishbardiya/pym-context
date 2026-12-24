# Inspection record

Observed with [REA](https://github.com/morluto/rea) 6.9.0 using `rea inspect-macho PATH --format json` on macOS. Both subjects were arm64 Mach-O files. SHA-256 identifies tested bytes only.

| Artifact | SHA-256 |
|---|---|
| RTK 1.4.0 executable | d71e2d679cd350e90631a4c606a5efe4370924ae2740fbc30ba5c3975eb27f33 |
| Headroom 0.46.0 _core.abi3.so | 57f1bca5eb58fe48efcaaa8766a86250a63618754cd9e1adc94c4526daabb16c |
| Headroom macOS arm64 wheel | 6ffb61605c699c251fdbf2a7382c68568869e13565fa3b88961717775fa6e7e1 |

Observed via CLI help and isolated reads of standard library files. [RTK](https://github.com/rtk-ai/rtk) exposes read levels and a structural preview. Default read retained all source tokens. Minimal mode and previews shortened output, sometimes dropping exact reference text.

Observed via wheel metadata and installed Python code. [Headroom](https://github.com/headroomlabs-ai/headroom) exposes headroom.cli.main:main. The tested library entry point headroom/compress.py calls pipeline.apply at line 319 in the installed version. The raw report records router annotations for each tool message. Recent source protection and structured-data conversion explain different outputs. The native inspector established artifact identity and layout. Behavior was measured through public interfaces.

Inference for implementation. Selecting the relevant scope before serialization can remove irrelevant material without rewriting source. Require complete selected definitions, matched events and explicit recovery via full reads. Unverified areas include provider billing, live proxy behavior, and whether a particular agent selects the right scope.
