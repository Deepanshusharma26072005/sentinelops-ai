"""Decide when a streak of anomalies becomes an alert (avoids false alarms)."""


class AlertGate:
    def __init__(self, confirm=3, forest_confirm=4):
        self.confirm = confirm
        self.forest_confirm = forest_confirm
        self.streak = 0
        self.alerting = False

    def update(self, result):
        """Return 'alert', 'resolved' or None for one reading."""
        if result["anomaly"]:
            self.streak += 1
        else:
            self.streak = 0
        needed = self.confirm if result["deviations"] else self.forest_confirm
        if self.streak >= needed and not self.alerting:
            self.alerting = True
            return "alert"
        if self.streak == 0 and self.alerting:
            self.alerting = False
            return "resolved"
        return None

    def reset(self):
        """Call when there is too little traffic to judge. True if it ended an alert."""
        was_alerting = self.alerting
        self.streak = 0
        self.alerting = False
        return was_alerting
