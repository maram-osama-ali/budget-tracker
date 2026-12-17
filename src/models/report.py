import json
from datetime import datetime


class Report:
    def __init__(self, report_id, user_id, period_start, period_end, format, summary_data, generated_at):
        self.report_id = int(report_id)
        self.user_id = int(user_id)
        self.period_start = period_start
        self.period_end = period_end
        self.format = format
        self.summary = json.loads(summary_data)
        self.generated_at = generated_at

    def to_dict(self):
        return {
            "report_id": self.report_id,
            "user_id": self.user_id,
            "period_start": self.period_start,
            "period_end": self.period_end,
            "format": self.format,
            "summary_data": json.dumps(self.summary),
            "generated_at": self.generated_at,
        }

    def file_name(self, file_format):
        return f"BridgeBudget_report_{self.period_start}_to_{self.period_end}.{file_format}"

    @staticmethod
    def validate(start, end):
        errors = []

        try:
            start_date = datetime.strptime(start, "%Y-%m-%d")
            end_date = datetime.strptime(end, "%Y-%m-%d")
        except ValueError:
            errors.append("Choose a valid start and end date.")
            return errors

        if end_date < start_date:
            errors.append("The end date must be on or after the start date.")

        return errors
