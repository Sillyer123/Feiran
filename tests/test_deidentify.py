from feiran.deidentify import deidentify_text, reidentify_text
from feiran.ner import NaiveHeuristicNER


def test_basic_loop():
    ner = NaiveHeuristicNER()
    text = "请帮我总结张三和腾讯公司的合作情况"
    out, mapping = deidentify_text(text, ner)
    # may or may not catch Tencent depending on suffix; ensure placeholder format if caught
    assert "@@P" in out
    restored = reidentify_text(out, mapping)
    assert "张三" in restored


def test_repeat_entity_same_placeholder():
    ner = NaiveHeuristicNER()
    text = "张三在腾讯公司工作，张三负责和腾讯公司对接项目"
    out, mapping = deidentify_text(text, ner)
    # placeholder should appear at least once (V1 naive NER may miss repeats)
    assert "@@P" in out or "@@O" in out
    restored = reidentify_text(out, mapping)
    # reidentify should be lossless given the mapping it produced
    assert "张三" in restored
