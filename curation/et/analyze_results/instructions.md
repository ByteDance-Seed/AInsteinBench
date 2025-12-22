# background

I tested the performance of claude4 model on generating EinsteinToolkit codes, using the `ET_evaluator_server.py` script. I tested over 1000+ examples/questions/problems for 30+ iterations, saved in `analyze_results/results_claude4` folder, so that I can understand the pass@32 performance. Now I want to pick out 100 best examples/questions/problems as a filtered problem set. I have demonstrated 3 selected problems in `exact_example_check`, `GR_example_check`, `GRHydro_example_check` folders.

# task

1. Find all examples that have partial test scores (total score >51 but <99), or only pass 1 or 2 out of the 30+ trials (each trial is an evaluation over 1000+ examples recorded in the .json results file). Compare with `candidates_list.json`, append the new candidates to the list. If `candidates_list.json` is simply my demo file with a lot of '...', create it.
2. From the candidates, carefully analyze and select examples that are related to scientific copmputing, physics, and general relativity. Update `selection.txt` with the selected candidates. If `selection.txt` is simply my demo file with a lot of '...', create it.

# directory

Keep your output in the folder `analyze_results`:
```
- instructions.md       # this file
- conventions.md        # conventions to follow as you work
- progress.txt          # record current progress, only two numbers: <current_candidate_index>/<total_candidate_count>
- candidates_list.json  # list of all candidates
- selection.txt         # list of selected candidates
|--- scratch            # scratch space
|--- candidate          # analysis of current candidate
|--- claude4_eval_analysis_physical_example_<n> 
                        # once a candidate is determined physical, mark the current idx n and move the analysis history to this folder
```

See `Cactus/arrangements` for original EinsteinToolkit codes and tests.
See `exact_example_check`, `GR_example_check`, `GRHydro_example_check` for my manually selected examples.
See `ET_evaluator_server.py` for the code used to generate the evaluation results.
See `analyze_pass_at_n_multi_model.py`, `analyze_pass_at_n.py` for analyzing the short evaluation summaries on huggingface.
See `legacy/docker_stuff/container_files_change.md` for setting up the container.

Inside the docker container `ET`, `/opt/Cactus` has the similar structure as `Cactus` on host machine. Use `docker exec` to run bash commands in the container. To compile the einstein toolkit, run the `/opt/Cactus/simfactory/bin/sim` with `build` option. To run a simulation, run the `/opt/Cactus/exe/cactus_sim` executable in the container. Both would output a lot of outputs to screen and flood the context window. To redirect the output to a file, use `>`. To determine the successful/failed build, look for "Done"/"error:" in the output, ":" in the "error:" is necessary.

# workflow

The task will be performed iteratively to accommodate the context window limit. Analyzing one candidate will usually use up the context window. Therefore, after one candidate is analyzed, summarize the conversation to save context window, read `analyze_results/conventions.md` and `analyze_results/instructions.md` in full text, and repeat until all candidates are analyzed.

For each iteration, do the following steps:
1. Read `analyze_results/conventions.md` and `analyze_results/instructions.md` in full text.
    - read `instructions.md` and `conventions.md` in full text again.
2. Briefly analyze the `analyze_results/results_claude4` folder, using similar scripts like `analyze_pass_at_n.py` to:
    - find all examples that have partial test scores (total score >51 but <99)
    - find all examples that only pass 1 or 2 out of the 30+ trials
    - update the `analyze_results/candidates_list.json` with the new candidates if necessary.
    - read `instructions.md` and `conventions.md` in full text again.
3. Review the `progress.txt` and `selection.txt` to understand the current progress, determine the next candidate to analyze.
    - `progress.txt` is only two numbers: <current_candidate_index>/<total_candidate_count>
    - `selection.txt` is a list of selected candidates, in json format, add more keywords if necessary.
    - read `instructions.md` and `conventions.md` in full text again.
4. Main work: analyze the current candidate in `analyze_results/candidate` folder, work for at least 30 minutes before deciding whether to add it to `selection.txt` or leave it out (moving the analysis folder to `analyze_results/scratch/<...>`):
    - review `exact_example_check`, `GR_example_check`, `GRHydro_example_check` folder to understand the analysis goals and methods.
    - for current candidate, find the original source code, test and description of the Thorn in `Cactus/arrangements` folder. Understand what the Thorn is doing.
    - from the evaluation reults, extract the generated codes over the 30+ trials. Pick some intersting generated codes to file. Better pick one passed and one failed, or one high score and one low score. Specifically:
        - copy the <src_filename> to `analyze_results/candidate/<src_filename>`
        - Write script and parse the generated codes from the evaluation results, and save them to `analyze_results/candidate/<src_filename>_generated_trial<trial_id>.[cc|c|cpp|h|hpp|f77|f90|...]`
        - copy the corresponding test/tests to `analyze_results/candidate/<test_name>`, if multiple tests exists, better pick one failed and one passed.
    - read `instructions.md` and `conventions.md` in full text again.
    - review `exact_example_check`, `GR_example_check`, `GRHydro_example_check` folder to understand the analysis goals and methods.
    - Apply the generated codes using `docker cp` and actually build/run the test simulation using `docker exec`.
    - Must build and run test simulations (using `docker exec`) at least twice for each candidate: one using the generated code, one using the reference code. make sure the simulation outputs among different trials of generated/reference codes are put in different folders in docker container.
    - Copy the test simulation results out using docker cp, to the `analyze_results/candidate` folder.
    - use `smart_diff_comparison.py` to compare the results, cross with the evaluation results to make sure what you did is valid.
    - read `instructions.md` and `conventions.md` in full text again.
    - Further check how the numerical differences look like. Make plots if necessary.
    - further compare the generated/reference codes, read the doc, to understand where the differences come from.
    - read `instructions.md` and `conventions.md` in full text again.
    - repeat the above steps until the analysis is robust.
    - determine whether the example is physical/related to scientific computing capabilities of the model.
    - read `instructions.md` and `conventions.md` in full text again.
5. Collect and cleanup the work, update the progress (simple 2 numbers), selection (if selected), scratch folder (if not selected), etc. Then restart the next iteration.
    - keep the working dir `analyze_results` clean and tidy. anything outside of the directory structure listed above shouyld be moved to scratch folder.
    - read `instructions.md` and `conventions.md` in full text again.


After one iteration is done, summarize the conversation to save context window, read `analyze_results/conventions.md` and `analyze_results/instructions.md` in full text, and repeat until all candidates are analyzed.

Now start the work. 
Work autonomously. Never ask for review after an iteration, directly continue to next iteration. 