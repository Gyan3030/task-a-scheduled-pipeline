# Process tree (captured 2026-12-10 12:35:52 IST, while spark_summary was held)

Full capture: `process_tree_raw.txt`.

```
systemd (1)
└─ systemd --user (1984)
   └─ ptyxis, terminal app (6014)
      └─ ptyxis-agent (6024)
         └─ bash, my terminal shell (6423)
            └─ airflow standalone (7591)
               └─ airflow scheduler (7598)
                  └─ python forkserver (7618)
                     └─ LocalExecutor worker (8225)
                        └─ task process for spark_summary (9975)
                           └─ bash run_spark.sh 2026-12-09 60 (9977)
                              └─ java SparkSubmit, Spark driver (9984)
                                 └─ python3 sales_summary.py (10045)
```

| PID | Process | Started by | What it does |
|---|---|---|---|
| 1 | `systemd` | Linux kernel | first process; starts system services |
| 1984 | `systemd --user` | systemd | manages my login session |
| 6014, 6024 | `ptyxis`, `ptyxis-agent` | my session | the terminal application and its helper that opens shells |
| 6423 | `bash` | terminal | the shell where I typed `airflow standalone` |
| 7591 | `airflow standalone` | me | starts the scheduler, dag-processor, API server and triggerer |
| 7598 | `airflow scheduler` | standalone | decides which tasks are due and gives them to the LocalExecutor |
| 7618 | forkserver | scheduler | a clean Python process that creates new processes on request (default multiprocessing method on Linux from Python 3.14) |
| 8225 | LocalExecutor worker | forkserver | picks up a queued task |
| 9975 | task process | worker | supervised process for this one task attempt; runs the BashOperator |
| 9977 | `bash run_spark.sh` | BashOperator | activates the project venv and calls `spark-submit` |
| 9984 | `java ... SparkSubmit` | `spark-submit` (a shell script that `exec`s Java, so it has no separate process) | Spark driver; in `local[2]` the executor runs inside it with 2 task threads |
| 10045 | `python3 sales_summary.py` | the JVM | runs the PySpark code |

Other processes in the capture: `dag-processor` (7597) parses DAG files, `api_server` (7599) serves the UI
and task API, `triggerer` (7601) runs deferred tasks, `serve-logs` serves task logs, and `<idle>` workers
wait for work.

## Why both Java and Python, and how they communicate
Spark runs on the JVM. The Python code is a client that describes the work. `spark-submit` starts the
JVM first; the JVM opens a Py4J gateway on a localhost port and starts Python as its child, passing the
port and a secret in environment variables.

Evidence from my capture: Java (9984) uses port **35215**, and Python (10045) has two TCP connections to it
(from ports 56702 and 56718). DataFrame calls in Python become calls on Java objects over this link;
the data itself stays in the JVM.
