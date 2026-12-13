"""Reads the technic tables of the Assistant's research variant workflows and the marketer kernel."""


def table_after(text, marker):
    """The Markdown table that follows the marker line."""
    table = []
    for line in text.split(marker, 1)[1].splitlines():
        if line.startswith("|"):
            table.append(line)
        elif table:
            break
    return "\n".join(table)


def technic_cells(text):
    """(technic name, unit cell) of every technic row in the text, in order, duplicates kept."""
    cells = []
    for line in text.splitlines():
        line = line.strip()
        row = [cell.strip() for cell in line.strip("|").split("|")]
        if line.startswith("| `") and len(row) >= 3:
            cells.append((row[0].split("`")[1], row[1]))
    return cells


def technic_rows(text, marker=None):
    """Technic name -> unit cell of each table row; only the table after the marker when one is given."""
    return dict(technic_cells(table_after(text, marker) if marker else text))
