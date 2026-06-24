from contextcut.tokenizers.counter import UniversalTokenCounter


def test_count_never_raises():
    c = UniversalTokenCounter()
    assert c.count("", "unknown-model-xyz") == 0
    assert c.count("hello world", "unknown-model-xyz") > 0


def test_count_messages():
    c = UniversalTokenCounter()
    msgs = [{"role": "user", "content": "Hello"}, {"role": "assistant", "content": "Hi"}]
    assert c.count_messages(msgs, "gpt-4o") > 0
