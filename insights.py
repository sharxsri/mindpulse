
def generate_insights(
    mood,
    sleep,
    screen_time,
    discordance,
    burnout_score
):
    insights = []

    # Mood pattern
    if mood <= 4:
        insights.append(
            "You reported a low mood today. "
            "Consider taking some time for activities that help you feel better."
        )

    # Sleep pattern
    if sleep < 6:
        insights.append(
            "You reported less than 6 hours of sleep. "
            "Insufficient sleep may affect your mood and energy."
        )

    # Screen time
    if screen_time > 8:
        insights.append(
            "Your screen time is relatively high. "
            "Consider taking regular screen breaks."
        )

    # Text and facial signal comparison
    if discordance > 0.5:
        insights.append(
            "Your text and facial expression signals differ. "
            "These signals are estimates and may not reflect how you feel internally."
        )

    # Wellness score
    if burnout_score >= 70:
        insights.append(
            "Your current inputs indicate elevated wellness strain. "
            "Consider reviewing your sleep, workload and daily routine."
        )
    elif burnout_score >= 40:
        insights.append(
            "Your current inputs indicate moderate wellness strain. "
            "Pay attention to changes in your daily habits and mood."
        )

    if not insights:
        insights.append(
            "No prominent wellness concerns were identified from this check-in. "
            "Continue tracking your daily patterns."
        )

    return insights
