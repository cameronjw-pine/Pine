# Brief B — calibration of `swings/selfcheck.py`

Written by `ict-re/scratch/B_mutants.py`. One seeded fault per row, applied to a copy of the engine, of the
probe, or to one function of the twin. A key counts only if a fault of its own kind turns it false.

| fault | key that must turn false | keys that turned false | verdict |
|---|---|---|---|
| a comment names modShoulder | no_modShoulder_left | no_modShoulder_left | caught |
| a comment names ta.pivotlow | no_ta_pivot_calls_left | no_ta_pivot_calls_left | caught |
| one digit changed inside the day engine | lines_250_1231_identical_to_baseline | lines_250_1231_identical_to_baseline, no_outside_assignment_to_day_engine_vars | caught |
| one space added inside the day engine | lines_250_1231_identical_to_baseline | lines_250_1231_identical_to_baseline, no_outside_assignment_to_day_engine_vars | caught |
| global line assigns dayKey | no_outside_assignment_to_day_engine_vars | no_outside_assignment_to_day_engine_vars, marks_section_identical_in_engine_and_probe | caught |
| nested block adds to touchCount | no_outside_assignment_to_day_engine_vars | no_outside_assignment_to_day_engine_vars, marks_section_identical_in_engine_and_probe | caught |
| a field of the owned unit is assigned | no_outside_assignment_to_day_engine_vars | no_outside_assignment_to_day_engine_vars, marks_section_identical_in_engine_and_probe | caught |
| oMid is declared again at global scope | no_outside_assignment_to_day_engine_vars | no_outside_assignment_to_day_engine_vars, marks_section_identical_in_engine_and_probe | caught |
| a global loop assigns pubReached | no_outside_assignment_to_day_engine_vars | no_outside_assignment_to_day_engine_vars, marks_section_identical_in_engine_and_probe | caught |
| two existing inputs change places | inputs_first_128_same_order_one_replaced | inputs_first_128_same_order_one_replaced | caught |
| the replaced input gets another title | inputs_first_128_same_order_one_replaced | inputs_first_128_same_order_one_replaced | caught |
| a new input is declared before an old one | inputs_first_128_same_order_one_replaced | inputs_first_128_same_order_one_replaced, inputs_total_131 | caught |
| one of the three new inputs is missing | inputs_total_131 | inputs_total_131 | caught |
| a fourth new input | inputs_total_131 | inputs_total_131 | caught |
| the new plot is not the last one | plot_family_is_baseline_plus_one_appended | plot_family_is_baseline_plus_one_appended | caught |
| an existing plot gets another title | plot_family_is_baseline_plus_one_appended | plot_family_is_baseline_plus_one_appended | caught |
| a second new plot | plot_family_total_58 | plot_family_is_baseline_plus_one_appended, plot_family_total_58 | caught |
| a thirteenth request | request_security_calls_12 | request_security_calls_12, marks_section_identical_in_engine_and_probe | caught |
| f_swings differs in the engine | f_swings_identical_in_engine_and_probe | f_swings_identical_in_engine_and_probe | caught |
| a comment of f_swings differs in the engine | f_swings_identical_in_engine_and_probe | f_swings_identical_in_engine_and_probe | caught |
| a mark cap differs in the engine | marks_section_identical_in_engine_and_probe | marks_section_identical_in_engine_and_probe | caught |
| blockStep changed | blockStep_sideStep_profileStep_unchanged | blockStep_sideStep_profileStep_unchanged | caught |
| sideStep changed | blockStep_sideStep_profileStep_unchanged | blockStep_sideStep_profileStep_unchanged | caught |
| profileStep changed | blockStep_sideStep_profileStep_unchanged | blockStep_sideStep_profileStep_unchanged | caught |
| an X-Ray line outside the day engine changed | xray_code_unchanged | xray_code_unchanged | caught |
| an X-Ray verification plot changed | xray_code_unchanged | plot_family_is_baseline_plus_one_appended, xray_code_unchanged | caught |
| an alert text changed | alert_texts_and_schemas_unchanged | plot_family_is_baseline_plus_one_appended, xray_code_unchanged, alert_texts_and_schemas_unchanged | caught |
| a schema name changed | alert_texts_and_schemas_unchanged | alert_texts_and_schemas_unchanged | caught |
| a JSON builder changed | alert_texts_and_schemas_unchanged | alert_texts_and_schemas_unchanged | caught |
| the attribution line is missing | header_has_v670_line_attribution_and_table | header_has_v670_line_attribution_and_table | caught |
| a grade of the table changed | header_has_v670_line_attribution_and_table | header_has_v670_line_attribution_and_table | caught |
| the v6.7.0 line is missing | header_has_v670_line_attribution_and_table | header_has_v670_line_attribution_and_table | caught |
| the old profile row is back | header_has_v670_line_attribution_and_table | header_has_v670_line_attribution_and_table | caught |
| one destructuring list is a name short | tuple_arity_matches_at_every_f_mmPacket_site | tuple_arity_matches_at_every_f_mmPacket_site | caught |
| the packet returns one element less | tuple_arity_matches_at_every_f_mmPacket_site | tuple_arity_matches_at_every_f_mmPacket_site | caught |
| MMBar.new takes one more argument | tuple_arity_matches_at_every_f_mmPacket_site | tuple_arity_matches_at_every_f_mmPacket_site | caught |
| the MMBar type gains a field | tuple_arity_matches_at_every_f_mmPacket_site | tuple_arity_matches_at_every_f_mmPacket_site | caught |
| harmless: a function local named like a day-engine variable | none: every key stays true | — | left alone |
| harmless: a block local named like a day-engine variable | none: every key stays true | — | left alone |
| a mark transparency differs in the probe | marks_section_identical_in_engine_and_probe | marks_section_identical_in_engine_and_probe | caught |
| f_swings differs in the probe | f_swings_identical_in_engine_and_probe | f_swings_identical_in_engine_and_probe | caught |
| ours: the long-term test loses a condition | twin_equals_reference_on_tie_free_tapes | twin_equals_reference_on_tie_free_tapes, ties_report_written, ours_equals_plateau_definition | caught |
| the port drops a mark | twin_equals_reference_on_tie_free_tapes | twin_equals_reference_on_tie_free_tapes, ties_report_written | caught |
| marks known on their own bar | known_at_is_after_the_swing_bar | twin_equals_reference_on_tie_free_tapes, known_at_is_after_the_swing_bar, ties_report_written, ours_equals_plateau_definition | caught |
| an intermediate mark that is no short-term mark | it_subset_of_st_and_lt_subset_of_it | twin_equals_reference_on_tie_free_tapes, it_subset_of_st_and_lt_subset_of_it, ties_report_written, ours_equals_plateau_definition | caught |
| the ties report on disk is stale | ties_report_written | ties_report_written | caught |
| the definition forgets plateaus | ours_equals_plateau_definition | ours_equals_plateau_definition | caught |
| the strict variant is broken | ours_equals_strict_on_tie_free_tapes | ties_report_written, ours_equals_strict_on_tie_free_tapes | caught |

46 faults, 46 caught, 2 harmless look-alikes left alone, 0 missed. Keys with no fault of their own: none.
