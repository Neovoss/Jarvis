from tray import build_tray_icon, register_hotkey


def test_build_tray_icon_has_toggle_and_quit_menu_items():
    calls = {"toggle": 0, "quit": 0}

    icon = build_tray_icon(
        on_toggle_window=lambda: calls.__setitem__("toggle", calls["toggle"] + 1),
        on_quit=lambda: calls.__setitem__("quit", calls["quit"] + 1),
    )

    item_texts = [item.text for item in icon.menu.items]
    assert "Göster/Gizle" in item_texts
    assert "Çıkış" in item_texts

    toggle_item = next(item for item in icon.menu.items if item.text == "Göster/Gizle")
    quit_item = next(item for item in icon.menu.items if item.text == "Çıkış")

    # pystray.MenuItem has no public `.action` attribute (it is stored as the
    # private `_action`). The real way a click is dispatched is via the
    # item's own __call__(icon), which internally invokes the wrapped action
    # with (icon, item). Simulate a click the way pystray actually does it.
    toggle_item(icon)
    quit_item(icon)

    assert calls == {"toggle": 1, "quit": 1}


def test_register_hotkey_calls_keyboard_add_hotkey(monkeypatch):
    calls = []
    monkeypatch.setattr("tray.keyboard.add_hotkey", lambda combo, callback: calls.append((combo, callback)))

    def handler():
        pass

    register_hotkey("ctrl+alt+j", handler)

    assert calls == [("ctrl+alt+j", handler)]
