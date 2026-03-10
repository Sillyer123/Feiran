from feiran.text_extract import iter_text_fields, set_at_path


def test_iter_text_fields_messages_prompt_input():
    payload = {
        "messages": [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "ok"}],
        "prompt": "p",
        "input": "i",
    }
    items = list(iter_text_fields(payload))
    assert (["prompt"], "p") in items
    assert (["input"], "i") in items
    assert (["messages", 0, "content"], "hi") in items
    assert (["messages", 1, "content"], "ok") in items


def test_set_at_path():
    payload = {"messages": [{"content": "a"}]}
    set_at_path(payload, ["messages", 0, "content"], "b")
    assert payload["messages"][0]["content"] == "b"
