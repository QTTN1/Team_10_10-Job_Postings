from datetime import datetime
from pathlib import Path
import logging, os

from airflow.sdk import dag, task

log = logging.getLogger(__name__)
ROOT = Path(os.environ["JOBGUARD_ROOT"])
OUT = ROOT / "jobguard_phase1_5" / "output"


@dag(
    dag_id="jobguard_train",
    schedule=None,  # manual trigger only
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["jobguard"],
)
def jobguard_train():

    @task
    def prepare_full():
        from jobguard_phase1_5.preparation import prepare

        report = prepare(ROOT, OUT)
        log.info("Rows: %s", report["rows"])

    @task
    def train_structured():
        from jobguard_phase1_5.modeling import train_structured

        # 100000 = CLI default for --max-structured-rows.
        # Use 0 for all rows only if Docker has enough memory.
        log.info("%s", train_structured(OUT, 100000))

    @task
    def train_nlp():
        from jobguard_phase1_5.modeling import train_nlp

        log.info("%s", train_nlp(OUT))

    @task.bash
    def train_extended():
        return (
            "cd /opt/airflow/project && python -m jobguard_phase1_5.extended_modeling"
        )

    @task.bash
    def evaluate():
        # model_evaluation runs as a shell command, runs on import
        # Running it with python -m avoids rewriting it.
        return "cd /opt/airflow/project && python -m jobguard_phase1_5.model_evaluation"

    p = prepare_full()
    # train_structured, train_nlp, train_extended() run in parallel.
    p >> [train_structured(), train_nlp(), train_extended()] >> evaluate()


jobguard_train()
