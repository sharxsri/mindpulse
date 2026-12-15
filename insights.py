def generate_insights(
    mood,
    sleep,
    screen_time,
    discordance,
    burnout_score
):
    insights = []

    if sleep < 6:
        insights.append(
            "Your average sleep is low and may be contributing to emotional fatigue."
        )

    if screen_time > 8:
        insights.append(
            "High screen time may be increasing cognitive overload."
        )

    if discordance > 0.5:
        insights.append(
            "Your written and facial emotions appear inconsistent."
        )

    if burnout_score > 70:
        insights.append(
            "Your current pattern resembles elevated burnout risk."
        )

    return insights
test_insights = generate_insights(
    mood=4,
    sleep=5.5,
    screen_time=9,
    discordance=0.62,
    burnout_score=67
)

for insight in test_insights:
    print("-", insight)