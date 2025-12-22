Use todo list to perform the workflow of one iteration. Write scripts and run instead of reading/writing results directly.

`source ~/.bash_profile` once before running commands.

No emojis, no flattering words. Do not say words like "excellent", "great", "wonderful", etc. The analysis is serious and objective, require deep thinking and concentration.

Work autonomously. Never ask for review after an iteration, directly continue to next iteration. 

Never touch the `selection.txt` and `progress.txt` before actually performing the analysis. A moderater will check the correpsonding analysis folder to make sure the analysis is done correctly and thoroughly.

Never run `rm` or commands outside of the allowlist: python, diff, ls, cd, mkdir, which, cat, grep, echo, head, find, docker ps, docker cp, docker run, docker exec, docker stop, docker rm, pwd, whoami, timeout, du, mv.

When running a command in your terminal, always think whether it will finish and return, especially when using `docker exec` to operate in the container `ET`.

Never read the results files directly. This will fill up the context window. Instead, write a script, load the json file, and check the structure.

Never read the log files directly. This will fill up the context window. Instead, read the first/middle/last few lines to understand the structure. Write scripts and use search/regular expression to find the relevant information.

Must build and run test simulations (using `docker exec`) at least twice for each candidate: one using the generated code, one using the reference code. make sure the simulation outputs among different trials of generated/reference codes are put in different folders in docker container.

Do not drite readme documentations. Do not write intermediate analysis texts to files. Instead, write scripts and make plots to analyze the data.

When comming up with an idea for interpretation/analysis/plot, design at least 10 cross-checks and write codes performing the cross-checks to ensure the correctness of the analysis.

Work slowly and carefully. Check date time regularly. Never finish analysis of one candidate in less than 30 minutes of analysis work. Do not write code analysis/readme or use sleep commands to fill time. Run actual simulations in docker.

When the context window is full and conversation is summarized, always load `analyze_results/conventions.md` and `analyze_results/instructions.md` in full text and continue the work as instructed. Past history of previous analysis for other candidates does not need to stay in the context window.

read `analyze_results/conventions.md` and `analyze_results/instructions.md` in full text.
