# Brief T — catch matrix

Written by `tools/selftest.py`. Baseline sha256 `16a4d20731db38c5`, structural stage: 0 findings.
A gate mutant is caught only when a finding of the expected check lands on the expected line.

## Gate mutants: 47 of 47 caught, 11 classes

| id | class | edit | line | expected | caught | all findings | finding |
|---|---|---|---|---|---|---|---|
| A1 | dropped bracket | ')' of a one-line call removed | 453 | bracket | yes | 1 (bracket) | line 453 [bracket] '(' at column 11 is never closed; line 454 starts a new statement in fours: a bracket is missing, or that line is a wrapped line in |
| A2 | dropped bracket | ']' of a tuple of names removed | 616 | bracket | yes | 12 (bracket, undeclared) | line 616 [bracket] '[' at column 1 is never closed; line 617 starts a new statement in fours: a bracket is missing, or that line is a wrapped line ind |
| A3 | dropped bracket | last ')' of a wrapped call removed | 618 | bracket | yes | 1 (bracket) | line 618 [bracket] '(' at column 18 is never closed; line 620 starts a new statement in fours: a bracket is missing, or that line is a wrapped line in |
| A4 | dropped bracket | '(' of a function header removed | 451 | bracket | yes | 9 (bracket, undeclared) | line 451 [bracket] ')' at column 17 closes nothing |
| B1 | unterminated string | closing quote removed | 450 | quote | yes | 11 (indent, quote, syntax, undeclared) | line 450 [quote] string opened at column 8 does not close on its line |
| C1 | broken indent | first body line of a function at 3 spaces | 350 | indent | yes | 1 (indent) | line 350 [indent] line 350 is read as a wrapped line of the '=>' at line 349: a body under '=>' is a block indented by four |
| C2 | broken indent | block line at 5 spaces | 473 | indent | yes | 1 (indent) | line 473 [indent] line 473 is indented as a wrapped line, but line 472 is already a complete statement (unexpected 'took15' after the condition) |
| C3 | broken indent | wrapped line moved from 9 to 8 spaces | 619 | indent | yes | 1 (indent) | line 619 [indent] wrapped line indented in fours (8 spaces): line 618 ends in ',', so this line continues it, and a wrapped line is never indented in  |
| C4 | broken indent | statement two levels under its if | 485 | indent | yes | 1 (indent) | line 485 [indent] indented 2 levels deeper than line 484: a block is one level (four spaces) |
| C5 | broken indent | only line of a block dedented to column 0 | 475 | body | yes | 1 (body) | line 475 [body] 'if' has no indented block under it |
| C6 | broken indent | wrapped line at 3 spaces under a statement at 4 | 1025 | indent | yes | 1 (indent) | line 1025 [indent] wrapped line (3 spaces) is not deeper than its statement at line 1024 (4 spaces) |
| D1 | use before declaration | a name misspelt where it is read | 455 | undeclared | yes | 1 (undeclared) | line 455 [undeclared] 'mNYY' is not declared anywhere in the file and is not a built-in |
| D2 | use before declaration | global moved below its first use | 452 | undeclared | yes | 2 (undeclared) | line 452 [undeclared] 'tzNY' is declared only at line 453, not before this use |
| D3 | use before declaration | function moved below its first call | 1763 | undeclared | yes | 35 (undeclared) | line 1763 [undeclared] f_mmBit() is called here but declared only at line 3449 |
| D4 | use before declaration | local read after its block has ended | 882 | undeclared | yes | 1 (undeclared) | line 882 [undeclared] 'snH' is not in scope here (a local of that name is declared at line 877, in a block) |
| D5 | use before declaration | method moved below its first call | 2358 | undeclared | yes | 4 (undeclared) | line 2358 [undeclared] .edgeLo() is called here but declared only at line 3449 |
| D6 | use before declaration | type name misspelt in a declaration | 850 | undeclared | yes | 1 (undeclared) | line 850 [undeclared] type 'Policyy' is not declared anywhere in the file and is not a built-in |
| D7 | use before declaration | ':=' to a name never declared | 473 | undeclared | yes | 1 (undeclared) | line 473 [undeclared] ':=' assigns to 'took16', which is not declared anywhere in the file and is not a built-in |
| E1 | wrong tuple arity | one name fewer on the left of a user function | 877 | tuple | yes | 2 (tuple, undeclared) | line 877 [tuple] 2 names on the left, but the right side yields 3 values |
| E2 | wrong tuple arity | one value more in a function's return tuple | 877 | tuple | yes | 1 (tuple) | line 877 [tuple] 3 names on the left, but the right side yields 4 values |
| E3 | wrong tuple arity | one value fewer in the literal tuple of request.security | 1310 | tuple | yes | 1 (tuple) | line 1310 [tuple] 5 names on the left, but the right side yields 4 values |
| E4 | wrong tuple arity | one name more on request.security of a user function | 1308 | tuple | yes | 1 (tuple) | line 1308 [tuple] 4 names on the left, but the right side yields 3 values |
| E5 | wrong tuple arity | one value fewer in f_mmPacket's 19-tuple | 1805 | tuple | yes | 4 (tuple) | line 1805 [tuple] 19 names on the left, but the right side yields 18 values |
| E6 | wrong tuple arity | a tuple-returning function given to one name | 878 | tuple | yes | 1 (tuple) | line 878 [tuple] 'tProbe' is one name, but the right side yields a tuple of 3 values |
| F1 | wrong argument count | one argument fewer to a user function | 1002 | call | yes | 1 (call) | line 1002 [call] f_lvl() is called with 5 arguments, but takes 6 (line 816) |
| F2 | wrong argument count | one argument more to a user function | 463 | call | yes | 1 (call) | line 463 [call] f_ymd() is called with 2 arguments, but takes 1 (line 457) |
| F3 | wrong argument count | one argument more to a method | 620 | call | yes | 1 (call) | line 620 [call] .cap() is called with 2 arguments, but takes 1 (line 433) or 1 (line 436) or 1 (line 439) |
| F4 | wrong argument count | one argument fewer to a method | 2559 | call | yes | 1 (call) | line 2559 [call] .tierBar() is called with 10 arguments, but takes 11 (line 2523) |
| F5 | wrong argument count | one positional value too many in .new | 1963 | call | yes | 1 (call) | line 1963 [call] MMCandle.new() is given 5 positional values, but the type has 4 fields |
| F6 | wrong argument count | a field name that does not exist in .new | 918 | call | yes | 1 (call) | line 918 [call] Policy.new() names 'biass', which is not a field of the type |
| G1 | duplicate declaration | global declared twice | 481 | duplicate | yes | 1 (duplicate) | line 481 [duplicate] 'dayKey' is already declared in this scope at line 480 (use ':=' to reassign) |
| G2 | duplicate declaration | function declared twice | 842 | duplicate | yes | 1 (duplicate) | line 842 [duplicate] function 'f_rung' with the same parameter types is already declared at line 840 |
| G3 | duplicate declaration | tuple name that is already a global | 625 | duplicate | yes | 2 (duplicate, undeclared) | line 625 [duplicate] 'poHi' is already declared in this scope at line 616 (use ':=' to reassign) |
| G4 | duplicate declaration | local declared twice in one block | 873 | duplicate | yes | 4 (duplicate, undeclared) | line 873 [duplicate] 'uH' is already declared in this scope at line 872 (use ':=' to reassign) |
| G5 | duplicate declaration | method overload declared twice | 436 | duplicate | yes | 1 (duplicate) | line 436 [duplicate] method 'cap' with the same parameter types is already declared at line 433 |
| G6 | duplicate declaration | type declared twice | 432 | duplicate | yes | 1 (duplicate) | line 432 [duplicate] type 'Policy' is already declared at line 426 |
| H1 | missing => body | body of a function deleted | 840 | body | yes | 1 (body) | line 840 [body] '=>' has no body: no value on the line and no indented block under it |
| H2 | missing => body | '=>' removed from a function header | 840 | syntax | yes | 17 (syntax, undeclared) | line 840 [syntax] ')' expected, found 'k' |
| H3 | missing => body | body of a method deleted | 2323 | body | yes | 1 (body) | line 2323 [body] '=>' has no body: no value on the line and no indented block under it |
| H4 | missing => body | value of a switch arm deleted | 764 | body | yes | 1 (body) | line 764 [body] '=>' has neither a value nor a block |
| H5 | missing => body | body of an if deleted | 472 | body | yes | 1 (body) | line 472 [body] 'if' has no indented block under it |
| I1 | function writes a global | ':=' to a global inside a function | 825 | scope | yes | 1 (scope) | line 825 [scope] function f_retire() assigns the global 'xraySig' (declared at line 653): Pine refuses a global assignment inside a function |
| J1 | budget overflow | 8 plots appended (65 plot-family calls) | 3458 | budget | yes | 1 (budget) | line 3458 [budget] 65 plot-family calls, the budget is 64 |
| J2 | budget overflow | 29 requests appended (41 request.* calls) | 3479 | budget | yes | 1 (budget) | line 3479 [budget] 41 request.* calls, the budget is 40 |
| K1 | other syntax | an operator deleted | 455 | syntax | yes | 1 (syntax) | line 455 [syntax] unexpected 'mNY' after the right side of '=' |
| K2 | other syntax | a statement between an if block and its else if | 685 | syntax | yes | 1 (syntax) | line 685 [syntax] 'else if' without an 'if' before it at the same indentation |
| P1 | other syntax | comma between the first two arguments of indicator() deleted (aimed at the parser stage too) | 246 | syntax | yes | 1 (syntax) | line 246 [syntax] ')' expected, found '"ICT v6.6.3"' |

Parser stage (run on the baseline and on P1 only): stage P available: pynescript 0.3.0 parses the baseline unmodified (226.9 s, cached); the gate runs it when importable and always runs stage S
P1 under the parser stage: error: no viable alternative at input 'indicator("ICT Range Engine v6.6.3 — Institutional Order Flow Modules" "ICT v6.6.3"' (line 246)

## Controls (valid edits): 6 of 6 with zero findings

| id | edit | findings | shadowing notes | first finding |
|---|---|---|---|---|
| Z1 | blank line and comment line inside a block | 0 | 0 | none |
| Z2 | one-line call re-wrapped with a 5-space line | 0 | 0 | none |
| Z3 | a local renamed in every place | 0 | 0 | none |
| Z4 | '=' for ':=' inside a block: a new local, legal Pine, reported as a shadowing note | 0 | 1 | none |
| Z5 | a function with var state returning a 13-tuple, called once (the shape of PLAN 2.3) | 0 | 0 | none |
| Z6 | LF line ends and a final newline | 0 | 0 | none |

## Mutants for the other tools: 7 of 7 caught

T1, T2, T5, T6 are the four asked for; T3, T4, T7 are extra.

| id | tool | edit | caught | reason given by the tool |
|---|---|---|---|---|
| T1 | compare.py | an input moved out of order (snap00 after snap20) | yes | input position 14 holds 'snap20' (old: 'snap00'): the declaration order changed |
| T2 | compare.py | a plot inserted after the sixth plot-family call | yes | plot-family position 7: old plot 'X-Ray Public (previous close to open)', new plot 'T probe' at line 1207: an existing call was moved, removed or retitled, or a |
| T3 | compare.py | one character changed inside old lines 250..1231 | yes | old lines 250..1231 are not byte-identical in the new file |
| T4 | compare.py | ':=' at the end of the file to a variable declared inside lines 250..1231 | yes | new line 3452: 'touchCount :=' assigns a variable declared inside the region (new line 1208) |
| T5 | add_fp.py | a name the block reads is missing (pendDropped renamed in every place) | yes | not declared at global scope in the input: pendDropped |
| T6 | add_fp.py | 63 plot-family calls: no room for two more | yes | 63 plot-family calls already: two more exceed the budget of 64 |
| T7 | add_fp.py | the block is already in the file | yes | the block's own names are already declared (is the block already there?): f_fpMix, fpCore, fpMods |

Baseline against itself with `--region 250 1231`: clean.
Baseline against its `_fp` variant: clean (two plots appended).
