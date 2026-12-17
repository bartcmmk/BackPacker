from backpacker import BackpackTracker, PackingItem


def test_delete_selected_items_removes_only_selected_rows():
    app = object.__new__(BackpackTracker)
    app.items = [
        PackingItem(name='A'),
        PackingItem(name='B'),
        PackingItem(name='C'),
        PackingItem(name='D'),
    ]

    app.delete_selected_items({1, 3})

    assert [item.name for item in app.items] == ['A', 'C']


def test_move_selected_items_up_shifts_group_up_one_slot():
    app = object.__new__(BackpackTracker)
    app.items = [
        PackingItem(name='A'),
        PackingItem(name='B'),
        PackingItem(name='C'),
        PackingItem(name='D'),
        PackingItem(name='E'),
    ]

    app.move_selected_items('up', {2, 3})

    assert [item.name for item in app.items] == ['A', 'C', 'D', 'B', 'E']
