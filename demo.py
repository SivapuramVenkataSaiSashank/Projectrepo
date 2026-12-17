from datetime import date, timedelta
from random import Random


RELEASES = [
    {"id": "QB-21", "date": "2026-07-01", "version": "2.1", "summary": "Live delivery tracking"},
    {"id": "QB-22", "date": "2026-08-12", "version": "2.2", "summary": "Checkout retry changes"},
    {"id": "QB-23", "date": "2026-09-16", "version": "2.3", "summary": "Refund status and checkout update"},
]

CASES = [
    ("Payment", "Redesigned checkout payment page", "Failed", "",
     "Payment errors continued at comparable volume after the redesign.",
     "Investigate payment gateway timeout rates and retry handling.",
     "payment gateway", "redesign"),
    ("Payment", "Adjusted gateway timeout and idempotent retry policy", "Successful",
     "Payment gateway timed out during order confirmation.",
     "Payment complaint rate dropped during the next monitoring period.",
     "Check payment gateway timeouts and retry handling with transaction traces.",
     "gateway", "redesign"),
    ("Delivery", "Corrected ETA updates from courier dispatch", "Successful",
     "Courier dispatch failed to refresh ETAs during peak hours.",
     "Fewer customers reported deliveries arriving past the displayed ETA.",
     "Inspect courier dispatch ETA refreshes under peak load.", "dispatch", ""),
    ("Refund", "Reconciled refund batches against processor settlement", "Successful",
     "Pending processor settlements left refunds missing in the application status.",
     "Refund status discrepancies decreased after daily reconciliation.",
     "Check processor settlement records and refund reconciliation.", "settlement", ""),
    ("Crash", "Rolled back a checkout image-loading change", "Successful",
     "The release increased memory pressure on low-memory Android devices.",
     "Checkout crash reports declined on affected Android devices.",
     "Check crash telemetry for memory pressure on older Android devices.", "memory", ""),
    ("Support", "Added a generic reply template", "Failed", "",
     "Repeat complaints continued because customers lacked a named owner.",
     "Review ticket ownership and handoff delays.", "ownership", "template"),
    ("Support", "Assigned an owner to each escalated ticket", "Successful",
     "Escalated tickets bounced between queues without an assigned owner.",
     "Repeat follow-ups declined after each escalation received an owner.",
     "Inspect escalation ownership and handoff delays.", "ownership", "template"),
]

SAMPLES = [
    ("Payment", "English", "The card payment went through, but checkout timed out and the order never appeared."),
    ("Payment", "English–Telugu", "Payment chesanu kani order confirm avvaledu."),
    ("Payment", "Telugu", "డబ్బులు కట్ అయ్యాయి కానీ ఆర్డర్ నిర్ధారణ కాలేదు."),
    ("Payment", "English–Hindi", "Payment ho gaya but order confirm nahi hua."),
    ("Payment", "Hindi", "पैसे कट गए लेकिन ऑर्डर की पुष्टि नहीं हुई।"),
    ("Delivery", "English", "The courier arrived half an hour after the app's ETA."),
    ("Refund", "English–Hindi", "Refund abhi tak account mein nahi aaya."),
    ("Crash", "English–Telugu", "Checkout open chesthe app close avutundi."),
    ("Support", "English", "Three support teams forwarded my ticket and no one followed up."),
    ("Login", "Hindi", "लॉगिन करते समय सत्यापन कोड नहीं आया।"),
    ("Performance", "English", "The menu takes too long to load during dinner time."),
    ("Interface", "English", "The order summary hides delivery fees until the last step."),
]


def feedback():
    rng = Random(112)
    rows = []
    end = date(2026, 10, 4)
    for index in range(360):
        day = end - timedelta(days=rng.randrange(96))
        recent_spike = day >= end - timedelta(days=6) and rng.random() < .8
        if recent_spike or rng.random() < .42:
            category, language, message = rng.choice(SAMPLES[:5] if recent_spike else SAMPLES)
            sentiment = "Negative"
            rating = rng.choice([1, 2, 3])
        elif rng.random() < .7:
            category, language = "Other", "English"
            message = rng.choice(["The delivery arrived early and my order was correct.",
                                  "The reorder option made dinner easy.",
                                  "Support helped me correct the delivery address quickly."])
            sentiment, rating = "Positive", rng.choice([4, 5])
        else:
            category, language = "Feature request", "English"
            message = rng.choice(["Please add scheduled checkout for group orders.",
                                  "Can you add filters for dietary preferences?"])
            sentiment, rating = "Neutral", 3
        version = next(release["version"] for release in reversed(RELEASES)
                       if release["date"] <= day.isoformat())
        rows.append({
            "id": f"QB-F{index + 1:04}", "date": day.isoformat(), "text": message,
            "source": rng.choice(["App review", "Support ticket", "Survey", "Social comment"]),
            "product": "QuickBite", "version": version, "customer": f"QB-C{rng.randrange(90):03}",
            "rating": rating, "region": rng.choice(["Hyderabad", "Vijayawada", "Pune"]),
            "segment": rng.choice(["New", "Returning"]), "synthetic": True,
            "category": category, "language": language, "sentiment": sentiment,
            "severity": "High" if category in ("Payment", "Refund", "Crash") else
                        "Medium" if sentiment == "Negative" else "Low",
            "emotion": "Frustration" if sentiment == "Negative" else
                       "Satisfaction" if sentiment == "Positive" else "Confusion",
            "intent": "Report issue" if sentiment == "Negative" else "Share feedback",
            "feature": category, "suggested_action": "Review with the product team.",
            "keywords": [category],
        })
    return rows


def experiences():
    return [
        {"id": f"demo-case-{index:02}", "kind": "synthetic_verified_outcome",
         "date": (date(2026, 7, 13) + timedelta(days=5 * index)).isoformat(),
         "source_id": f"QB-INC-{index:02}", "category": category, "action": action,
         "result": result, "confirmed_cause": cause, "observation": observation,
         "verified": True, "synthetic": True}
        for index, (category, action, result, cause, observation, *_) in enumerate(CASES, 1)
    ] + [release | {"kind": "synthetic_release", "synthetic": True} for release in RELEASES]


SCENARIOS = [
    ("Payment", "A dinner order vanished after the bank sent a debit notification."),
    ("Payment", "The checkout spinner ran for a minute, then asked me to pay again."),
    ("Payment", "Customer paid twice when order confirmation stalled on a retry."),
    ("Payment", "UPI transaction succeeded but there is still no restaurant receipt."),
    ("Delivery", "The tracker stayed at five minutes for most of the lunch rush."),
    ("Delivery", "Weekend ETA updates never reflected the courier delay."),
    ("Delivery", "Delivery predictions stopped updating once the driver accepted."),
    ("Delivery", "Several deliveries arrived well after their promised time."),
    ("Refund", "My cancellation is confirmed but the credit is missing from my statement."),
    ("Refund", "The app shows a refund while the card statement remains unchanged."),
    ("Refund", "Support says the refund is pending even after the settlement date."),
    ("Refund", "Customers cannot reconcile partial cancellation credits."),
    ("Crash", "Checkout exits to the home screen on a low-end Android phone."),
    ("Crash", "Opening the restaurant photo during checkout closes the app."),
    ("Crash", "After the update older devices freeze on the payment screen."),
    ("Crash", "Low-memory phone users report the app vanishing while ordering."),
    ("Support", "My complaint was forwarded three times and no one followed up."),
    ("Support", "An escalated ticket sits unassigned across shift changes."),
    ("Support", "Each agent asks for the same order details and redirects me."),
    ("Support", "I received replies but nobody took responsibility for resolution."),
]


def scenario_metrics(category, recommendation, evidence, seconds):
    case = next(case for case in CASES if case[0] == category and case[2] == "Successful")
    expected, failed = case[-2:]
    action = (recommendation["action"] + " " + recommendation["verification"]).casefold()
    avoided = " ".join(recommendation["avoid"]).casefold()
    cited = set(recommendation["memory_ids"])
    category_word = category.casefold()
    return {
        "Reference term in next step": expected in action,
        "Relevant cited memory (category match)": any(
            item["id"] in cited and category_word in item["text"].casefold() for item in evidence),
        "Recognized failed strategy": failed in avoided and failed not in action if failed else None,
        "Cited current feedback": bool(recommendation["feedback_ids"]),
        "Latency (s)": seconds,
    }
