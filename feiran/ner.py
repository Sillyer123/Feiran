from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass
class Entity:
    start: int
    end: int
    text: str
    entity_type: str  # "PERSON" | "ORG"


class NaiveHeuristicNER:
    """V1 fallback recognizer.

    For prototype only: recognize simple Chinese patterns.
    - PERSON: 2-3 Chinese characters optionally with title suffix
    - ORG: ends with typical org suffix (公司/集团/有限公司/大学/银行/研究院/医院/委员会/局/部)

    This is intentionally conservative to reduce false positives.
    """

    ORG_SUFFIXES = (
        "有限公司",
        "股份有限公司",
        "集团",
        "公司",
        "大学",
        "学院",
        "银行",
        "研究院",
        "医院",
        "委员会",
        "事务所",
        "局",
        "部",
        "厅",
    )

    def recognize(self, text: str) -> List[Entity]:
        ents: List[Entity] = []
        # ORG: simple suffix scan
        for suf in self.ORG_SUFFIXES:
            idx = 0
            while True:
                j = text.find(suf, idx)
                if j == -1:
                    break
                # take up to 12 chars before suffix as org name window
                start = max(0, j - 12)
                cand = text[start : j + len(suf)]
                # trim leading non-chinese
                k = 0
                while k < len(cand) and not ("\u4e00" <= cand[k] <= "\u9fff"):
                    k += 1
                cand2 = cand[k:]
                if 2 <= len(cand2) <= 16:
                    s2 = start + k
                    ents.append(Entity(start=s2, end=j + len(suf), text=cand2, entity_type="ORG"))
                idx = j + len(suf)

        # PERSON: very naive detect common sample "张三" "李四" (2-3 chars) only when preceded/followed by Chinese delimiter
        # Keep minimal: we rely on explicit tests; better NER can be plugged in later.
        for i in range(len(text) - 1):
            seg = text[i : i + 2]
            if all("\u4e00" <= ch <= "\u9fff" for ch in seg):
                # avoid capturing within org entities
                if any(e.start <= i < e.end for e in ents):
                    continue
                # simple: skip if next char is Chinese and would make 3-char person; handle 3-char as well
                cand3 = text[i : i + 3]
                if len(cand3) == 3 and all("\u4e00" <= ch <= "\u9fff" for ch in cand3):
                    # choose 3-char only if followed by non-chinese or end
                    if i + 3 == len(text) or not ("\u4e00" <= text[i + 3] <= "\u9fff"):
                        ents.append(Entity(i, i + 3, cand3, "PERSON"))
                        continue
                # 2-char only if followed by non-chinese or end
                if i + 2 == len(text) or not ("\u4e00" <= text[i + 2] <= "\u9fff"):
                    ents.append(Entity(i, i + 2, seg, "PERSON"))

        # de-dup + sort
        uniq = {(e.start, e.end, e.entity_type): e for e in ents}
        return sorted(uniq.values(), key=lambda e: (e.start, e.end))
