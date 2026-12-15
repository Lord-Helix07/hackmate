"""Print the title line from the sample incident note."""

import pathlib


def incident_title(path="data/incident-note.md"):
    for line in pathlib.Path(path).read_text().splitlines():
        if line.startswith("Title:"):
            return line.split(":", 1)[1].strip()
    raise SystemExit(f"No title found in {path}")


if __name__ == "__main__":
    print(incident_title())
