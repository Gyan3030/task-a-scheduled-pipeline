capture:
  date: "2026-12-10"
  time: "12:35:52 IST"
  description: "Process tree captured while spark_summary task was held."
  full_capture_file: "process_tree_raw.txt"

process_tree:
  name: "systemd"
  pid: 1
  started_by: "Linux kernel"
  purpose: "First process; starts system services."

  children:
    - name: "systemd --user"
      pid: 1984
      started_by: "systemd"
      purpose: "Manages the user login session."

      children:
        - name: "ptyxis"
          pid: 6014
          started_by: "User session"
          purpose: "Terminal application."

          children:
            - name: "ptyxis-agent"
              pid: 6024
              started_by: "ptyxis"
              purpose: "Terminal helper process."

              children:
                - name: "bash"
                  pid: 6423
                  started_by: "Terminal"
                  purpose: "Shell where Airflow was started."

                  children:
                    - name: "airflow standalone"
                      pid: 7591
                      started_by: "User"
                      purpose: "Starts Airflow services."

                      children:
                        - name: "airflow scheduler"
                          pid: 7598
                          started_by: "Airflow standalone"
                          purpose: "Schedules DAG tasks and sends them to LocalExecutor."

                          children:
                            - name: "python forkserver"
                              pid: 7618
                              started_by: "Scheduler"
                              purpose: "Creates worker processes using multiprocessing."

                              children:
                                - name: "LocalExecutor worker"
                                  pid: 8225
                                  started_by: "Forkserver"
                                  purpose: "Picks up queued Airflow tasks."

                                  children:
                                    - name: "spark_summary task process"
                                      pid: 9975
                                      started_by: "LocalExecutor worker"
                                      purpose: "Supervises this task attempt and runs BashOperator."

                                      children:
                                        - name: "bash run_spark.sh"
                                          pid: 9977
                                          command: "bash run_spark.sh 2026-12-09 60"
                                          started_by: "BashOperator"
                                          purpose: "Activates project environment and runs spark-submit."

                                          children:
                                            - name: "java SparkSubmit"
                                              pid: 9984
                                              started_by: "spark-submit"
                                              purpose: "Spark driver running on the JVM."

                                              children:
                                                - name: "python3 sales_summary.py"
                                                  pid: 10045
                                                  started_by: "JVM"
                                                  purpose: "Executes the PySpark application code."

other_airflow_processes:
  - name: "dag-processor"
    pid: 7597
    purpose: "Parses Airflow DAG files."

  - name: "api_server"
    pid: 7599
    purpose: "Serves the Airflow UI and task API."

  - name: "triggerer"
    pid: 7601
    purpose: "Runs deferred Airflow tasks."

  - name: "serve-logs"
    purpose: "Serves Airflow task logs."

  - name: "idle workers"
    purpose: "Wait for new tasks."

java_python_communication:
  reason_for_java: "Apache Spark runs on the Java Virtual Machine (JVM)."
  reason_for_python: "Python runs the PySpark application code."
  communication_method: "Py4J gateway"
  gateway_host: "localhost"
  java_pid: 9984
  python_pid: 10045
  java_port: 35215
  python_connection_ports:
    - 56702
    - 56718
  explanation:
    - "spark-submit starts the Java Spark driver."
    - "The JVM opens a Py4J gateway on a localhost port."
    - "The JVM starts the Python process and passes connection details."
    - "Python sends DataFrame operations to Java through Py4J."
    - "The JVM executes Spark operations."

important_observation:
  spark_mode: "local[2]"
  explanation: "Spark executor runs inside the driver process using two task threads."