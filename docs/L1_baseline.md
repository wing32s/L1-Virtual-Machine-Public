# L1 baseline 2

> **Specification:** LSR 1, *L1 bytecode*, version 2.6 (Maintenance Release). Informative. [The registry](../spec/README.md).

**Generated** by the toolchain from the [contract](technical_specs/l1_contract.py), the [fixtures](../conformance/README.md) and the conformance run at commit `8fbb33dd75` (evidence). A test fails while it is out of date.

What each machine supports: an instruction or native is **supported** on a machine when a fixture covering it, claimed for that machine, passed there. **Unproven**: in the baseline, no fixture covers it there (most are services whose effects aren't console text). **Stubbed**: built there, but its service is a stub that stops with UNIMPLEMENTED COMMAND. **Not built**: that machine's interpreter doesn't have it. **Refused**: a placeholder, retired or undefined byte, refused at link time and trapped at run time. **Outside**: implemented, but no front end emits it, so not part of baseline 2. The definitions are the [L1 book](L1_Book/README.md)'s.

## Summary

| | C64 | Plus/4 | Atari |
|---|---:|---:|---:|
| Instruction forms: supported | 78 | 78 | 71 |
| Instruction forms: unproven | 1 | 1 | 7 |
| Instruction forms: stubbed | 0 | 0 | 1 |
| Instruction forms: refused | 19 | 19 | 19 |
| Instruction forms: outside | 6 | 6 | 6 |
| Natives: supported | 88 | 89 | 55 |
| Natives: unproven | 67 | 66 | 44 |
| Natives: not built | 0 | 0 | 56 |
| Natives: outside | 27 | 27 | 27 |

## Instructions

| Bytes | Instruction | C64 | Plus/4 | Atari |
|---|---|---|---|---|
| `$00` | BR | supported (branches) | supported (branches) | supported (branches) |
| `$01` | BR rel | supported (branches) | supported (branches) | supported (branches) |
| `$02` | LINE +n | supported (line_step_long) | supported (line_step_long) | supported (line_step_long) |
| `$03-$0F` | LINE +k | supported (line_step) | supported (line_step) | supported (line_step) |
| `$10-$3F` | CALL slot | supported (short_calls) | supported (short_calls) | supported (short_calls) |
| `$40` | BNZ | supported (branches, frames) | supported (branches, frames) | supported (branches, frames) |
| `$41` | BNZ rel | supported (branches) | supported (branches) | supported (branches) |
| `$42` | GOSUB rel | supported (branches) | supported (branches) | supported (branches) |
| `$43-$4F` | unassigned | refused | refused | refused |
| `$50-$7F` | LAD data | supported (memory) | supported (memory) | supported (memory) |
| `$80` | HALT | supported (arithmetic, arrays, asc_empty, branches, chr_range, clock, comparisons, console_input_channel, console_io, core, float_accumulator, float_div_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_table, log_zero, loops, memory, mid_start_zero, more_strings, no_key, number_text, port_calls, read_check, rnd_range, run_time_dim, short_calls, sound_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, text_screen_calls, to_int_range, to_uint_negative, trap_resume, val, xlat) | supported (arithmetic, arrays, asc_empty, branches, chr_range, clock, comparisons, console_input_channel, console_io, core, float_accumulator, float_div_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_table, log_zero, loops, memory, mid_start_zero, more_strings, no_key, number_text, port_calls, read_check, rnd_range, run_time_dim, short_calls, sound_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, text_screen_calls, to_int_wraps, to_uint_negative, trap_resume, val, xlat) | supported (arithmetic, arrays, asc_empty, branches, chr_range, comparisons, core, float_accumulator, float_div_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, line_table, log_zero, loops, memory, mid_start_zero, number_text, read_check, rnd_range, run_time_dim, short_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, to_uint_negative, trap_resume, val) |
| `$81` | ADD | supported (arithmetic, arrays, memory, run_time_dim, xlat) | supported (arithmetic, arrays, memory, run_time_dim, xlat) | supported (arithmetic, arrays, memory, run_time_dim) |
| `$82` | SUB | supported (arithmetic, frames) | supported (arithmetic, frames) | supported (arithmetic, frames) |
| `$83` | MUL | supported (arithmetic) | supported (arithmetic) | supported (arithmetic) |
| `$84` | DIV | supported (arithmetic) | supported (arithmetic) | supported (arithmetic) |
| `$85` | MOD | supported (arithmetic) | supported (arithmetic) | supported (arithmetic) |
| `$86` | NEG | refused | refused | refused |
| `$87` | NOT | supported (comparisons) | supported (comparisons) | supported (comparisons) |
| `$88` | SETE | supported (comparisons) | supported (comparisons) | supported (comparisons) |
| `$89` | SETLT | supported (comparisons, rnd_range) | supported (comparisons, rnd_range) | supported (comparisons, rnd_range) |
| `$8A` | SETGT | supported (comparisons, frames, rnd_range) | supported (comparisons, frames, rnd_range) | supported (comparisons, frames, rnd_range) |
| `$8B` | SWAP | supported (comparisons, frame_strings, frames, input_fields, more_strings, rnd_range, strings) | supported (comparisons, frame_strings, frames, input_fields, more_strings, rnd_range, strings) | supported (comparisons, frame_strings, frames, rnd_range, strings) |
| `$8C` | RET | supported (branches) | supported (branches) | supported (branches) |
| `$8D` | RAV | supported (arrays, asc_empty, clock, frame_strings, frames, input_fields, loops, memory, more_strings, rnd_range, run_time_dim, strings) | supported (arrays, asc_empty, clock, frame_strings, frames, input_fields, loops, memory, more_strings, rnd_range, run_time_dim, strings) | supported (arrays, asc_empty, frame_strings, frames, loops, memory, rnd_range, run_time_dim, strings) |
| `$8E` | STO | supported (arrays, frame_strings, frames, input_fields, loops, memory, more_strings, rnd_range, run_time_dim, strings) | supported (arrays, frame_strings, frames, input_fields, loops, memory, more_strings, rnd_range, run_time_dim, strings) | supported (arrays, frame_strings, frames, loops, memory, rnd_range, run_time_dim, strings) |
| `$8F` | INC | outside | outside | outside |
| `$90` | INB | refused | refused | refused |
| `$91` | OUTB | refused | refused | refused |
| `$92` | OPEN | supported (console_input_channel, console_io) | supported (console_input_channel, console_io) | stubbed |
| `$93` | CLOSE | supported (console_input_channel, console_io) | supported (console_input_channel, console_io) | unproven |
| `$94` | READ | refused | refused | refused |
| `$95` | WRITE | supported (arithmetic, arrays, asc_empty, branches, chr_range, clock, comparisons, console_input_channel, console_io, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_big, line_step, line_step_long, line_table, log_zero, loops, memory, mid_start_zero, more_strings, no_key, number_text, port_calls, read_check, reline, rnd_range, run_time_dim, short_calls, sound_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, text_screen_calls, to_int_range, to_uint_negative, trap_resume, val, xlat) | supported (arithmetic, arrays, asc_empty, branches, chr_range, clock, comparisons, console_input_channel, console_io, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_big, line_step, line_step_long, line_table, log_zero, loops, memory, mid_start_zero, more_strings, no_key, number_text, port_calls, read_check, reline, rnd_range, run_time_dim, short_calls, sound_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, text_screen_calls, to_int_wraps, to_uint_negative, trap_resume, val, xlat) | supported (arithmetic, arrays, asc_empty, branches, chr_range, comparisons, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, line_big, line_step, line_step_long, line_table, log_zero, loops, memory, mid_start_zero, number_text, read_check, reline, rnd_range, run_time_dim, short_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, to_uint_negative, trap_resume, val) |
| `$96` | LASTERROR | refused | refused | refused |
| `$97` | GETIN | supported (no_key) | supported (no_key) | unproven |
| `$98` | PRINTI | supported (arithmetic, arrays, clock, comparisons, console_input_channel, console_io, core, error_after_output, float_accumulator, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, loops, memory, more_strings, no_key, port_calls, rnd_range, run_time_dim, short_calls, sound_calls, strings, text_screen_calls, trap_resume, val, xlat) | supported (arithmetic, arrays, clock, comparisons, console_input_channel, console_io, core, error_after_output, float_accumulator, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, loops, memory, more_strings, no_key, port_calls, rnd_range, run_time_dim, short_calls, sound_calls, strings, text_screen_calls, to_int_wraps, trap_resume, val, xlat) | supported (arithmetic, arrays, comparisons, core, error_after_output, float_accumulator, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, loops, memory, rnd_range, run_time_dim, short_calls, strings, trap_resume, val) |
| `$99` | LOAD | refused | refused | refused |
| `$9A` | SAVE | refused | refused | refused |
| `$9B` | DUP | unproven | unproven | unproven |
| `$9C` | VERIFY | refused | refused | refused |
| `$9D` | ALLOC | refused | refused | refused |
| `$9E` | BPEEK | supported (memory, xlat) | supported (memory, xlat) | supported (memory) |
| `$9F` | BPOKE | supported (memory) | supported (memory) | supported (memory) |
| `$A0-$AF` | LIC small | supported (arithmetic, arrays, asc_empty, branches, chr_range, clock, comparisons, console_input_channel, console_io, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_big, line_step, line_step_long, line_stmt, line_table, log_zero, loops, memory, mid_start_zero, more_strings, no_key, number_text, port_calls, read_check, reline, rnd_range, run_time_dim, short_calls, sound_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, text_screen_calls, to_int_range, to_uint_negative, trap_resume, val, xlat) | supported (arithmetic, arrays, asc_empty, branches, chr_range, clock, comparisons, console_input_channel, console_io, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_big, line_step, line_step_long, line_stmt, line_table, log_zero, loops, memory, mid_start_zero, more_strings, no_key, number_text, port_calls, read_check, reline, rnd_range, run_time_dim, short_calls, sound_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, text_screen_calls, to_int_wraps, to_uint_negative, trap_resume, val, xlat) | supported (arithmetic, arrays, asc_empty, branches, chr_range, comparisons, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, line_big, line_step, line_step_long, line_stmt, line_table, log_zero, loops, memory, mid_start_zero, number_text, read_check, reline, rnd_range, run_time_dim, short_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, to_uint_negative, trap_resume, val) |
| `$B0-$B7` | LIC medium | supported (arithmetic, arrays, asc_empty, branches, chr_range, clock, comparisons, console_input_channel, console_io, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_big, line_step, line_step_long, line_table, log_zero, loops, memory, mid_start_zero, more_strings, no_key, number_text, port_calls, read_check, reline, rnd_range, run_time_dim, short_calls, sound_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, text_screen_calls, to_int_range, to_uint_negative, trap_resume, val, xlat) | supported (arithmetic, arrays, asc_empty, branches, chr_range, clock, comparisons, console_input_channel, console_io, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_big, line_step, line_step_long, line_table, log_zero, loops, memory, mid_start_zero, more_strings, no_key, number_text, port_calls, read_check, reline, rnd_range, run_time_dim, short_calls, sound_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, text_screen_calls, to_int_wraps, to_uint_negative, trap_resume, val, xlat) | supported (arithmetic, arrays, asc_empty, branches, chr_range, comparisons, core, error_after_output, float_accumulator, float_div_zero, float_divide_by_zero, float_high_slots, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, line_big, line_step, line_step_long, line_table, log_zero, loops, memory, mid_start_zero, number_text, read_check, reline, rnd_range, run_time_dim, short_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, to_uint_negative, trap_resume, val) |
| `$B8` | LIC | supported (arithmetic, branches, comparisons, console_io, core, float_accumulator, float_natives, loops, memory, number_text, port_calls, rnd_range, short_calls, sound_calls, sqr_negative, strings, subscript_negative, text_screen_calls, to_uint_negative, trap_resume) | supported (arithmetic, branches, comparisons, console_io, core, float_accumulator, float_natives, loops, memory, number_text, port_calls, rnd_range, short_calls, sound_calls, sqr_negative, strings, subscript_negative, text_screen_calls, to_int_wraps, to_uint_negative, trap_resume) | supported (arithmetic, branches, comparisons, core, float_accumulator, float_natives, loops, memory, number_text, rnd_range, short_calls, sqr_negative, strings, subscript_negative, to_uint_negative, trap_resume) |
| `$B9` | FINT | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) |
| `$BA` | FITOF | supported (float_accumulator, float_divide_by_zero, float_high_slots) | supported (float_accumulator, float_divide_by_zero, float_high_slots) | supported (float_accumulator, float_divide_by_zero, float_high_slots) |
| `$BB` | FLDP | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$BC` | FSTP | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$BD-$BF` | undefined float byte | refused | refused | refused |
| `$C0` | LAD | supported (arrays, asc_empty, chr_range, clock, float_accumulator, float_div_zero, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_table, log_zero, loops, memory, mid_start_zero, more_strings, number_text, read_check, rnd_range, run_time_dim, short_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, to_int_range, to_uint_negative, val, xlat) | supported (arrays, asc_empty, chr_range, clock, float_accumulator, float_div_zero, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, input_fields, line_table, log_zero, loops, memory, mid_start_zero, more_strings, number_text, read_check, rnd_range, run_time_dim, short_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, to_int_wraps, to_uint_negative, val, xlat) | supported (arrays, asc_empty, chr_range, float_accumulator, float_div_zero, float_loop, float_natives, float_next_native, frame_strings, frames, functions_rounded, line_table, log_zero, loops, memory, mid_start_zero, number_text, read_check, rnd_range, run_time_dim, short_calls, sqr_negative, string_too_long, strings, subscript_negative, subscript_past_dim, syscall, to_uint_negative, val) |
| `$C1` | FLD slot | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$C2` | FST slot | supported (float_accumulator, float_divide_by_zero) | supported (float_accumulator, float_divide_by_zero) | supported (float_accumulator, float_divide_by_zero) |
| `$C3` | FADD slot | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$C4` | FSUB slot | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$C5` | FSUBR slot | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$C6` | FMUL slot | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$C7` | FDIV slot | supported (float_accumulator, float_divide_by_zero) | supported (float_accumulator, float_divide_by_zero) | supported (float_accumulator, float_divide_by_zero) |
| `$C8` | FDIVR slot | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$C9` | FCMP slot | supported (float_accumulator) | supported (float_accumulator) | supported (float_accumulator) |
| `$CA-$CE` | undefined slot form | refused | refused | refused |
| `$CF` | LAD frame | supported (frame_strings, frames) | supported (frame_strings, frames) | supported (frame_strings, frames) |
| `$D0` | CALL | supported (branches, frame_strings, frames) | supported (branches, frame_strings, frames) | supported (branches, frame_strings, frames) |
| `$D1` | FLD slot+256 | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) |
| `$D2` | FST slot+256 | supported (float_high_slots) | supported (float_high_slots) | supported (float_high_slots) |
| `$D3` | FADD slot+256 | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) |
| `$D4` | FSUB slot+256 | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) |
| `$D5` | FSUBR slot+256 | supported (float_high_slots) | supported (float_high_slots) | supported (float_high_slots) |
| `$D6` | FMUL slot+256 | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) | supported (float_accumulator, float_high_slots) |
| `$D7` | FDIV slot+256 | supported (float_high_slots) | supported (float_high_slots) | supported (float_high_slots) |
| `$D8` | FDIVR slot+256 | supported (float_high_slots) | supported (float_high_slots) | supported (float_high_slots) |
| `$D9` | FCMP slot+256 | supported (float_high_slots) | supported (float_high_slots) | supported (float_high_slots) |
| `$DA-$DF` | undefined slot form | refused | refused | refused |
| `$E0` | NOP | outside | outside | outside |
| `$E1` | FREE | refused | refused | refused |
| `$E2` | AND | outside | outside | outside |
| `$E3` | OR | outside | outside | outside |
| `$E4` | IBR | supported (branches, line_table) | supported (branches, line_table) | supported (branches, line_table) |
| `$E5` | ICALL | refused | refused | refused |
| `$E6` | WPEEK | supported (memory) | supported (memory) | supported (memory) |
| `$E7` | WPOKE | supported (memory) | supported (memory) | supported (memory) |
| `$E8` | READST | supported (console_io) | supported (console_io) | unproven |
| `$E9` | FRE | refused | refused | refused |
| `$EA` | BCOPY | refused | refused | refused |
| `$EB` | INPUT | outside | outside | outside |
| `$EC` | CHKOUT | supported (console_io) | supported (console_io) | unproven |
| `$ED` | CLRCHN | supported (console_input_channel, console_io) | supported (console_input_channel, console_io) | unproven |
| `$EE` | CHKIN | supported (console_input_channel) | supported (console_input_channel) | unproven |
| `$EF` | BAND | supported (comparisons, console_io, rnd_range) | supported (comparisons, console_io, rnd_range) | supported (comparisons, rnd_range) |
| `$F0` | BXOR | supported (comparisons) | supported (comparisons) | supported (comparisons) |
| `$F1` | SYSCALL | supported (syscall) | supported (syscall) | supported (syscall) |
| `$F2` | BOR | supported (comparisons) | supported (comparisons) | supported (comparisons) |
| `$F3` | SOURCE | refused | refused | refused |
| `$F4` | LINE | supported (asc_empty, chr_range, error_after_output, float_div_zero, float_divide_by_zero, line_big, line_step, line_step_long, line_stmt, line_table, log_zero, mid_start_zero, read_check, reline, run_time_dim, sqr_negative, string_too_long, subscript_negative, subscript_past_dim, to_int_range, to_uint_negative, trap_resume) | supported (asc_empty, chr_range, error_after_output, float_div_zero, float_divide_by_zero, line_big, line_step, line_step_long, line_stmt, line_table, log_zero, mid_start_zero, read_check, reline, run_time_dim, sqr_negative, string_too_long, subscript_negative, subscript_past_dim, to_uint_negative, trap_resume) | supported (asc_empty, chr_range, error_after_output, float_div_zero, float_divide_by_zero, line_big, line_step, line_step_long, line_stmt, line_table, log_zero, mid_start_zero, read_check, reline, run_time_dim, sqr_negative, string_too_long, subscript_negative, subscript_past_dim, to_uint_negative, trap_resume) |
| `$F5` | STMT | supported (line_stmt, trap_resume) | supported (line_stmt, trap_resume) | supported (line_stmt, trap_resume) |
| `$F6` | RELINE | supported (reline) | supported (reline) | supported (reline) |
| `$F7` | NEXT | supported (loops) | supported (loops) | supported (loops) |
| `$F8` | FNEXT | supported (float_loop) | supported (float_loop) | supported (float_loop) |
| `$F9` | NATIVE | outside | outside | outside |
| `$FA` | GOSUB | supported (branches) | supported (branches) | supported (branches) |
| `$FB` | GRET | supported (branches) | supported (branches) | supported (branches) |
| `$FC` | ENTER | supported (frame_strings, frames) | supported (frame_strings, frames) | supported (frame_strings, frames) |
| `$FD` | LEAVE | supported (frame_strings, frames) | supported (frame_strings, frames) | supported (frame_strings, frames) |
| `$FE-$FF` | unassigned | refused | refused | refused |

## Natives

| Ordinal | Native | C64 | Plus/4 | Atari |
|---:|---|---|---|---|
| 0 | RND_RANGE | outside | outside | outside |
| 1 | RND_FLOAT | supported (rnd_range) | supported (rnd_range) | supported (rnd_range) |
| 2 | GET_COLUMN | unproven | unproven | unproven |
| 3 | FLOAT_ADD | supported (float_loop, float_natives, functions_rounded) | supported (float_loop, float_natives, functions_rounded) | supported (float_loop, float_natives, functions_rounded) |
| 4 | FLOAT_SUB | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 5 | FLOAT_MUL | supported (float_natives, functions_rounded, number_text, rnd_range, to_int_range) | supported (float_natives, functions_rounded, number_text, rnd_range, to_int_wraps) | supported (float_natives, functions_rounded, number_text, rnd_range) |
| 6 | FLOAT_DIV | supported (float_div_zero, float_loop, float_natives, functions_rounded, number_text) | supported (float_div_zero, float_loop, float_natives, functions_rounded, number_text) | supported (float_div_zero, float_loop, float_natives, functions_rounded, number_text) |
| 7 | INT_TO_FLOAT_SAFE | supported (float_div_zero, float_loop, float_natives, float_next_native, functions_rounded, log_zero, number_text, rnd_range, short_calls, sqr_negative, to_int_range, to_uint_negative) | supported (float_div_zero, float_loop, float_natives, float_next_native, functions_rounded, log_zero, number_text, rnd_range, short_calls, sqr_negative, to_int_wraps, to_uint_negative) | supported (float_div_zero, float_loop, float_natives, float_next_native, functions_rounded, log_zero, number_text, rnd_range, short_calls, sqr_negative, to_uint_negative) |
| 8 | FLOAT_TO_INT | supported (float_loop, float_natives, float_next_native, functions_rounded, input_fields, more_strings, rnd_range, short_calls, to_int_range, val) | supported (float_loop, float_natives, float_next_native, functions_rounded, input_fields, more_strings, rnd_range, short_calls, to_int_wraps, val) | supported (float_loop, float_natives, float_next_native, functions_rounded, rnd_range, short_calls, val) |
| 9 | FLOAT_TO_INT_SAFE | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 10 | FLOAT_COPY | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 11 | FLOAT_COMPARE | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 12 | FLOAT_TO_STR | supported (number_text) | supported (number_text) | supported (number_text) |
| 13 | INPUT_STR | unproven | unproven | unproven |
| 14 | SIN | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 15 | COS | supported (functions_rounded) | supported (functions_rounded) | supported (functions_rounded) |
| 16 | TAN | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 17 | SQR | supported (float_natives, sqr_negative) | supported (float_natives, sqr_negative) | supported (float_natives, sqr_negative) |
| 18 | ATN | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 19 | EXP | supported (functions_rounded) | supported (functions_rounded) | supported (functions_rounded) |
| 20 | LOG | supported (float_natives, log_zero) | supported (float_natives, log_zero) | supported (float_natives, log_zero) |
| 21 | FLOAT_POW | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 22 | USR | unproven | unproven | not built |
| 23 | VAL | supported (val) | supported (val) | supported (val) |
| 24 | INPUT_FLOAT_FIELD | supported (input_fields) | supported (input_fields) | unproven |
| 25 | INPUT_STR_FIELD | outside | outside | outside |
| 26 | FLOAT_INT | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 27 | MEM_CLEAR | supported (arrays) | supported (arrays) | supported (arrays) |
| 28 | PRINT_STR | supported (input_fields, number_text) | supported (input_fields, number_text) | supported (number_text) |
| 29 | PRINT_COMMA | unproven | unproven | unproven |
| 30 | STR_INIT | supported (asc_empty, chr_range, clock, frame_strings, mid_start_zero, more_strings, string_too_long, strings) | supported (asc_empty, chr_range, clock, frame_strings, mid_start_zero, more_strings, string_too_long, strings) | supported (asc_empty, chr_range, frame_strings, mid_start_zero, string_too_long, strings) |
| 31 | STR_CAT | supported (string_too_long, strings) | supported (string_too_long, strings) | supported (string_too_long, strings) |
| 32 | STR_SUB | supported (clock, mid_start_zero, strings) | supported (clock, mid_start_zero, strings) | supported (mid_start_zero, strings) |
| 33 | STR_CHR | supported (chr_range, strings) | supported (chr_range, strings) | supported (chr_range, strings) |
| 34 | STR_FROM_C | supported (frame_strings, mid_start_zero, more_strings, string_too_long, strings) | supported (frame_strings, mid_start_zero, more_strings, string_too_long, strings) | supported (frame_strings, mid_start_zero, string_too_long, strings) |
| 35 | STR_CMP | supported (strings) | supported (strings) | supported (strings) |
| 36 | STR_LEN | supported (frame_strings, more_strings, strings) | supported (frame_strings, more_strings, strings) | supported (frame_strings, strings) |
| 37 | STR_ASC | supported (asc_empty, strings) | supported (asc_empty, strings) | supported (asc_empty, strings) |
| 38 | STR_PRINT | supported (clock, frame_strings, more_strings, strings) | supported (clock, frame_strings, more_strings, strings) | supported (frame_strings, strings) |
| 39 | STR_GET | supported (more_strings) | supported (more_strings) | unproven |
| 40 | TI_GET | supported (clock) | supported (clock) | unproven |
| 41 | TI_STR | supported (clock) | supported (clock) | unproven |
| 42 | TI_STR_SET | supported (clock) | supported (clock) | unproven |
| 43 | DIM_ALLOC | supported (run_time_dim) | supported (run_time_dim) | supported (run_time_dim) |
| 44 | CLR_RESET | unproven | unproven | unproven |
| 45 | READ_CHECK | supported (read_check) | supported (read_check) | supported (read_check) |
| 46 | ARRAY_ADDR | supported (arrays, run_time_dim, subscript_negative, subscript_past_dim) | supported (arrays, run_time_dim, subscript_negative, subscript_past_dim) | supported (arrays, run_time_dim, subscript_negative, subscript_past_dim) |
| 47 | LOAD | unproven | unproven | not built |
| 48 | SAVE | unproven | unproven | not built |
| 49 | VERIFY | unproven | unproven | not built |
| 50 | INPUT_REC | unproven | unproven | unproven |
| 51 | FRE | supported (frame_strings, strings) | supported (frame_strings, strings) | supported (frame_strings, strings) |
| 52 | COLOR_SET | unproven | unproven | unproven |
| 53 | STR_HEX | supported (strings) | supported (strings) | supported (strings) |
| 54 | STR_DEC | supported (more_strings) | supported (more_strings) | unproven |
| 55 | STR_INSTR | supported (strings) | supported (strings) | supported (strings) |
| 56 | STR_MIDSET | supported (strings) | supported (strings) | supported (strings) |
| 57 | FLOAT_TO_UINT16 | supported (float_natives, to_uint_negative) | supported (float_natives, to_uint_negative) | supported (float_natives, to_uint_negative) |
| 58 | TRAP_SET | supported (trap_resume) | supported (trap_resume) | supported (trap_resume) |
| 59 | RESUME | supported (trap_resume) | supported (trap_resume) | supported (trap_resume) |
| 60 | ERR_INFO | supported (trap_resume) | supported (trap_resume) | supported (trap_resume) |
| 61 | ERR_STR | supported (more_strings) | supported (more_strings) | unproven |
| 62 | JOY_AXIS | supported (port_calls) | supported (port_calls) | not built |
| 63 | JOY_BUTTONS | supported (port_calls) | supported (port_calls) | not built |
| 64 | JOY_DEFLECTION | unproven | unproven | not built |
| 65 | JOY_TRIGGER | unproven | unproven | not built |
| 66 | CP_COUNT | unproven | unproven | not built |
| 67 | CP_SETDEVICE | supported (port_calls) | supported (port_calls) | not built |
| 68 | CP_GETDEVICE | supported (port_calls) | supported (port_calls) | not built |
| 69 | CP_CANATTACH | unproven | unproven | not built |
| 70 | CP_GETLINES | unproven | unproven | not built |
| 71 | CP_GETPOT | unproven | unproven | not built |
| 72 | SND_INIT | outside | outside | outside |
| 73 | SND_SETDRIVER | outside | outside | outside |
| 74 | SND_GETDRIVER | unproven | unproven | not built |
| 75 | SND_CANUSE | unproven | unproven | not built |
| 76 | SND_CHANNELS | unproven | unproven | not built |
| 77 | SND_NOTE | unproven | unproven | not built |
| 78 | SND_FREQ | unproven | unproven | not built |
| 79 | SND_VOLUME | supported (sound_calls) | supported (sound_calls) | not built |
| 80 | SND_TIMBRE | supported (sound_calls) | supported (sound_calls) | not built |
| 81 | SND_ENVELOPE | supported (sound_calls) | supported (sound_calls) | not built |
| 82 | SND_STOP | supported (sound_calls) | supported (sound_calls) | not built |
| 83 | SND_STOPALL | supported (sound_calls) | supported (sound_calls) | not built |
| 84 | SND_REST | unproven | unproven | not built |
| 85 | SND_PLAYING | supported (sound_calls) | supported (sound_calls) | not built |
| 86 | SND_RAW | outside | outside | outside |
| 87 | SND_PLAYSEQ | unproven | unproven | not built |
| 88 | SND_SEQPENDING | supported (sound_calls) | supported (sound_calls) | not built |
| 89 | SND_STOPSEQ | supported (sound_calls) | supported (sound_calls) | not built |
| 90 | SND_SEQSPEED | supported (sound_calls) | supported (sound_calls) | not built |
| 91 | SND_TEMPO7 | outside | outside | outside |
| 92 | SND_FILTER | supported (sound_calls) | supported (sound_calls) | not built |
| 93 | SND_FILTER7 | outside | outside | outside |
| 94 | ERR_RAISE | supported (error_after_output, line_big, line_step, line_step_long, line_stmt, reline, trap_resume) | supported (error_after_output, line_big, line_step, line_step_long, line_stmt, reline, trap_resume) | supported (error_after_output, line_big, line_step, line_step_long, line_stmt, reline, trap_resume) |
| 95 | SND_SWEEP7 | outside | outside | outside |
| 96 | FLOAT_NEXT | supported (float_next_native) | supported (float_next_native) | supported (float_next_native) |
| 97 | GFX_SCREEN | supported (text_screen_calls) | supported (text_screen_calls) | not built |
| 98 | GFX_WIDTH | unproven | unproven | not built |
| 99 | GFX_WINDOW | unproven | unproven | not built |
| 100 | GFX_WINDOWRESET | supported (text_screen_calls) | supported (text_screen_calls) | not built |
| 101 | GFX_CLEAR | unproven | unproven | not built |
| 102 | GFX_CURSOR | supported (text_screen_calls) | supported (text_screen_calls) | not built |
| 103 | GFX_TEXTINFO | unproven | unproven | not built |
| 104 | GFX_CHARAT | unproven | unproven | not built |
| 105 | GFX_CHAREND | supported (text_screen_calls) | supported (text_screen_calls) | not built |
| 106 | GFX_COLOR | outside | outside | outside |
| 107 | GFX_COLOR7 | outside | outside | outside |
| 108 | INT_TO_STR | supported (number_text) | supported (number_text) | supported (number_text) |
| 109 | PRINT_PACKED | unproven | unproven | unproven |
| 110 | LINE_ADDR | supported (line_table) | supported (line_table) | supported (line_table) |
| 111 | ASTR_SET | outside | outside | outside |
| 112 | ATARI_NUMFIX | outside | outside | outside |
| 113 | ATARI_VAL | outside | outside | outside |
| 114 | FLOAT_PRINT_STR | supported (number_text) | supported (number_text) | supported (number_text) |
| 115 | PACE_FOR | outside | outside | outside |
| 116 | TIME_WAIT | supported (clock) | supported (clock) | unproven |
| 117 | GET_TIMEOUT | supported (more_strings) | supported (more_strings) | unproven |
| 118 | FLOAT_ABS | supported (float_natives) | supported (float_natives) | supported (float_natives) |
| 119 | FLOAT_SGN | supported (clock, float_natives) | supported (clock, float_natives) | supported (float_natives) |
| 120 | ARRAY_BOUND | supported (arrays) | supported (arrays) | supported (arrays) |
| 121 | MEM_SWAP | supported (arrays) | supported (arrays) | supported (arrays) |
| 122 | FIX_GET | supported (more_strings) | supported (more_strings) | unproven |
| 123 | FIX_SET | supported (more_strings) | supported (more_strings) | unproven |
| 124 | MEM_COPY | supported (arrays) | supported (arrays) | supported (arrays) |
| 125 | REL_GET | outside | outside | outside |
| 126 | REL_PUT | outside | outside | outside |
| 127 | REL_LOF | outside | outside | outside |
| 128 | XLAT | supported (xlat) | supported (xlat) | unproven |
| 129 | STR_FILL | supported (frame_strings, string_too_long, strings) | supported (frame_strings, string_too_long, strings) | supported (frame_strings, string_too_long, strings) |
| 130 | LINE_IN | unproven | unproven | unproven |
| 131 | FILE_EOF | unproven | unproven | unproven |
| 132 | LINE_OUT | unproven | unproven | unproven |
| 133 | DISK_STATUS | outside | outside | outside |
| 134 | CODE_TO_NATIVE | unproven | unproven | unproven |
| 135 | CODE_FROM_NATIVE | unproven | unproven | unproven |
| 136 | FILE_OPEN | unproven | unproven | unproven |
| 137 | REC_GET | unproven | unproven | unproven |
| 138 | REC_PUT | unproven | unproven | unproven |
| 139 | REC_LOF | unproven | unproven | unproven |
| 140 | COLOR_TO_NATIVE | unproven | unproven | unproven |
| 141 | GFX_COLORS | unproven | unproven | not built |
| 142 | FLOAT_TO_INT35 | outside | outside | outside |
| 143 | SND_TED35 | outside | outside | outside |
| 144 | GFX_COLOR35 | outside | outside | outside |
| 145 | GFX_RCOLOR35 | outside | outside | outside |
| 146 | TRACE | unproven | unproven | unproven |
| 147 | USING_START | outside | outside | outside |
| 148 | USING_NUM | outside | outside | outside |
| 149 | USING_STR | outside | outside | outside |
| 150 | USING_END | outside | outside | outside |
| 151 | PUDEF | outside | outside | outside |
| 152 | NUM_PICTURE | unproven | unproven | unproven |
| 153 | NUM_PICTURE_E | unproven | unproven | unproven |
| 154 | FLOAT_TO_INT_WRAP | unproven | supported (to_int_wraps) | unproven |
| 155 | SND_TED | unproven | unproven | not built |
| 156 | SND_TED_HZ | unproven | unproven | not built |
| 157 | GFX_COLOR_TED | unproven | unproven | not built |
| 158 | GFX_GETCOLOR_TED | unproven | unproven | not built |
| 159 | SND_SID | unproven | unproven | not built |
| 160 | SND_SID_HZ | unproven | unproven | not built |
| 161 | SND_FILTER_SID | unproven | unproven | not built |
| 162 | GFX_COLOR_VIC | unproven | unproven | not built |
| 163 | GFX_GETCOLOR_VIC | unproven | unproven | not built |
| 164 | PRINT_ZONE | unproven | unproven | unproven |
| 165 | VAL_RULES | supported (more_strings) | supported (more_strings) | unproven |
| 166 | STR_SETRANGE | supported (more_strings) | supported (more_strings) | unproven |
| 167 | NUM_STYLE | supported (number_text) | supported (number_text) | supported (number_text) |
| 168 | PACE_PASS | unproven | unproven | unproven |
| 169 | INPUT_TEXT_FIELD | supported (input_fields) | supported (input_fields) | unproven |
| 170 | TI_WORD | unproven | unproven | unproven |
| 171 | SCREEN_TO_NATIVE | unproven | unproven | unproven |
| 172 | SCREEN_FROM_NATIVE | unproven | unproven | unproven |
| 173 | GFX_SETCELL | unproven | unproven | unproven |
| 174 | GFX_GETCELL | unproven | unproven | unproven |
| 175 | GFX_EDITPOLICY | unproven | unproven | unproven |
| 176 | GFX_FONTSELECT | unproven | unproven | not built |
| 177 | GFX_GLYPHROW | unproven | unproven | not built |
| 178 | GFX_GETGLYPHROW | unproven | unproven | not built |
| 179 | KEYQ_GET | unproven | unproven | not built |
| 180 | KEYQ_SET | unproven | unproven | not built |
| 181 | KEYQ_TAKE | unproven | unproven | not built |

## Source languages

The front ends that produce baseline 2 objects, each proved at the BASIC level by its own tests (a listing compiled, run and its output compared with the real interpreter's where there is one). How each construct becomes L1 is the journey books' business.

| Front end | Scope | Tests |
|---|---|---|
| Commodore BASIC V2 | every statement and function but NEW, LIST and CONT | the reference implementation, a sample program |
| Commodore BASIC 3.5 and 7.0 | the dialect's statements so far: TRAP/RESUME, the string functions, sound, the text screen, the controllers | the reference implementation, `test_sound.py`, `test_textscreen.py`, `test_portlib.py` |
| QuickBASIC 4.5 | the subset full ELIZA uses: SUB/FUNCTION, TYPE, SELECT CASE, files, ON ERROR | the reference implementation*.py` |
| Atari BASIC (Rev. C rules) | the language, on the Atari interpreter | the reference implementation |
