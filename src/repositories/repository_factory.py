
"""Factory Pattern: controllers ask this class for the repository they need.

    repo = RepositoryFactory.get_repository("income")
    incomes = repo.get_by_user(user_id)

Every repository is already listed below, so nobody needs to edit this file.
A repository is imported only when it is first requested, so a member's
missing file does not break anyone else's pages.
"""
import importlib

_REGISTRY = {
    # Member 1
    "user": ("repositories.user_repository", "UserRepository"),
    "settlement": ("repositories.settlement_repository", "SettlementRepository"),
    # Member 2
    "expense": ("repositories.expense_repository", "ExpenseRepository"),
    "dashboard": ("repositories.dashboard_repository", "DashboardRepository"),
    "recurring_rule": ("repositories.recurring_rule_repository", "RecurringRuleRepository"),
    # Member 3
    "group": ("repositories.group_repository", "GroupRepository"),
    "membership": ("repositories.membership_repository", "MembershipRepository"),
    "invitation": ("repositories.invitation_repository", "InvitationRepository"),
    "notification": ("repositories.notification_repository", "NotificationRepository"),
    "notification_preference": ("repositories.notification_preference_repository", "NotificationPreferenceRepository"),
    "shared_bill": ("repositories.shared_bill_repository", "SharedBillRepository"),
    "bill_share": ("repositories.bill_share_repository", "BillShareRepository"),
    "bill_comment": ("repositories.bill_comment_repository", "BillCommentRepository"),
    # Member 4
    "category": ("repositories.category_repository", "CategoryRepository"),
    "income": ("repositories.income_repository", "IncomeRepository"),
    "search": ("repositories.search_repository", "SearchRepository"),
    "budget_limit": ("repositories.budget_limit_repository", "BudgetLimitRepository"),
    "report": ("repositories.report_repository", "ReportRepository"),
    "savings_goal": ("repositories.savings_goal_repository", "SavingsGoalRepository"),
}


class RepositoryFactory:
    @staticmethod
    def get_repository(entity_type):
        if entity_type not in _REGISTRY:
            raise ValueError(f"Unknown repository type: {entity_type}")

        module_name, class_name = _REGISTRY[entity_type]
        module = importlib.import_module(module_name)

        return getattr(module, class_name)()
