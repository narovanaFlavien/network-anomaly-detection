
import csv
from pathlib import Path
from threading import Lock


PROJECT_ROOT = Path(__file__).resolve().parents[2]
TRAINING_DATA_DIR = PROJECT_ROOT / "data" / "training"

_file_lock = Lock()


class TrainingDatasetService:
    """Enregistre les flows normaux d'une session dans normal.csv."""

    def append_normal_flows(
        self,
        training_run_id: int,
        flows: list[dict],
        feature_names: list[str],
    ) -> str:
        run_dir = TRAINING_DATA_DIR / f"run_{training_run_id:04d}"
        run_dir.mkdir(parents=True, exist_ok=True)

        csv_path = run_dir / "normal.csv"
        fieldnames = [*feature_names, "label"]

        with _file_lock:
            file_exists = csv_path.exists()

            with csv_path.open(
                "a",
                newline="",
                encoding="utf-8",
            ) as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=fieldnames,
                )

                if not file_exists:
                    writer.writeheader()

                for flow in flows:
                    row = {
                        feature: flow.get(feature)
                        for feature in feature_names
                    }
                    row["label"] = "NORMAL"
                    writer.writerow(row)

        return csv_path.relative_to(PROJECT_ROOT).as_posix()
