from __future__ import annotations


def inr(n: int) -> str:
    value = str(abs(int(n)))
    if len(value) > 3:
        head, tail, groups = value[:-3], value[-3:], []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        value = ",".join(groups + [tail])
    return ("-" if n < 0 else "") + value


def fallback_reply(summary: dict, locale: str) -> str:
    hydraulics = summary["hydraulics"]
    subsidy = summary["subsidy"]
    if locale == "hi":
        return (
            f"आपकी योजना में {hydraulics['zone_count']} ज़ोन हैं और हर ज़ोन लगभग "
            f"{hydraulics['zone_run_minutes']} मिनट चलेगा। कुल लागत "
            f"₹{inr(subsidy['gross_inr'])}, सब्सिडी "
            f"₹{inr(subsidy['pmksy_subsidy_inr'])}, आपका भुगतान "
            f"₹{inr(subsidy['net_payable_inr'])}। डीलर से केवल मंडी कार्ड में "
            "लिखी चीज़ें ही खरीदें।"
        )
    return (
        f"Your plan has {hydraulics['zone_count']} zones, each running about "
        f"{hydraulics['zone_run_minutes']} minutes. Gross cost is "
        f"₹{inr(subsidy['gross_inr'])}, subsidy "
        f"₹{inr(subsidy['pmksy_subsidy_inr'])}, and you pay "
        f"₹{inr(subsidy['net_payable_inr'])}. Buy only the items listed on the "
        "Mandi card."
    )
