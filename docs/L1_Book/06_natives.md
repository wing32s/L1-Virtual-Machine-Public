# 6. Natives and binding

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Normative. [The registry](../../spec/README.md).

## 6.1 Natives and ordinals

A **native** is a routine the runtime provides: float arithmetic, string handling, conversions and the machine's services. Each has an **ordinal**, its number in the [native reference](../technical_specs/native_reference.md). Ordinals are the same on every machine, and the list only grows: an ordinal, once given, is never changed or reused, even for a retired native.

## 6.2 Calling one

Bytecode calls a native in one of two ways:

- **CALL** (`$D0 hi lo`). The object lists the call among its **native-call records** (the operand's offset and the native's ordinal). The linker MUST write the native's address over the operand, so the CALL runs the native and not L1 code there. [L1-6.2-1] The operand's value in the object is not meaningful.
- **CALL slot** (`$10-$3F`, one byte). The object's **short-call table** lists up to 48 natives in slot order; slot k is opcode `$10 + k`. The runtime MUST bind each slot to its native. A slot past the table is a corrupt object, and the linker refuses it. [L1-6.2-2]

Either way, the native's arguments are cells the caller pushed, the first argument first, so the last is on top. The native pops them all, then pushes its results in order. Each native's **stack picture** in the reference is exact. A *variable* native (ARRAY_ADDR's index count, DIM_ALLOC and CLR_RESET moving the stack) says what it does instead, and a *no-return* native (ERR_RAISE, RESUME, LOAD) never comes back the ordinary way. A native MUST NOT change any other cell on the stack. [L1-6.2-3]

A native that allocates may collect strings (chapter 4); its heap entry says so.

The planned [extended typed operations](../technical_specs/type_spec.md#36-extended-typed-operations) carry the same type/format descriptors as variables. Native/software helpers are possible implementations selected by the machine tools; their exact operand/result shapes, aliasing, conversion and failure rules must be defined before helper ordinals are appended. The opcode/operation/descriptor contract is shared by frontend and machine audiences even when link lowering emits helper calls. Existing FLOAT_* entries retain their legacy meanings. New profile capabilities will be supplied explicitly or refused; the fixed image does not gain a typed service simply because its descriptor or ordinal is defined.

## 6.3 What an object needs

The object's header lists:

- **the natives it needs**: every native it calls, by CALL or slot;
- **build features**: forms a runtime MAY leave out of an interpreter that doesn't need them, such as the float accumulator, line markers or frames. [L1-6.3-1]

A runtime MUST NOT rely on these lists alone. **The bytes decide**: every instruction the object contains needs its own feature, and some need natives. The float accumulator's operations run FLOAT_ADD and its relatives, FINT runs FLOAT_TO_INT_SAFE, FITOF runs INT_TO_FLOAT_SAFE, and FNEXT runs FLOAT_NEXT. A linker that decodes the object (chapter 2) knows all of them, and MUST provide them whether or not the header lists them. [L1-6.3-2]

## 6.4 Refusal

A runtime MUST refuse an object, naming what's missing, if it calls a native the machine doesn't provide. [L1-6.4-1] If it reaches such a call anyway, it stops with SYNTAX, as for an instruction it doesn't run. The native reference names, for each native, the machines that run it, and those that only **stub** it: the routine is there, but the service behind it isn't (the Atari's keyboard and files, today). A stubbed native stops with UNIMPLEMENTED COMMAND. A conforming runtime MUST NOT stub silently: every stub MUST stop the program the same way. [L1-6.4-2]

## 6.5 Machine-specific natives

Most natives are portable services, with the same contract on every machine. A few name a machine's own facility. USR calls the machine code at its USR vector; the clock (TI), LOAD/SAVE/VERIFY and the Commodore DOS natives are bound to Commodore services today. Whether each is portable is an open question for the portability audit, and their records say so. An object that uses machine-specific statements (PEEK, POKE, SYS, WAIT, USR) carries that flag in its header.
