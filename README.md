# Backpacker

A desktop app for planning a hiking backpack and keeping track of its weight. Make a packing list, see at a glance where the weight is, and mark what you actually pack.

Built with Python, Tkinter ([ttkbootstrap](https://ttkbootstrap.readthedocs.io/)) and Matplotlib.

## Features

- **Packing list table** with name, category, weight, quantity, remarks and a *packed* toggle per item
- **Live total weight** of everything that is packed (weight x quantity), shown in g or kg
- **Category pie chart**: click a slice to see the individual items of that category in a bar chart next to it
- **g / kg switch** per item; weights are stored in grams internally
- **Packed toggle**: items you leave at home are dimmed and left out of the totals and charts
- **Nested rows**: indent and outdent items (up to 5 levels) to group things, for example a first-aid kit with its contents
- **Multi-select editing**: delete, move up and move down several rows at once
- **Save and load** lists as plain JSON files, with a prompt before closing if there are unsaved changes

## Requirements

- Python 3 (developed on 3.12)
- Tkinter (included with the standard Python installer on Windows and macOS; on Linux install `python3-tk`)
- Packages: `ttkbootstrap` and `matplotlib`

```
pip install ttkbootstrap matplotlib
```

## Run

From the project folder:

```
python backpacker.py
```

The app starts with an empty list. Add items with **+ Add item**, or load an existing list through **File → Open**.

## Usage

| Action | How |
| --- | --- |
| Add an item | **+ Add item** |
| Group items | select rows, then **Indent →** / **← Outdent** |
| Reorder | select rows, then **↑ Move up** / **↓ Move down** |
| Remove | select rows, then **Delete selected**, or **Clear all** |
| Leave an item at home | toggle its *packed* button to **No** |
| Switch unit | toggle g / kg on the item's row |
| See what's in a category | click its slice in the pie chart |

**Keyboard shortcuts:** `Ctrl+N` new list, `Ctrl+O` open, `Ctrl+S` save.

Items without a category are shown as "Uncategorised" in the charts. Items with a weight of 0 are left out of the charts but still appear in the table.

## File format

Lists are saved as JSON with one entry per row:

```json
{
    "items": [
        {
            "name": "wandelstokken",
            "category": "lopen",
            "weight_grams": 239.0,
            "quantity": 2,
            "remarks": "",
            "unit": "g",
            "packed": true,
            "level": 0
        }
    ]
}
```

| Field | Meaning |
| --- | --- |
| `name`, `category`, `remarks` | free text |
| `weight_grams` | weight of **one** piece, in grams |
| `quantity` | number of pieces (total = `weight_grams` x `quantity`) |
| `unit` | display unit, `"g"` or `"kg"` |
| `packed` | whether the item counts towards totals and charts |
| `level` | indentation level, 0 to 5 |

## Your own lists

Packing lists are personal, so the `files/` folder is kept in the repository but its contents are ignored by Git (see `.gitignore`). Save your lists there, or anywhere else you like. Nothing in that folder is uploaded when you push.

## Tests

The tests use `pytest`:

```
pip install pytest
pytest
```

Currently they cover deleting selected rows and moving a selection up.

## Project structure

```
Backpacker/
├── backpacker.py        # the whole application (data model + UI)
├── tests/
│   └── test_backpacker.py
├── files/               # your packing lists (contents ignored by Git)
├── .gitignore
└── README.md
```
