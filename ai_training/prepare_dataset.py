
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

RAW_DIR = BASE_DIR / "dataset" / "raw"
PROCESSED_DIR = BASE_DIR / "dataset" / "processed"

PYTHON_RAW = RAW_DIR / "python"
HCI_RAW = RAW_DIR / "hci"

PYTHON_OUTPUT = PROCESSED_DIR / "python_train.jsonl"
HCI_OUTPUT = PROCESSED_DIR / "hci_train.jsonl"


def load_json_files(folder):
    """Load all JSON training examples from a folder."""
    examples = []

    for file_path in sorted(folder.glob("*.json")):
        with file_path.open("r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            raise ValueError(
                f"{file_path.name}: expected a JSON object"
            )

        examples.append(data)

    return examples


def validate_example(example, filename):
    """Check required fields in a training example."""

    required_fields = [
        "instruction",
        "input",
        "output"
    ]

    for field in required_fields:
        if field not in example:
            raise ValueError(
                f"{filename}: missing field '{field}'"
            )

        if not isinstance(example[field], str):
            raise ValueError(
                f"{filename}: '{field}' must be a string"
            )

        if not example[field].strip():
            raise ValueError(
                f"{filename}: '{field}' cannot be empty"
            )


def save_jsonl(examples, output_path):
    """Save examples in JSON Lines format."""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with output_path.open("w", encoding="utf-8") as file:
        for example in examples:
            file.write(
                json.dumps(example, ensure_ascii=False) + "\n"
            )

    print(f"Saved {len(examples)} examples: {output_path}")


def process_domain(input_folder, output_file, domain):
    print(f"\nProcessing {domain} dataset...")

    examples = load_json_files(input_folder)

    for index, example in enumerate(examples, start=1):
        validate_example(
            example,
            f"{domain} example #{index}"
        )

    save_jsonl(examples, output_file)

    print(f"{domain}: {len(examples)} examples validated.")


def main():
    process_domain(
        PYTHON_RAW,
        PYTHON_OUTPUT,
        "Python"
    )

    process_domain(
        HCI_RAW,
        HCI_OUTPUT,
        "HCI"
    )

    print("\nDataset preparation completed!")


if __name__ == "__main__":
    main()
