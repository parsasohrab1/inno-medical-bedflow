import csv
import json
import os
import tempfile
import unittest

from scripts.train_utah_occupancy import train


class UtahTrainingTests(unittest.TestCase):
    def test_train_writes_reproducible_aggregate_model_artifact(self):
        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, "daily.csv")
            output = os.path.join(folder, "trained_model.json")
            fields = [
                "study_day", "mean_concurrent_occupied_rooms",
                "peak_concurrent_occupied_rooms",
            ]
            with open(source, "w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                for day in range(1, 57):
                    mean_rooms = 10 + (day % 5) * 0.4 + day * 0.03
                    writer.writerow({
                        "study_day": day,
                        "mean_concurrent_occupied_rooms": mean_rooms,
                        "peak_concurrent_occupied_rooms": mean_rooms + 2,
                    })

            artifact = train(source, output)
            with open(output, encoding="utf-8") as stream:
                saved = json.load(stream)

            self.assertEqual(saved["training"]["study_days"], 56)
            self.assertTrue(saved["training"]["no_random_split"])
            self.assertEqual(
                len(saved["models"]["mean_concurrent_occupied_rooms"]["forecast"]), 7
            )
            self.assertEqual(
                len(saved["models"]["peak_concurrent_occupied_rooms"]["forecast"]), 7
            )
            self.assertEqual(artifact["artifact_type"],
                             "bestflow_real_data_room_occupancy_baseline")


if __name__ == "__main__":
    unittest.main()
